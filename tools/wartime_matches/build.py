"""Append wartime matches (1915-16 to 1918-19 and 1939-40 to 1945-46) to the match register.

Owner request 2026-12-05: keep wartime football "to honour the effort of those players". These matches are added in
full but are not official: counts_as_competitive = false and match_category = wartime (set by tools/match_links/build.py),
so official totals do not change and analysts can include them on purpose.

Source: Wikipedia season pages (MUFCInfo and mufc1878.com do not cover wartime regional football). Cache:
raw_cache/wikipedia_wartime_seasons_2026-12-05.tar.gz. Rows already in the register on the same date are kept
(MUFCInfo/mufc1878 stay the authority) and listed in wartime_matches_overlap.csv. Line-ups are not given by the
source; scorers are kept as text and, where the name links to a known United player, in mufc_wartime_scorers.csv.

Usage: python tools/wartime_matches/build.py <wiki_html_dir> <data/published> <mufc_players.csv>
Run before tools/match_links/build.py.
"""
import csv, glob, json, os, re, sys, collections
from bs4 import BeautifulSoup
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'early_matches'))
import build as early  # parse_season, parse_date, clean, scorers, name_map, footnotes

RETRIEVED = '2026-12-05'

def section_code(sec, season):
    s = sec.lower()
    if 'principal tournament' in s: return 'WARTIME_LANCASHIRE_PRINCIPAL', 'Lancashire Section Principal Tournament'
    if 'subsidiary tournament' in s: return 'WARTIME_LANCASHIRE_SUBSIDIARY', 'Lancashire Section Subsidiary Tournament'
    if 'second championship' in s: return 'WARTIME_LEAGUE_SECOND_CHAMPIONSHIP', 'Football League War League North, Second Championship'
    if 'war league cup' in s: return 'WAR_LEAGUE_CUP', 'Football League War Cup'
    if 'war league' in s: return 'WARTIME_REGIONAL_LEAGUE', sec
    return None, None

def home_ground(d):
    # Old Trafford was bomb-damaged on 11 March 1941; United played home games at Maine Road until 1949.
    return 'Maine Road' if '1941-03-11' <= d < '1949-08-24' else 'Old Trafford'

MANAGERS = [  # (start, end, staff_id, name, role_code, tenure_id, slug)  from mufc_staff_tenures.csv
    ('1914-12-28', '1921-10-31', 'S00006', 'John Robson', 'manager', 'T00006', 'john-robson'),
    ('1937-11-09', '1945-02-15', 'S00010', 'Walter Crickmer', 'caretaker_manager', 'T00012', 'walter-crickmer'),
    ('1945-10-01', '1969-08-11', 'S00012', 'Matt Busby', 'manager', 'T00013', 'matt-busby'),
]

NICK = {'wilf': 'wilfred', 'bill': 'william', 'billy': 'william', 'willie': 'william', 'johnny': 'john', 'jack': 'john',
        'charlie': 'charles', 'alf': 'alfred', 'harry': 'henry', 'tommy': 'thomas', 'tom': 'thomas', 'ted': 'edward',
        'fred': 'frederick', 'jimmy': 'james', 'jim': 'james', 'bert': 'herbert', 'stan': 'stanley', 'joe': 'joseph'}

def first_key(n):
    n = n.lower().strip('.'); return NICK.get(n, n)

def player_index(players_csv):
    rows = []
    for p in csv.DictReader(open(players_csv, encoding='utf-8')):
        names = {p['display_name'], re.sub(r'"[^"]*"\s*', '', p['full_name'])} | set(filter(None, (p.get('aliases') or '').split('|')))
        nick = re.findall(r'"([^"]+)"', p['full_name'])
        toks = [n.replace(' Snr', '').replace(' Jnr', '').split() for n in names if n]
        firsts = {first_key(x) for t in toks for x in t[:-1]} | {first_key(x) for x in nick}  # every given name
        sur = {t[-1].lower() for t in toks if t}
        y0 = int((p['mufc_first_season'] or '0')[:4] or 0); y1 = int((p['mufc_last_season'] or '0')[:4] or 0)
        rows.append((p['canonical_player_id'], firsts, sur, y0, y1))
    return rows

def match_player(who, year, idx):
    """Exact first-name (allowing nicknames) + surname, then unique surname, among players whose United career
    spans the war years (first season up to 3 years after, or the first post-war season for a full-name match;
    last season up to 8 years before)."""
    t = who.replace('Sr.', '').replace('Jr.', '').split()
    if not t: return '', 'unmatched_possible_guest'
    sur = t[-1].lower(); fi = first_key(t[0]) if len(t) > 1 else None
    era = [r for r in idx if r[3] and r[3] <= year + 3 and r[4] >= year - 8 and sur in r[2]]
    if fi and len(fi) > 1:
        # Full first name: allow players signed before or during the war who debuted officially up to 1946-47.
        wide = [r for r in idx if r[3] and r[3] <= max(year + 3, 1946 if year >= 1939 else 1919) and r[4] >= year - 8 and sur in r[2]]
        hit = [r for r in wide if fi in r[1]]
        if len(hit) == 1: return hit[0][0], 'matched_by_name'
    elif fi:  # initial only
        hit = [r for r in era if any(f.startswith(fi) for f in r[1])]
        if len(hit) == 1: return hit[0][0], 'matched_by_surname_and_initial'
    if fi and len(fi) == 1 and era and not any(f.startswith(fi) for f in era[0][1]):
        return '', 'ambiguous'
    if len(era) == 1 and not (fi and len(fi) > 1 and fi not in era[0][1]):
        return era[0][0], 'matched_by_surname'
    return '', 'ambiguous' if era else 'unmatched_possible_guest'

def main(wiki_dir, out, players_csv):
    reg_path = f'{out}/mufc_matches.csv'
    reg = list(csv.DictReader(open(reg_path, encoding='utf-8')))
    H = list(reg[0].keys())
    if any(m['competition_code'].startswith(('WARTIME_', 'WAR_')) for m in reg):
        print('wartime matches already present; nothing to do'); return
    by_date = collections.defaultdict(list)
    for m in reg: by_date[m['match_date']].append(m)
    next_id = max(int(m['match_id'][1:]) for m in reg) + 1
    pidx = player_index(players_csv)
    new, overlap, scorer_rows, staff_rows = [], [], [], []
    for path in sorted(glob.glob(f'{wiki_dir}/19*.html')):
        soup = BeautifulSoup(open(path, encoding='utf-8'), 'lxml')
        rows = early.parse_season(path, soup)
        cand = collections.defaultdict(set)
        for r in rows:
            if 'Scorers' in r['rec']:
                for k, v in early.name_map(r['rec']['Scorers']).items(): cand[k].add(v)
        season_names = {k: next(iter(v)) for k, v in cand.items() if len(v) == 1}
        for r in rows:
            rec = r['rec']; d = early.parse_date(rec['Date'].get_text(' ', strip=True))
            code, comp_name = section_code(r['section'] or '', r['season'])
            opp = early.clean((rec.get('Opponents') or rec.get('Opponent')).get_text(' ', strip=True))
            res_raw = rec['Result F–A'].get_text(' ', strip=True)
            sc = re.search(r'(\d+)\s*[–-]\s*(\d+)', res_raw)
            mg, og = (int(sc.group(1)), int(sc.group(2))) if sc else (None, None)
            if by_date.get(d):
                m = by_date[d][0]
                overlap.append(dict(match_id=m['match_id'], match_date=d, register_competition=m['competition_code'],
                                    wikipedia_section=r['section'], register_opponent=m['opponent_name'], wikipedia_opponent=opp,
                                    register_score=f"{m['mufc_goals']}-{m['opponent_goals']}", wikipedia_score=f'{mg}-{og}',
                                    action='kept register row', wikipedia_url=r['url']))
                continue
            if not code:
                overlap.append(dict(match_id='', match_date=d, register_competition='', wikipedia_section=r['section'],
                                    register_opponent='', wikipedia_opponent=opp, register_score='', wikipedia_score=f'{mg}-{og}',
                                    action='skipped: unmapped section', wikipedia_url=r['url']))
                continue
            ha = early.clean((rec.get('H / A') or rec.get('Venue')).get_text(' ', strip=True))
            vt, ground = {'H': ('home', home_ground(d)), 'A': ('away', ''), 'N': ('neutral', '')}.get(ha, ('', ''))
            att = early.clean(rec['Attendance'].get_text(' ', strip=True)) if 'Attendance' in rec else ''
            att_n = re.sub(r'\D', '', att) if re.fullmatch(r'[\d,]+', att or '') else ''
            mufc_sc, sc_raw = early.scorers(rec['Scorers'], season_names) if 'Scorers' in rec else ('', '')
            mufc_sc = re.sub(r',\s*(Sr|Jr)\.', r' \1.', mufc_sc)  # "John Aston, Sr." is one name
            rnd = early.clean(rec['Round'].get_text(' ', strip=True)) if 'Round' in rec else ''
            notes = early.footnotes(soup, r['tr'])
            res = '' if mg is None else ('win' if mg > og else 'draw' if mg == og else 'loss')
            mgr = next((x for x in MANAGERS if x[0] <= d < x[1]), None)
            mid = f'M{next_id:05d}'; next_id += 1
            extra = ['Wartime match; not an official competitive match (owner ruling 2026-12-05). Teams often included guest players.']
            if vt == 'home': extra.append(f'Ground inferred from the club\'s home ground at the time ({ground}).')
            if not mgr: extra.append('No manager tenure covers this date (Busby was appointed in Feb 1945 but took charge in Oct 1945).')
            row = {k: '' for k in H}
            row.update(match_id=mid, season_id=early.season_id(r['season']), competition_code=code, raw_competition_name=r['section'],
                match_date=d, match_date_status='observed', match_date_granularity='day', match_status='played',
                counts_as_competitive='false', club_name_at_time='Manchester United', venue_type=vt,
                venue_type_status='observed' if ha in ('H', 'A', 'N') else 'unknown', ground_name=ground,
                opponent_name=opp, raw_opponent_name=opp, raw_round_name=rnd,
                mufc_goals='' if mg is None else mg, mufc_goals_status='unknown' if mg is None else ('zero' if mg == 0 else 'observed'),
                opponent_goals='' if og is None else og, opponent_goals_status='unknown' if og is None else ('zero' if og == 0 else 'observed'),
                result=res, result_status='calculated' if res else 'unknown',
                decided_by='not_applicable' if code != 'WAR_LEAGUE_CUP' else '',
                decided_by_status='not_applicable' if code != 'WAR_LEAGUE_CUP' else 'unknown',
                attendance=att_n, attendance_status='observed' if att_n else 'unknown', mufc_scorers=mufc_sc,
                match_note=' '.join(extra + notes), mufcinfo_manager='',
                needs_review='true' if 'unknown' in mufc_sc else 'false', review_reason='some scorers unknown' if 'unknown' in mufc_sc else '',
                source_url=r['url'], retrieved_at=RETRIEVED, data_origin='raw_observation', verification_status='single_source')
            new.append(row); by_date[d].append(row)
            if mgr:
                staff_rows.append(dict(match_id=mid, staff_id=mgr[2], staff_name=mgr[3], role_code=mgr[4], tenure_id=mgr[5],
                                       link_basis='derived_from_tenure', in_charge_of_team='true', in_charge_of_team_status='calculated',
                                       absence_note='', link_note='Wartime match; manager from the tenure in force on the date',
                                       needs_review='false', source_url='https://www.mufcinfo.com/manupag/managers/'))
            # Scorers linked to a known United player (by the Wikipedia link target or exact display name).
            for part in filter(None, (mufc_sc or '').split(', ')):
                m2 = re.match(r'(.+?)(?: \((\d+)\))?$', part)
                who, n = m2.group(1).strip(), int(m2.group(2) or 1)
                if who.startswith(('own goal', 'unknown scorer')): continue
                pid, st = match_player(who, int(d[:4]), pidx)
                scorer_rows.append(dict(match_id=mid, match_date=d, scorer_name=who, goals=n,
                                        canonical_player_id=pid, canonical_player_id_status=st,
                                        source_url=r['url']))
    with open(reg_path, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, H); w.writeheader(); w.writerows(reg + new)
    sp = f'{out}/mufc_match_staff.csv'
    st = list(csv.DictReader(open(sp, encoding='utf-8')))
    with open(sp, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, list(st[0].keys())); w.writeheader(); w.writerows(st + staff_rows)
    for name, rows in (('wartime_matches_overlap.csv', overlap), ('mufc_wartime_scorers.csv', scorer_rows)):
        with open(f'{out}/{name}', 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    print(json.dumps(dict(added=len(new), first=new[0]['match_id'], last=new[-1]['match_id'],
                          by_competition=collections.Counter(r['competition_code'] for r in new),
                          by_season=collections.Counter(r['season_id'] for r in new), overlap=len(overlap),
                          skipped=[o for o in overlap if o['action'].startswith('skipped')],
                          manager_links=len(staff_rows), scorer_rows=len(scorer_rows),
                          scorer_link_status=collections.Counter(s['canonical_player_id_status'] for s in scorer_rows)), indent=1, default=str))

if __name__ == '__main__':
    main(*sys.argv[1:4])
