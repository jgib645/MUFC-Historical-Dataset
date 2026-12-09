"""Season-by-season assist worksheet: one tab per season, all competitive matches, newest first.
python build_season_worksheet.py <repo dir> <data_exchange dir> <out.xlsx> [first_season] [skip,seasons]"""
import csv, sys, os
sys.path.insert(0, os.path.join(sys.argv[1], 'tools', 'assists'))
from scorers import parse_scorers
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.utils import get_column_letter

REPO, DX, OUT = sys.argv[1:4]
FIRST = sys.argv[4] if len(sys.argv) > 4 else '1945-46'
SKIP = set(x for x in sys.argv[5].split(',') if x) if len(sys.argv) > 5 else set()
B = 'https://www.manutd.com/en/mutv/videos/detail/'
M = [m for m in csv.DictReader(open(f'{DX}/part7_published/mufc_matches.csv')) if m['counts_as_competitive'] == 'true']
COMP = {'PREMIER_LEAGUE': 'Premier League', 'FIRST_DIV': 'First Division', 'SECOND_DIV': 'Second Division', 'FA_CUP': 'FA Cup',
        'LEAGUE_CUP': 'League Cup', 'EUROPEAN_CUP': 'European Cup / Champions League', 'UEFA_CUP': 'UEFA Cup / Europa League',
        'CHARITY_SHIELD': 'Charity / Community Shield', 'UEFA_SUPER_CUP': 'UEFA Super Cup', 'CUP_WINNERS_CUP': "Cup Winners' Cup",
        'CLUB_WORLD_CUP': 'Club World Cup', 'INTERCONTINENTAL_CUP': 'Intercontinental Cup', 'INTER_CITIES_FAIRS_CUP': 'Fairs Cup'}

known = {}
for r in csv.DictReader(open(f'{DX}/assists/mufc_goal_assists.csv')):
    if r['goal_list_position']:
        known[(r['match_id'], int(r['goal_list_position']))] = (f"{r['assister_name']} " if r['assister_name'] else '') + f"[{r['goal_assist_status']}; {r['source_types']}]"

# catalogued MUTV videos: (title, url, rule(match, goal_no_in_season_for_rule) -> bool)
PLBOX = {f'{y}-{str(y+1)[2:]}' for y in range(1992, 2020)}
def video_for(season, m, cum):
    c = m['competition_code']
    if season in PLBOX and c == 'PREMIER_LEAGUE':
        if season == '2019-20' and cum['pl'] > 11: return None
        return f"{season.replace('-', '/')} PL Goals (MUTV)", B + f'web-man-utd-2000-premier-league-goals-{season}-season'
    if season == '1990-91' and c == 'CUP_WINNERS_CUP':
        return "1991 Cup Winners' Cup: All the Goals (MUTV)", B + 'all-the-goals-1991-cup-winners-cup-win'
    if season == '2025-26' and cum['all'] <= 50:
        return 'Watch all 50 goals in 2025/26 (MUTV)', B + 'watch-all-50-goals-man-utd-have-scored-in-2025-26-so-far'
    if m['match_date'].startswith('2023'):
        return 'All 105 goals we scored in 2023 (MUTV)', B + 'all-the-goals-man-utd-every-goal-scored-in-2023'
    return None

def minute_txt(g):
    if g['minute'] is None: return '??'
    return f"{g['minute']}+{g['added']}" if g['added'] else str(g['minute'])

STATUS = ['assisted', 'no_assist', 'unassisted_direct_free_kick', 'unassisted_direct_corner', 'unassisted_penalty', 'own_goal', 'unclear', 'not_shown_in_video']
KIND = ['pass', 'cross', 'cutback', 'through_ball', 'long_pass', 'corner', 'free_kick', 'throw_in', 'flick_on', 'headed_knockdown', 'one_two', 'backheel', 'mis_hit_shot', 'goal_kick_or_keeper', 'other']
HEAD = ['season_goal_no', 'match_id', 'date', 'competition', 'round', 'opponent', 'venue', 'score', 'minute', 'scorer', 'goal_note',
        'already_known', 'video_source', 'assister', 'assist_status', 'assist_kind', 'notes', 'video_url', 'goal_ref', 'goal_list_position']
FILL = {'video_source', 'assister', 'assist_status', 'assist_kind', 'notes'}
WID = [6, 9, 11, 18, 10, 20, 6, 6, 7, 22, 10, 28, 30, 20, 22, 16, 30, 40, 8, 8]
YEL = PatternFill('solid', fgColor='FFF2CC'); GRY = PatternFill('solid', fgColor='E7E6E6'); BOLD = Font(bold=True)

seasons = sorted({m['season_id'] for m in M if m['season_id'] >= FIRST and m['season_id'] not in SKIP}, reverse=True)
wb = Workbook(); readme = wb.active; readme.title = 'How to use'
rules = wb.create_sheet('Assist rules'); idx = wb.create_sheet('Seasons')
idx.append(['tab', 'goals', 'MUTV videos already catalogued', 'rows filled'])
for c in idx[1]: c.font = BOLD
for s in seasons:
    ms = sorted([m for m in M if m['season_id'] == s], key=lambda x: (x['match_date'], x['match_id']))
    ws = wb.create_sheet(s)
    rows, cum, vids = [], {'pl': 0, 'all': 0}, {}
    for m in ms:
        gl, _ = parse_scorers(m['mufc_scorers'])
        for i, g in enumerate(gl, 1): g['number'] = i
        for g in sorted(gl, key=lambda g: (g['minute'] is None, (g['minute'] or 0) + g['added'] / 100)):
            cum['all'] += 1; cum['pl'] += m['competition_code'] == 'PREMIER_LEAGUE'
            v = video_for(s, m, cum)
            if v: vids[v[0]] = vids.get(v[0], 0) + 1
            rows.append((m, g, v))
    ws.append([f'{s}: all competitive matches ({len(rows)} United goals), in date order']); ws['A1'].font = Font(bold=True, size=13)
    ws.append(['MUTV videos already catalogued: ' + ('; '.join(f'{t} covers {n} rows' for t, n in vids.items()) if vids else 'none found. Type the video name (MUTV, YouTube, etc.) in video_source for each goal you record.')])
    ws.append(['Fill the yellow columns. video_source is pre-filled where a catalogued video covers the goal; overwrite it if you used another video, and put the link in video_url if you have one. Grey = penalty or own goal, nothing needed.'])
    ws.append(HEAD)
    for c in ws[4]: c.font = BOLD
    for n, (m, g, v) in enumerate(rows, 1):
        k = 'own goal: no assist (rule 18)' if g['og'] else known.get((m['match_id'], g['number']), '')
        if g['pen'] and not g['og'] and not k: k = '[unassisted_penalty; rule 17]'
        ws.append([n, m['match_id'], m['match_date'], COMP.get(m['competition_code'], m['raw_competition_name']), m['raw_round_name'],
                   m['opponent_name'], {'home': 'H', 'away': 'A'}.get(m['venue_type'], 'N'), f"{m['mufc_goals']}-{m['opponent_goals']}",
                   minute_txt(g), g['name'], 'own goal' if g['og'] else 'penalty' if g['pen'] else '', k,
                   v[0] if v else '', '', '', '', '', v[1] if v else '',
                   '' if g['minute'] is None else g['minute'] + g['added'], g['number']])
        r = ws.max_row
        for i, h in enumerate(HEAD, 1):
            if h in FILL or h == 'video_url': ws.cell(r, i).fill = GRY if (g['og'] or g['pen']) else YEL
    last = max(ws.max_row, 5)
    for col, vals in (('O', STATUS), ('P', KIND)):
        dv = DataValidation(type='list', formula1='"' + ','.join(vals) + '"', allow_blank=True); dv.showErrorMessage = False
        ws.add_data_validation(dv); dv.add(f'{col}5:{col}{last}')
    for i, w in enumerate(WID, 1): ws.column_dimensions[get_column_letter(i)].width = w
    ws.column_dimensions['S'].hidden = True; ws.column_dimensions['T'].hidden = True
    ws.freeze_panes = 'B5'
    idx.append([s, len(rows), '; '.join(vids) or '', f"=COUNTA('{s}'!O5:O1000)"])
    idx.cell(idx.max_row, 1).hyperlink = f"#'{s}'!A1"
# Assist reels: free entry (one row per assist seen in a player's assist / goal-involvement reel)
ws = wb.create_sheet('Assist reels')
ws.append(['Assist and goal-involvement reels: one row per assist you see. The import finds the goal by date, scorer and minute.'])
ws['A1'].font = Font(bold=True, size=12)
REELS = [('Bruno’s first 100 United assists', 'bruno-fernandes-all-the-assists-so-far', '28:24', 'Bruno Fernandes'),
         ("Ronaldo's stunning 2008/09 season (PL)", 'united-archive-cristiano-ronaldo-goal-involvements-200809-premier-league-season', '9:37', 'Cristiano Ronaldo'),
         ('When Rooney dominated 2009/10 (PL)', 'united-archive-wayne-rooney-goal-involvements-from-2009-10-premier-league-season', '11:20', 'Wayne Rooney'),
         ('Nani in 2010/11: 9 goals, 14 assists (PL)', 'united-archive-nani-every-goal-and-assist-from-2010-11-premier-league-season', '9:38', 'Nani'),
         ('Berbatov 2010/11: 20 goals, 4 assists (PL)', 'united-archive-dimitar-berbatov-goal-involvements-201011-premier-league-season', '7:33', 'Dimitar Berbatov'),
         ("RvP's iconic 2012/13 season (PL)", 'united-archive-robin-van-persie-goal-involvements-201213-premier-league-season', '14:04', 'Robin van Persie'),
         ("Martial 2015/16: 11 goals, 3 assists (PL)", 'united-archive-anthony-martial-premier-league-goals-and-assists-201516-season', '5:38', 'Anthony Martial')]
ws.append(['reel', 'link', 'length', 'player'])
for c in ws[2]: c.font = BOLD
for t, sl, l, p in REELS:
    ws.append([t, B + sl, l, p]); ws.cell(ws.max_row, 2).hyperlink = B + sl
ws.append([])
REEL_HEAD = ['video_source', 'date', 'opponent', 'scorer', 'minute', 'assister', 'assist_kind', 'notes']
ws.append(REEL_HEAD)
hr = ws.max_row
for c in ws[hr]: c.font = BOLD
for r in range(hr + 1, hr + 301):
    for c in range(1, len(REEL_HEAD) + 1): ws.cell(r, c).fill = YEL
dv = DataValidation(type='list', formula1='"' + ','.join(KIND) + '"', allow_blank=True); dv.showErrorMessage = False
ws.add_data_validation(dv); dv.add(f'G{hr+1}:G{hr+300}')
for i, w in enumerate([40, 11, 20, 22, 8, 22, 18, 40], 1): ws.column_dimensions[get_column_letter(i)].width = w
idx.append(['Assist reels', '', 'Bruno 100 assists + 6 season goal-involvement reels (free entry)', f"=COUNTA('Assist reels'!F{hr+1}:F{hr+300})"])
idx.cell(idx.max_row, 1).hyperlink = "#'Assist reels'!A1"
for i, w in enumerate([10, 8, 70, 12], 1): idx.column_dimensions[get_column_letter(i)].width = w

for line in [
    'Season-by-season assist worksheet (all competitions)',
    '',
    f'One tab per season, newest first, {seasons[0]} back to {seasons[-1]} ({len(seasons)} seasons). ' + ('Skipped: ' + ', '.join(sorted(SKIP)) + ' (already done in the first worksheet).' if SKIP else ''),
    'Each row is one United goal in a competitive match (league, FA Cup, League Cup, Europe, Shields, Super Cup, Club World Cup), in date order, then minute.',
    'Pre-season friendlies and wartime matches are not listed (they are not official games).',
    '',
    'For each goal you can see on video, fill the yellow columns:',
    '  video_source: the name of the video you watched (pre-filled where a catalogued MUTV video covers the goal; overwrite it if you used another).',
    '  video_url: the link, if you have one (optional).',
    '  assister: the United player who made the assist.',
    '  assist_status: assisted / no_assist / unassisted_direct_free_kick / unassisted_direct_corner / unclear / not_shown_in_video.',
    '  assist_kind: pass, cross, corner, etc. (optional).   notes: anything the Assist rules tab asks you to flag.',
    'Grey rows (penalties, own goals) need nothing unless the video shows something different.',
    'already_known shows any assist the dataset already has. If you see something different, record what you see: both are kept and marked disputed.',
    'Leave a row blank if you have no footage. A blank row stays "unknown"; it never becomes "no assist".',
    '',
    'Assist reels: free-entry tab for the Bruno 100-assists reel and the season goal-and-assist reels; name the reel in video_source.',
    'The Seasons tab links every season, lists the catalogued MUTV videos, and counts how many rows you have filled.',
    'Save the file as mufc_assists_video_review.xlsx in tools/assists/video_review/ in the repository; filled rows load as video_review assists credited to you.',
    'A 2022-23 tab copied from the first MUTV worksheet (no video_source column) also loads: its video title is used as the source.',
]:
    readme.append([line])
readme['A1'].font = Font(bold=True, size=14); readme.column_dimensions['A'].width = 140

rules.append(['Assist definition (owner-approved 9 Dec 2026, follows Opta Goal Assist)']); rules['A1'].font = Font(bold=True, size=13)
rules.append(["An assist is the last touch by a United team-mate before the goal, when the ball goes from that touch to the scorer without an opponent's save, block or clearance, and without hitting the woodwork. At most one assist per goal; no second assists."])
rules.merge_cells('A2:C2'); rules['A2'].alignment = Alignment(wrap_text=True); rules.row_dimensions[2].height = 45
rules.append([]); rules.append(['#', 'Situation', 'Assist?'])
for c in rules[4]: c.font = BOLD
for row in [(1, 'Intentional pass or cross to the scorer', 'Yes'), (2, 'Pass to the scorer that an opponent deflects but still reaches him', 'Yes'),
 (3, 'Pass meant for another player that an opponent deflects to the scorer', 'No, unless it would have reached the scorer anyway'),
 (4, 'Rebound from a blocked shot', 'No'), (5, "Rebound from a goalkeeper's save", 'No'), (6, 'Shot hits the post or bar and the rebound falls to the scorer', 'No'),
 (7, 'Intentional pass played off the woodwork to the scorer', 'No (note it)'), (8, 'Cross that comes off the woodwork to the scorer', 'No'),
 (9, 'Pass to the scorer, whose first shot is saved or blocked and who scores the rebound', 'No (note it)'),
 (10, 'A shot that a team-mate deflects or redirects into the goal', 'Yes: shooter gets the assist (note it)'),
 (11, 'A shot that touches two or more team-mates before going in', 'No (note it)'), (12, 'Indirect free kick, corner or throw-in played to the scorer', 'Yes'),
 (13, "Goal kick or goalkeeper's throw or kick straight to the scorer", 'Yes'), (14, 'Flick-on or headed knock-down to the scorer', 'Yes: the flick-on is the last touch'),
 (15, 'Winning a penalty or a free kick', 'No'), (16, 'Goal direct from a free kick or corner', 'No: unassisted_direct_free_kick / unassisted_direct_corner'),
 (17, 'Penalty', 'No (unassisted_penalty), unless the taker passes to a team-mate who scores'), (18, 'Own goal by an opponent', 'No assist')]:
    rules.append(list(row))
rules.column_dimensions['A'].width = 5; rules.column_dimensions['B'].width = 80; rules.column_dimensions['C'].width = 60
wb.save(OUT)
print(len(seasons), seasons[0], seasons[-1], sum(1 for _ in M))
