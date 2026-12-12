"""Build the MUTV assist recording worksheet (xlsx).
python build_worksheet.py <repo dir> <data_exchange dir> <out.xlsx>"""
import csv, sys, re, os
sys.path.insert(0, os.path.join(sys.argv[1], 'tools', 'assists'))
from scorers import parse_scorers
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.utils import get_column_letter

REPO, DX, OUT = sys.argv[1:4]
B = 'https://www.manutd.com/en/mutv/videos/detail/'
M = list(csv.DictReader(open(f'{DX}/part7_published/mufc_matches.csv')))
COMP = {'PREMIER_LEAGUE': 'Premier League', 'FA_CUP': 'FA Cup', 'LEAGUE_CUP': 'League Cup', 'EUROPEAN_CUP': 'Champions League',
        'UEFA_CUP': 'Europa League', 'CHARITY_SHIELD': 'Community Shield', 'UEFA_SUPER_CUP': 'UEFA Super Cup',
        'CUP_WINNERS_CUP': "Cup Winners' Cup", 'CLUB_WORLD_CUP': 'Club World Cup', 'INTERCONTINENTAL_CUP': 'Intercontinental Cup'}

known = {}
for r in csv.DictReader(open(f'{DX}/assists/mufc_goal_assists.csv')):
    if r['goal_list_position']:
        st = r['goal_assist_status']
        known[(r['match_id'], int(r['goal_list_position']))] = (f"{r['assister_name']} " if r['assister_name'] else '') + f"[{st}; {r['source_types']}]"
wys = {}
p = f'{DX}/assists/wyscout_crosscheck.csv'
if os.path.exists(p):
    for r in csv.DictReader(open(p)):
        if r['result'] == 'claim_written' and r['wyscout_assister']:
            wys.setdefault(r['match_id'], []).append((r['mufcinfo_goal'], r['wyscout_assister']))

def goals_for(matches):
    out = []
    for m in sorted(matches, key=lambda x: (x['match_date'], x['match_id'])):
        gl, _ = parse_scorers(m['mufc_scorers'])
        for i, g in enumerate(gl, 1):
            g['number'] = i
        gl = sorted(gl, key=lambda g: (g['minute'] is None, (g['minute'] or 0) + g['added'] / 100))
        for g in gl:
            out.append((m, g))
    return out

def minute_txt(g):
    if g['minute'] is None: return '??'
    return f"{g['minute']}+{g['added']}" if g['added'] else str(g['minute'])

def known_txt(m, g):
    if g['og']: return 'own goal: no assist (rule 18)'
    k = known.get((m['match_id'], g['number']), '')
    if g['pen'] and not k: k = '[unassisted_penalty; rule 17]'
    for goal, a in ([] if k else wys.get(m['match_id'], [])):
        nm = goal.split(' ')[-1].rstrip("'")
        if goal.startswith(g['name']) and nm.isdigit() and g['minute'] is not None and int(nm) == g['minute'] + g['added']:
            k = (k + ' | ' if k else '') + f'Wyscout: {a} (PR 18)'
    return k

STATUS = ['assisted', 'no_assist', 'unassisted_direct_free_kick', 'unassisted_direct_corner', 'unassisted_penalty', 'own_goal', 'unclear', 'not_shown_in_video']
KIND = ['pass', 'cross', 'cutback', 'through_ball', 'long_pass', 'corner', 'free_kick', 'throw_in', 'flick_on', 'headed_knockdown', 'one_two', 'backheel', 'mis_hit_shot', 'goal_kick_or_keeper', 'other']
HEAD = ['video_goal_no', 'match_id', 'date', 'competition', 'opponent', 'venue', 'score', 'minute', 'scorer', 'goal_note',
        'already_known', 'assister', 'assist_status', 'assist_kind', 'notes', 'goal_ref', 'goal_list_position']
FILL = {'assister', 'assist_status', 'assist_kind', 'notes'}
WID = [7, 9, 11, 16, 20, 6, 6, 7, 22, 10, 30, 20, 22, 16, 30, 8, 8]
YEL = PatternFill('solid', fgColor='FFF2CC'); GRY = PatternFill('solid', fgColor='E7E6E6'); BOLD = Font(bold=True)

wb = Workbook(); wb.remove(wb.active)
videos = []

def goal_tab(name, title, url, length, matches, limit=None, until=None, also=None):
    rows = goals_for(matches)
    if until: rows = [(m, g) for m, g in rows if m['match_date'] <= until]
    if limit: rows = rows[:limit]
    ws = wb.create_sheet(name)
    ws.append([title]); ws['A1'].font = Font(bold=True, size=13)
    ws.append([url]); ws['A2'].hyperlink = url; ws['A2'].style = 'Hyperlink'
    ws.append([f'Length {length}. {len(rows)} goals listed in match order (date, then minute). Fill the yellow columns; grey = nothing needed.' + (f' {also}' if also else '')])
    ws.append(HEAD)
    for c in ws[4]: c.font = BOLD
    for n, (m, g) in enumerate(rows, 1):
        note = 'own goal' if g['og'] else 'penalty' if g['pen'] else ''
        ws.append([n, m['match_id'], m['match_date'], COMP.get(m['competition_code'], m['raw_competition_name']), m['opponent_name'],
                   {'home': 'H', 'away': 'A'}.get(m['venue_type'], 'N'), f"{m['mufc_goals']}-{m['opponent_goals']}", minute_txt(g),
                   g['name'], note, known_txt(m, g), '', '', '', '',
                   '' if g['minute'] is None else g['minute'] + g['added'], g['number']])
        r = ws.max_row
        for i, h in enumerate(HEAD, 1):
            if h in FILL: ws.cell(r, i).fill = GRY if (g['og'] or g['pen']) else YEL
    last = max(ws.max_row, 5)
    for col, vals in (('M', STATUS), ('N', KIND)):
        dv = DataValidation(type='list', formula1='"' + ','.join(vals) + '"', allow_blank=True); dv.showErrorMessage = False
        ws.add_data_validation(dv); dv.add(f'{col}5:{col}{last}')
    for i, w in enumerate(WID, 1): ws.column_dimensions[get_column_letter(i)].width = w
    ws.column_dimensions['P'].hidden = True; ws.column_dimensions['Q'].hidden = True
    ws.freeze_panes = 'B5'
    videos.append((name, title, url, length, len(rows)))

def sea(s, comp=None):
    return [m for m in M if m['season_id'] == s and m['counts_as_competitive'] == 'true' and (comp is None or m['competition_code'] == comp)]

# README + rules first (filled after)
readme = wb.create_sheet('How to use'); rules = wb.create_sheet('Assist rules'); vid = wb.create_sheet('Videos')

goal_tab('2022-23 all', 'Watch all 108 goals we scored in 2022/23', B + 'watch-every-goal-man-utd-scored-in-the-2022-23-season', '25:55', sea('2022-23'))
cal = [m for m in M if m['match_date'].startswith('2023') and m['counts_as_competitive'] == 'true']
goal_tab('Calendar 2023', 'All 105 goals we scored in 2023', B + 'all-the-goals-man-utd-every-goal-scored-in-2023', '47:11', cal,
         also='Goals from Jan to Jun 2023 are also on the 2022-23 tab: fill them once, on either tab.')
goal_tab('2025-26 so far', 'Watch all 50 goals in 2025/26 (so far)', B + 'watch-all-50-goals-man-utd-have-scored-in-2025-26-so-far', '22:33', sea('2025-26'), limit=50,
         also='The video stops at 50 goals; this lists the first 50 in the dataset. Check the last few against the video.')
goal_tab('1991 CWC', "1991 Cup Winners' Cup: All the Goals", B + 'all-the-goals-1991-cup-winners-cup-win', '4:20', sea('1990-91', 'CUP_WINNERS_CUP'))
LEN = {'1992-93': '23:38', '1993-94': '', '1994-95': '25:49', '1995-96': '25:01', '1996-97': '25:45', '1997-98': '21:24', '1998-99': '23:27', '1999-00': '26:43', '2000-01': '23:03', '2001-02': '24:55', '2002-03': '', '2003-04': '19:28', '2004-05': '18:15', '2005-06': '21:30', '2006-07': '24:41', '2007-08': '18:09', '2008-09': '18:45', '2009-10': '20:45', '2010-11': '21:55', '2011-12': '15:32', '2012-13': '15:43', '2013-14': '13:01', '2014-15': '12:50', '2015-16': '10:20', '2016-17': '10:49', '2017-18': '12:16', '2018-19': '14:49', '2019-20': '3:56'}
for s, l in LEN.items():
    goal_tab(f'PL {s}', f"{s.replace('-', '/')} PL Goals", B + f'web-man-utd-2000-premier-league-goals-{s}-season', l or 'not shown',
             sea(s, 'PREMIER_LEAGUE'), limit=11 if s == '2019-20' else None,
             also='Premier League goals only.' + (' The video stops at the 2,000th PL goal (27 Oct 2019).' if s == '2019-20' else ''))

# assist reels: free entry
ws = wb.create_sheet('Assist reels')
ws.append(['Assist and goal-involvement reels: one row per assist you see. Match it to the goal by date, scorer and minute; the import links it to the goal row.'])
ws['A1'].font = Font(bold=True, size=12)
reels = [('Bruno’s first 100 United assists', 'bruno-fernandes-all-the-assists-so-far', '28:24', 'Bruno Fernandes'),
         ("Ronaldo's stunning 2008/09 season (PL)", 'united-archive-cristiano-ronaldo-goal-involvements-200809-premier-league-season', '9:37', 'Cristiano Ronaldo'),
         ('When Rooney dominated 2009/10 (PL)', 'united-archive-wayne-rooney-goal-involvements-from-2009-10-premier-league-season', '11:20', 'Wayne Rooney'),
         ('Nani in 2010/11: 9 goals, 14 assists (PL)', 'united-archive-nani-every-goal-and-assist-from-2010-11-premier-league-season', '9:38', 'Nani'),
         ('Berbatov 2010/11: 20 goals, 4 assists (PL)', 'united-archive-dimitar-berbatov-goal-involvements-201011-premier-league-season', '7:33', 'Dimitar Berbatov'),
         ("RvP's iconic 2012/13 season (PL)", 'united-archive-robin-van-persie-goal-involvements-201213-premier-league-season', '14:04', 'Robin van Persie'),
         ("Martial 2015/16: 11 goals, 3 assists (PL)", 'united-archive-anthony-martial-premier-league-goals-and-assists-201516-season', '5:38', 'Anthony Martial')]
ws.append(['reel', 'link', 'length', 'player'])
for c in ws[2]: c.font = BOLD
for t, sl, l, p in reels:
    ws.append([t, B + sl, l, p]); ws.cell(ws.max_row, 2).hyperlink = B + sl
ws.append([]); ws.append(['reel_player', 'date', 'opponent', 'scorer', 'minute', 'assister', 'assist_kind', 'notes'])
hr = ws.max_row
for c in ws[hr]: c.font = BOLD
for r in range(hr + 1, hr + 201):
    for c in range(1, 9): ws.cell(r, c).fill = YEL
dv = DataValidation(type='list', formula1='"' + ','.join(KIND) + '"', allow_blank=True); dv.showErrorMessage = False
ws.add_data_validation(dv); dv.add(f'G{hr+1}:G{hr+200}')
for i, w in enumerate([24, 40, 8, 18, 18, 8, 18, 16, 30], 1): ws.column_dimensions[get_column_letter(i)].width = w
videos.append(('Assist reels', '7 assist / goal-involvement reels', '', '', 'free entry'))

# Videos tab
vid.append(['tab', 'video', 'link', 'length', 'goals listed', 'rows filled'])
for c in vid[1]: c.font = BOLD
for n, t, u, l, g in videos:
    f = f"=COUNTA('{n}'!M5:M500)" if n != 'Assist reels' else f"=COUNTA('Assist reels'!F12:F300)"
    vid.append([n, t, u, l, g, f])
    if u: vid.cell(vid.max_row, 3).hyperlink = u
for i, w in enumerate([16, 42, 60, 8, 12, 12], 1): vid.column_dimensions[get_column_letter(i)].width = w

for line in [
    'MUTV assist recording worksheet',
    '',
    'One tab per MUTV video. Each row is one United goal from the dataset (MUFCInfo scorer lists), in match order: by date, then by minute.',
    'Compilations usually play in date order. If the video skips a goal or shows one in a different order, note it.',
    '',
    'For each goal, fill the yellow columns:',
    '  assister: the United player who made the assist (name as you know it; the import matches it to the line-up).',
    '  assist_status: assisted / no_assist / unassisted_direct_free_kick / unassisted_direct_corner / unclear / not_shown_in_video.',
    '  assist_kind: pass, cross, corner, etc. (optional).',
    '  notes: anything the rules tab asks you to flag, e.g. "rebound after save", "deflected".',
    'Grey rows (penalties, own goals) need nothing unless the video shows something different, e.g. a penalty passed to a team-mate.',
    'already_known shows any assist the dataset already has, with its source. If you see something different, record what you see: both are kept and marked disputed.',
    'Leave a row blank if you did not watch it. A blank row stays "unknown"; it never becomes "no assist".',
    '',
    'Tabs overlap: Calendar 2023 repeats Jan-Jun 2023 goals from 2022-23. Fill each goal once.',
    'Assist reels: free-entry tab for the Bruno assists reel and the season goal-involvement reels.',
    '',
    'The Videos tab links each video and counts how many rows you have filled on each tab.',
    'When you are done (or part-way), give the file back to Claude: the rows load into tools/assists/video_review_claims.csv',
    'as source_type video_review, evidence_status observed, with the video title and link as the source (one reference per video, no timestamps).',
]:
    readme.append([line])
readme['A1'].font = Font(bold=True, size=14); readme.column_dimensions['A'].width = 140

rules.append(['Assist definition (owner-approved 9 Dec 2026, follows Opta Goal Assist)']); rules['A1'].font = Font(bold=True, size=13)
rules.append(['An assist is the last touch by a United team-mate before the goal, when the ball goes from that touch to the scorer without an opponent\'s save, block or clearance, and without hitting the woodwork. At most one assist per goal; no second assists.'])
rules['A2'].alignment = Alignment(wrap_text=True)
rules.append([]); rules.append(['#', 'Situation', 'Assist?'])
for c in rules[4]: c.font = BOLD
for row in [
 (1, 'Intentional pass or cross to the scorer', 'Yes'),
 (2, 'Pass to the scorer that an opponent deflects but still reaches him', 'Yes'),
 (3, 'Pass meant for another player that an opponent deflects to the scorer', 'No, unless it would have reached the scorer anyway'),
 (4, 'Rebound from a blocked shot', 'No'),
 (5, "Rebound from a goalkeeper's save", 'No'),
 (6, 'Shot hits the post or bar and the rebound falls to the scorer', 'No'),
 (7, 'Intentional pass played off the woodwork to the scorer', 'No (note it)'),
 (8, 'Cross that comes off the woodwork to the scorer', 'No'),
 (9, "Pass to the scorer, whose first shot is saved or blocked and who scores the rebound", 'No (note it)'),
 (10, 'A shot that a team-mate deflects or redirects into the goal', 'Yes: shooter gets the assist (note it)'),
 (11, 'A shot that touches two or more team-mates before going in', 'No (note it)'),
 (12, 'Indirect free kick, corner or throw-in played to the scorer', 'Yes'),
 (13, "Goal kick or goalkeeper's throw or kick straight to the scorer", 'Yes'),
 (14, 'Flick-on or headed knock-down to the scorer', 'Yes: the flick-on is the last touch'),
 (15, 'Winning a penalty or a free kick', 'No'),
 (16, 'Goal direct from a free kick or corner', 'No: unassisted_direct_free_kick / unassisted_direct_corner'),
 (17, 'Penalty', 'No (unassisted_penalty), unless the taker passes to a team-mate who scores'),
 (18, 'Own goal by an opponent', 'No assist'),
]: rules.append(list(row))
rules.column_dimensions['A'].width = 5; rules.column_dimensions['B'].width = 80; rules.column_dimensions['C'].width = 60
rules.merge_cells('A2:C2'); rules.row_dimensions[2].height = 45

wb.save(OUT)
for v in videos: print(v[0], v[4])
