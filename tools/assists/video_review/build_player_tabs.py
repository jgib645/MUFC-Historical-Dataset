"""Player goal-video tabs for the video_review workbook: one tab per MUTV player compilation,
one row per goal the video shows (that player's competitive United goals, in date order).
Same columns as the season tabs, so the importer and its one-claim-per-goal rule cover them.
python build_player_tabs.py <repo dir> <out.xlsx>"""
import csv, sys, os
sys.path.insert(0, os.path.join(sys.argv[1], 'tools', 'assists'))
from scorers import parse_scorers, norm
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.utils import get_column_letter

REPO, OUT = sys.argv[1:3]
B = 'https://www.manutd.com/en/mutv/videos/detail/'
M = [m for m in csv.DictReader(open(os.path.join(REPO, 'data/published/mufc_matches.csv'), encoding='utf-8'))
     if m['counts_as_competitive'] == 'true']
M.sort(key=lambda m: (m['match_date'], m['match_id']))
known = {}
p = os.path.join(REPO, 'data/published/mufc_goal_assists.csv')
for r in csv.DictReader(open(p, encoding='utf-8')):
    if r['goal_list_position']:
        known[(r['match_id'], int(r['goal_list_position']))] = (f"{r['assister_name']} " if r['assister_name'] else '') + f"[{r['goal_assist_status']}; {r['source_types']}]"
COMP = {'PREMIER_LEAGUE': 'Premier League', 'FIRST_DIV': 'First Division', 'SECOND_DIV': 'Second Division', 'FA_CUP': 'FA Cup',
        'LEAGUE_CUP': 'League Cup', 'EUROPEAN_CUP': 'European Cup / Champions League', 'UEFA_CUP': 'UEFA Cup / Europa League',
        'CHARITY_SHIELD': 'Charity / Community Shield', 'UEFA_SUPER_CUP': 'UEFA Super Cup', 'CUP_WINNERS_CUP': "Cup Winners' Cup",
        'CLUB_WORLD_CUP': 'Club World Cup', 'INTERCONTINENTAL_CUP': 'Intercontinental Cup'}

# (tab, scorer name in MUFCInfo, video title, slug, length, goals MUTV states, filter)
V = [
 ('Rooney', 'Wayne Rooney', 'All The Goals: Wayne Rooney', 'all-the-goals-wayne-rooney', '1:40:00', 253, None),
 ('Giggs', 'Ryan Giggs', 'All The Goals: Ryan Giggs', 'all-the-goals-ryan-giggs', '1:09:00', 168, None),
 ('Hughes', 'Mark Hughes', 'All The Goals: Mark Hughes', 'all-the-goals-mark-hughes', '23:14', 163, None),
 ('Scholes', 'Paul Scholes', 'All The Goals: Paul Scholes', 'all-the-goals-paul-scholes', '46:29', 155, None),
 ('van Nistelrooy', 'Ruud van Nistelrooy', 'All The Goals: Ruud van Nistelrooy', 'all-the-goals-ruud-van-nistelrooy', '45:55', 150, None),
 ('Ronaldo', 'Cristiano Ronaldo', 'All The Goals: Cristiano Ronaldo', 'all-the-goals-cristiano-ronaldo', '59:32', 145, None),
 ('McClair', 'Brian McClair', 'All The Goals: Brian McClair', 'all-the-goals-brian-mcclair', '34:56', None, None),
 ('Solskjaer', 'Ole Gunnar Solskjaer', 'All The Goals: Ole Gunnar Solskjaer', 'all-the-goals-ole-gunnar-solskjaer', '46:39', 126, None),
 ('Cole', 'Andrew Cole', 'All The Goals: Andy Cole', 'all-the-goals-andy-cole-at-manchester-united', '45:48', None, None),
 ('Rashford 101', 'Marcus Rashford', 'All The Goals: Marcus Rashford', 'marcus-rashford-all-the-goals-first-100-goals-for-man-utd', '1:00:00', 101, ('first', 101)),
 ('Fernandes 100', 'Bruno Fernandes', 'All 100 Goals: Fernandes the centurion', 'all-the-goals-bruno-fernandes-100-for-man-utd', '55:20', 100, ('first', 100)),
 ('Martial', 'Anthony Martial', 'Every goal Martial scored for United', 'all-90-goals-scored-by-man-utd-forward-anthony-martial', '47:51', 90, None),
 ('Beckham', 'David Beckham', 'All The Goals: David Beckham', 'all-the-goals-david-beckham-85-strikes-for-man-utd', '26:35', 85, None),
 ('Cantona', 'Eric Cantona', 'All The Goals: Eric Cantona', 'all-the-goals-eric-cantona', '23:07', 82, None),
 ('Yorke', 'Dwight Yorke', 'All The Goals: Dwight Yorke', 'all-the-goals-dwight-yorke', '23:08', 66, None),
 ('Hernandez', 'Javier Hernandez', 'All The Goals: Javier Hernandez', 'all-the-goals-scored-by-former-man-utd-striker-javier-chicharito-hernandez', '13:25', None, None),
 ('van Persie', 'Robin van Persie', 'All The Goals: Robin van Persie', 'all-the-goals-robin-van-persie', '23:16', None, None),
 ('Berbatov', 'Dimitar Berbatov', 'All The Goals: Dimitar Berbatov', 'all-the-goals-dimitar-berbatov', '23:14', 56, None),
 ('Keane', 'Roy Keane', 'All The Goals: Roy Keane', 'all-the-goals-roy-keane', '23:08', 51, None),
 ('Mata', 'Juan Mata', 'All The Goals: Juan Mata', 'watch-all-the-51-goals-scored-by-juan-mata-for-man-utd', '13:35', 51, None),
 ('Sheringham', 'Teddy Sheringham', 'All The Goals: Teddy Sheringham', 'all-the-goals-teddy-sheringham', '23:02', None, None),
 ('Lukaku', 'Romelu Lukaku', 'All The Goals: Romelu Lukaku', 'all-the-goals-for-man-utd-by-romelu-lukaku', '34:40', 42, None),
 ('Saha', 'Louis Saha', 'All The Goals: Louis Saha', 'all-the-goals-louis-saha', '23:10', 42, None),
 ('Nani', 'Nani', 'All The Goals: Nani', 'all-the-goals-nani', '23:14', 41, None),
 ('Pogba', 'Paul Pogba', 'All The Goals: Paul Pogba', 'all-the-united-goals-paul-pogba', '16:23', 39, None),
 ('Irwin', 'Denis Irwin', 'All The Goals: Denis Irwin', 'all-the-goals-denis-irwin', '11:30', 33, None),
 ('Ince', 'Paul Ince', 'All The Goals: Paul Ince', 'all-the-goals-paul-ince', '11:30', 29, None),
 ('Welbeck', 'Danny Welbeck', 'All the Goals: Danny Welbeck', 'all-the-goals-danny-welbeck', '11:30', 29, None),
 ('McTominay', 'Scott McTominay', 'All The Goals: Scott McTominay', 'all-the-goals-scott-mctominay-for-man-utd', '12:41', 29, None),
 ('Park', 'Ji-sung Park', 'All The Goals: Ji-sung Park', 'all-the-goals-ji-sung-park', '11:30', 27, None),
 ('Butt', 'Nicky Butt', 'All The Goals: Nicky Butt', 'all-the-goals-nicky-butt', '11:30', 26, None),
 ('Fletcher', 'Darren Fletcher', 'All The Goals: Darren Fletcher', 'all-the-goals-darren-fletcher', '11:30', 24, None),
 ('Carrick', 'Michael Carrick', 'All The Goals: Michael Carrick', 'all-the-goals-michael-carrick', '11:30', None, None),
 ('Fellaini', 'Marouane Fellaini', 'All The Goals: Marouane Fellaini', 'all-the-goals-marouane-fellaini', '12:41', 22, None),
 ('Herrera', 'Ander Herrera', 'All The Goals: Ander Herrera', 'all-the-goals-ander-herrera-20-strikes-for-man-utd', '2:42', 20, None),
 ('Casemiro 18', 'Casemiro', "Eighteen goals by United's no.18", 'casemiro-18-goals-for-man-utd-so-far', '7:59', 18, ('first', 18)),
 ('Forlan', 'Diego Forlan', 'All The Goals: Diego Forlan', 'all-the-goals-diego-forlan', '11:30', None, None),
 ('Amad 16', 'Amad Diallo', 'All the Goals: Amad', 'amad-all-the-goals-for-man-utd-so-far', '8:00', 16, ('first', 16)),
 ('Fred', 'Fred', 'All The Goals: Fred', 'all-the-goals-fred-for-man-utd', '4:27', 14, None),
 ('Mkhitaryan', 'Henrikh Mkhitaryan', 'All The Goals: Henrikh Mkhitaryan', 'all-the-goals-henrikh-mkhitaryan', '4:40', None, None),
 ('James', 'Daniel James', 'All The Goals: Daniel James', 'all-the-goals-daniel-james-for-man-utd', '3:50', 9, None),
 ('Eriksen', 'Christian Eriksen', 'All The Goals: Christian Eriksen', 'all-the-goals-christian-eriksen-at-man-utd', '6:18', 8, None),
 ('Kagawa', 'Shinji Kagawa', 'All The Goals: Shinji Kagawa', 'all-the-goals-shinji-kagawa', '3:03', None, None),
 ('Ibrahimovic 16-17', 'Zlatan Ibrahimovic', "Zlatan's 28 goals in 2016/17", 'all-the-goals-zlatan-ibrahimovic', '11:30', 28, ('season', '2016-17', None)),
 ('van Nistelrooy 02-03 PL', 'Ruud van Nistelrooy', 'When Ruud won the Golden Boot (2002/03 PL)', 'united-archive-every-ruud-van-nistelrooy-pl-goal-from-2002-03', '10:48', None, ('season', '2002-03', 'PREMIER_LEAGUE')),
 ('Charlton (selection)', 'Bobby Charlton', 'Goals, Goals, Goals: Bobby Charlton', 'goals-goals-goals-bobby-charlton', '11:30', None, ('selection',)),
 ('Robson top 10', 'Bryan Robson', 'Robson’s top 10 goals are all stunners', 'watch-bryan-robson-top-10-goals-for-man-utd', '3:26', 10, ('selection',)),
 ('Hughes top 10', 'Mark Hughes', 'Top 10 goals: Mark Hughes', 'top-10-goals-by-mark-hughes-for-manchester-united', '3:35', 10, ('selection',)),
 ('Sheringham 00-01 PL', 'Teddy Sheringham', 'When Teddy turned back the clock (2000/01 PL)', 'united-archive-teddy-sheringham-premier-league-goals-from-2000-01-season', '5:31', 15, ('season', '2000-01', 'PREMIER_LEAGUE')),
]

def minute_txt(g):
    if g['minute'] is None: return '??'
    return f"{g['minute']}+{g['added']}" if g['added'] else str(g['minute'])

STATUS = ['assisted', 'no_assist', 'unassisted_direct_free_kick', 'unassisted_direct_corner', 'unassisted_penalty', 'own_goal', 'unclear', 'not_shown_in_video']
KIND = ['pass', 'cross', 'cutback', 'through_ball', 'long_pass', 'corner', 'free_kick', 'throw_in', 'flick_on', 'headed_knockdown', 'one_two', 'backheel', 'mis_hit_shot', 'goal_kick_or_keeper', 'other']
HEAD = ['player_goal_no', 'match_id', 'date', 'competition', 'round', 'opponent', 'venue', 'score', 'minute', 'scorer', 'goal_note',
        'already_known', 'video_source', 'assister', 'assist_status', 'assist_kind', 'notes', 'video_url', 'goal_ref', 'goal_list_position']
FILL = {'video_source', 'assister', 'assist_status', 'assist_kind', 'notes', 'video_url'}
WID = [6, 9, 11, 18, 10, 20, 6, 6, 7, 22, 10, 28, 30, 20, 22, 16, 30, 40, 8, 8]
YEL = PatternFill('solid', fgColor='FFF2CC'); GRY = PatternFill('solid', fgColor='E7E6E6'); BOLD = Font(bold=True)

wb = Workbook(); idx = wb.active; idx.title = 'Player videos'
idx.append(['Player goal videos (MUTV). Copy the tabs you want into mufc_assists_video_review.xlsx. Each row is one goal; fill it as on the season tabs. A goal already filled on a season tab is counted once.'])
idx['A1'].font = Font(bold=True, size=12)
idx.append(['tab', 'video', 'length', 'goals MUTV states', 'goals listed', 'check', 'link'])
for c in idx[2]: c.font = BOLD
for tab, name, title, slug, length, stated, flt in V:
    key = norm(name); rows = []
    for m in M:
        if flt and flt[0] == 'season' and (m['season_id'] != flt[1] or (flt[2] and m['competition_code'] != flt[2])):
            continue
        gl, _ = parse_scorers(m['mufc_scorers'])
        for i, g in enumerate(gl, 1):
            g['number'] = i
        for g in sorted(gl, key=lambda g: (g['minute'] is None, (g['minute'] or 0) + g['added'] / 100)):
            if not g['og'] and norm(g['name']) == key:
                rows.append((m, g))
    sel = bool(flt and flt[0] == 'selection')
    if flt and flt[0] == 'first':
        rows = rows[:flt[1]]
    url = B + slug
    ws = wb.create_sheet(tab)
    ws.append([title]); ws['A1'].font = Font(bold=True, size=13)
    ws.append([url]); ws['A2'].hyperlink = url; ws['A2'].style = 'Hyperlink'
    ws.append([f'Length {length}. {len(rows)} goals by {name} for United in competitive matches, in date order' +
               (f' (MUTV says {stated})' if stated and not sel else '') +
               ('. This video shows a SELECTION of these goals, not all of them: fill only the goals you see and leave the rest blank.' if sel else '') +
               ' Fill the yellow columns; grey = penalty, nothing needed.'])
    ws.append(HEAD)
    for c in ws[4]: c.font = BOLD
    for n, (m, g) in enumerate(rows, 1):
        k = known.get((m['match_id'], g['number']), '')
        if g['pen'] and not k: k = '[unassisted_penalty; rule 17]'
        ws.append([n, m['match_id'], m['match_date'], COMP.get(m['competition_code'], m['raw_competition_name']), m['raw_round_name'],
                   m['opponent_name'], {'home': 'H', 'away': 'A'}.get(m['venue_type'], 'N'), f"{m['mufc_goals']}-{m['opponent_goals']}",
                   minute_txt(g), g['name'], 'penalty' if g['pen'] else '', k, title + ' (MUTV)', '', '', '', '', url,
                   '' if g['minute'] is None else g['minute'] + g['added'], g['number']])
        for i, h in enumerate(HEAD, 1):
            if h in FILL: ws.cell(ws.max_row, i).fill = GRY if g['pen'] else YEL
    last = max(ws.max_row, 5)
    for col, vals in (('O', STATUS), ('P', KIND)):
        dv = DataValidation(type='list', formula1='"' + ','.join(vals) + '"', allow_blank=True); dv.showErrorMessage = False
        ws.add_data_validation(dv); dv.add(f'{col}5:{col}{last}')
    for i, w in enumerate(WID, 1): ws.column_dimensions[get_column_letter(i)].width = w
    ws.column_dimensions['S'].hidden = True; ws.column_dimensions['T'].hidden = True
    ws.freeze_panes = 'B5'
    idx.append([tab, title, length, stated or '', len(rows), 'selection' if sel else '' if not stated else ('matches' if stated == len(rows) else 'differs'), url])
    idx.cell(idx.max_row, 1).hyperlink = f"#'{tab}'!A1"
for i, w in enumerate([22, 46, 8, 10, 10, 9, 60], 1): idx.column_dimensions[get_column_letter(i)].width = w
wb.save(OUT)
print(len(V), 'tabs')
for r in idx.iter_rows(min_row=3, values_only=True):
    if r[5] == 'differs' or not r[4]: print(r[:6])
