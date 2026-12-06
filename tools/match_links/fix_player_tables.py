"""Corrections to the Stage 3 player tables found by the analyst gap audit (docs/ANALYST_GAP_AUDIT.md).

Usage: python tools/match_links/fix_player_tables.py <player_tables_dir> <mufc_matches.csv>
Edits the CSVs in place and is idempotent (each fix checks whether it is already applied).

1. competitions.csv: add the four codes used by the 1880-1902 matches (FOOTBALL_ALLIANCE, THE_COMBINATION,
   MANCHESTER_SENIOR_CUP, FRIENDLY).
   It also adds the five wartime competition codes used by tools/wartime_matches/build.py.
2. mufc_seasons.csv: add the seasons that matches use but the table lacks, and replace the pre-1892 note
   "only FA Cup matches are recorded as competitive" (owner ruling 2026-12-05: Alliance and Combination are official leagues).
3. Stoppage-time goals: goal times written 90'+2' were counted as two goals. Correct the six affected player-match rows
   and the competition, season, breakdown and finals rows built from them.
"""
import csv, os, sys, collections

def read(p):
    with open(p, encoding='utf-8') as f:
        r = csv.DictReader(f); return r.fieldnames, list(r)

def write(p, h, rows):
    with open(p, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, h); w.writeheader(); w.writerows(rows)

W = 'https://en.wikipedia.org/wiki/'
NEW_COMPS = [
    # code, raw, normalized, category, scope, governing body, valid_from, valid_to
    ('FOOTBALL_ALLIANCE', 'Football Alliance', 'Football Alliance', 'league', 'domestic', 'Football Alliance', '1889-90', '1891-92'),
    ('THE_COMBINATION', 'The Combination', 'The Combination', 'league', 'domestic', 'The Combination', '1888-89', '1910-11'),
    ('MANCHESTER_SENIOR_CUP', 'Manchester Senior Cup', 'Manchester and District Senior Cup', 'cup', 'domestic', 'Manchester FA', '1884-85', ''),
    ('FRIENDLY', 'Friendly', 'Friendly match', 'other', 'domestic', '', '1878-79', ''),
    # Wartime competitions (owner ruling 2026-12-05: kept, not official; see README_WARTIME.md)
    ('WARTIME_LANCASHIRE_PRINCIPAL', 'Lancashire Section Principal Tournament', 'Football League Lancashire Section (Principal Tournament)', 'league', 'domestic', 'The Football League', '1915-16', '1918-19'),
    ('WARTIME_LANCASHIRE_SUBSIDIARY', 'Lancashire Section Subsidiary Tournament', 'Football League Lancashire Section (Subsidiary Tournament)', 'league', 'domestic', 'The Football League', '1915-16', '1918-19'),
    ('WARTIME_REGIONAL_LEAGUE', 'War League Western Division|War League North Regional League|War League North Regional League First Championship', 'Football League War League (regional)', 'league', 'domestic', 'The Football League', '1939-40', '1945-46'),
    ('WARTIME_LEAGUE_SECOND_CHAMPIONSHIP', 'War League North Regional League Second Championship', 'Football League North, Second Championship', 'league', 'domestic', 'The Football League', '1941-42', '1944-45'),
    ('WAR_LEAGUE_CUP', 'War League Cup', 'Football League War Cup', 'cup', 'domestic', 'The Football League', '1939-40', '1940-41'),
]

def fix_competitions(d):
    p = os.path.join(d, 'competitions.csv'); h, rows = read(p)
    have = {r['competition_code'] for r in rows}; n = 0
    for code, raw, norm, cat, scope, body, vf, vt in NEW_COMPS:
        if code in have: continue
        rows.append({'competition_code': code, 'raw_competition_name': raw, 'normalized_competition_name': norm,
                     'competition_category': cat, 'competition_category_status': 'observed', 'competition_scope': scope,
                     'participant_type': 'club', 'edition_title': '', 'edition_title_status': '', 'governing_body': body,
                     'governing_body_status': 'observed' if body else 'not_applicable' if code == 'FRIENDLY' else '', 'valid_from': vf, 'valid_to': vt}); n += 1
    write(p, h, rows); return n

OLD_NOTE = 'Before Football League membership; only FA Cup matches are recorded as competitive (MUFCInfo).'
PRE_LEAGUE_NOTE = ('Before Football League membership. FA Cup, Manchester Senior Cup and Lancashire Cup matches are official '
                   'cup matches (owner ruling 2026-12-05); friendlies are not competitive.')
LEAGUE_BEFORE_FL = {'1888-89': 'THE_COMBINATION', '1889-90': 'FOOTBALL_ALLIANCE', '1890-91': 'FOOTBALL_ALLIANCE', '1891-92': 'FOOTBALL_ALLIANCE'}

def fix_seasons(d, matches):
    p = os.path.join(d, 'mufc_seasons.csv'); h, rows = read(p)
    have = {r['season_id'] for r in rows}; n = 0
    for sid in sorted({m['season_id'] for m in matches} - have):
        y = int(sid[:4]); wartime = 1939 <= y <= 1945 or 1915 <= y <= 1918
        rows.append({'season_id': sid, 'season_type': 'wartime' if wartime else 'regular', 'start_date': '', 'start_date_status': '',
                     'end_date': '', 'end_date_status': '', 'identity_code': 'MANCHESTER_UNITED' if y >= 1902 else 'NEWTON_HEATH_LYR',
                     'primary_ground_code': '', 'primary_ground_code_status': '', 'league_competition_code': '',
                     'league_competition_code_status': 'not_applicable', 'league_tier': '', 'league_tier_status': 'not_applicable',
                     'season_note': 'Wartime season: regional wartime football, kept but not official (owner ruling 2026-12-05).'
                     if wartime else PRE_LEAGUE_NOTE, 'needs_review': 'true'}); n += 1
    for r in rows:
        if r['season_note'].startswith('Wartime season: only the Lancashire Cup'):
            r['season_note'] = 'Wartime season: regional wartime football, kept but not official (owner ruling 2026-12-05).'
        if r['season_note'] == OLD_NOTE:
            r['season_note'] = PRE_LEAGUE_NOTE
        if r['season_id'] in LEAGUE_BEFORE_FL:
            r['league_competition_code'] = LEAGUE_BEFORE_FL[r['season_id']]
            r['league_competition_code_status'] = 'observed'
            r['league_tier_status'] = 'not_applicable'   # outside the Football League pyramid numbering
            r['season_note'] = (PRE_LEAGUE_NOTE.replace('Before Football League membership.',
                                f'Before Football League membership; league football in {r["league_competition_code"].replace("_", " ").title()} (official league, owner ruling 2026-12-05).'))
    rows.sort(key=lambda r: r['season_id'])
    write(p, h, rows); return n

# (match_date, display-name fragment, goal times as written on MUFCInfo)
STOPPAGE = [('1983-03-12', 'Stapleton', "90'+2'"), ('1999-05-26', 'Sheringham', "90' +1'"), ('1999-05-26', 'Solskj', "90' +3'"),
            ('2012-02-26', 'Giggs', "90'+2'"), ('2017-03-19', 'Valencia', "90'+3'"), ('2018-08-19', 'Pogba', "90'+4' (pen)")]

def dec(row, col):
    v = int(row[col]) - 1
    row[col] = str(v)
    if v == 0 and row.get(col + '_status') in ('calculated', 'observed'):
        row[col + '_status'] = 'zero'

def fix_stoppage(d, matches):
    mid = {m['match_date']: m for m in matches}
    names = {r['canonical_player_id']: r['display_name'] for r in read(os.path.join(d, 'mufc_players.csv'))[1]}
    pa = os.path.join(d, 'mufc_match_appearances.csv'); ha, apps = read(pa)
    hits = []
    for date, frag, _ in STOPPAGE:
        m = mid[date]
        rows = [a for a in apps if a['match_id'] == m['match_id'] and frag in names[a['canonical_player_id']]]
        assert len(rows) == 1, (date, frag)
        a = rows[0]
        if int(a['goals']) <= 1:
            continue  # already fixed
        dec(a, 'goals'); hits.append((a['canonical_player_id'], a['season_id'], a['competition_code'], date))
    if not hits:
        return 0
    write(pa, ha, apps)
    comps = {r['competition_code']: r for r in read(os.path.join(d, 'competitions.csv'))[1]}
    for fname, key in (('mufc_competition_stats.csv', lambda r, h: (r['canonical_player_id'], r['season_id'], r['competition_code']) == h[:3]),
                       ('mufc_seasonal_stats.csv', lambda r, h: (r['canonical_player_id'], r['season_id']) == h[:2]),
                       ('mufc_seasonal_breakdown.csv', lambda r, h: (r['canonical_player_id'], r['season_id']) == h[:2]
                        and (r['competition_scope'], r['competition_category']) == (comps[h[2]]['competition_scope'], comps[h[2]]['competition_category']))):
        p = os.path.join(d, fname); h, rows = read(p)
        for hit in hits:
            t = [r for r in rows if key(r, hit)]
            assert len(t) == 1, (fname, hit)
            dec(t[0], 'goals')
        write(p, h, rows)
    p = os.path.join(d, 'mufc_finals.csv'); h, rows = read(p)
    for hit in hits:
        for r in rows:
            if (r['canonical_player_id'], r['competition_code'], r['final_match_date']) == (hit[0], hit[2], hit[3]):
                dec(r, 'goals_in_final')
    write(p, h, rows)
    return len(hits)

def main(d, matches_csv):
    matches = read(matches_csv)[1]
    print({'competitions_added': fix_competitions(d), 'seasons_added': fix_seasons(d, matches),
           'stoppage_goal_rows_fixed': fix_stoppage(d, matches)})

if __name__ == '__main__':
    main(*sys.argv[1:3])
