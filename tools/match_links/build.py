"""Link every match to an ownership period and a captain.

Usage:
  python tools/match_links/build.py <published_dir> <player_tables_dir> <finals_cache_dir> <mufcinfo_matches.jsonl>

<published_dir>     holds mufc_matches.csv and mufc_ownership_stakes.csv (Part 7). Outputs are written here.
<player_tables_dir> holds mufc_players.csv, mufc_match_appearances.csv and mufc_seasonal_captaincy.csv (Stage 3).
                    After all PRs are merged this is the same folder as <published_dir>.
<finals_cache_dir>  the extracted awards cache (raw_cache/awards_pages_2026-12-05.tar.gz): finals.json + wkf/*.html.
<mufcinfo_matches.jsonl> the parsed MUFCInfo match pages (match notes are searched for named captains).

Writes:
  mufc_ownership_periods.csv   one row per ownership period (half-open dates)
  mufc_matches.csv             adds ownership_period_id, ownership_period_status, opponent_id (idempotent: re-running replaces them)
  mufc_opponents.csv           one row per opponent name as used in mufc_matches, with an opponent_id per club lineage
  mufc_match_captains.csv      one row per match: observed captain where a source names one, plus a separate
                               derived field from the season's club captain
"""
import csv, json, os, re, sys, unicodedata, collections, html as H

RETRIEVED = '2026-12-05'
WIKI = 'https://en.wikipedia.org/wiki/'
MI = 'https://www.mufcinfo.com/manupag/match_data/match_sql.php?my_match_date='

# ---------------------------------------------------------------- ownership periods
# start (inclusive) | end (exclusive) | boundary precision of the START | era | structure | controlling owner ids | name | note | sources
# Boundaries follow mufc_ownership_stakes.csv; where a stake date is only a year or month, the date used is the best
# documented one and the precision says how exact it is. Matches inside an imprecise start window are flagged.
PERIODS = [
    ('1878-01-01', '1892-06-01', 'year', 'newton_heath', 'works_club', 'OW00001',
     'Newton Heath LYR (railway works club)', 'Works team of the Lancashire and Yorkshire Railway depot; run by a committee, no share capital.',
     WIKI + 'History_of_Manchester_United_F.C._(1878%E2%80%931945)'),
    ('1892-06-01', '1902-03-01', 'season', 'newton_heath', 'members_limited_company', 'OW00002',
     'Newton Heath FC Ltd (shareholders, no controlling owner)', 'Independent of the railway and a limited company by the start of 1892-93; wound up Jan 1902.',
     WIKI + 'History_of_Manchester_United_F.C._(1878%E2%80%931945)'),
    ('1902-03-01', '1927-10-24', 'month', 'davies', 'benefactor_owner', 'OW00003',
     'John Henry Davies', 'Davies and three businessmen rescued the club (announced March 1902); Davies was chairman until his death on 24 Oct 1927.',
     WIKI + 'John_Henry_Davies'),
    ('1927-10-24', '1931-12-01', 'day', 'interregnum', 'board_no_controlling_owner', '',
     'Board after Davies (no controlling owner)', 'G. H. Lawton chairman; club in debt until Gibson invested in Dec 1931.',
     WIKI + 'History_of_Manchester_United_F.C._(1878%E2%80%931945)'),
    ('1931-12-01', '1951-09-01', 'month', 'gibson', 'benefactor_owner', 'OW00004',
     'James W. Gibson', 'Owner from December 1931 until his death in September 1951.', WIKI + 'James_W._Gibson'),
    ('1951-09-01', '1964-01-01', 'month', 'gibson', 'board_no_controlling_owner', 'OW00005',
     'Gibson family holding, board-run (Hardman chairman)', 'Lillian Gibson largest holder but not controlling; Harold Hardman chairman.',
     WIKI + 'James_W._Gibson'),
    ('1964-01-01', '1980-02-25', 'month', 'edwards', 'majority_owner', 'OW00007',
     'Louis Edwards', 'Accumulated 54% and took control Jan 1964; died 25 Feb 1980.', WIKI + 'Martin_Edwards'),
    ('1980-02-25', '1991-06-01', 'day', 'edwards', 'majority_owner', 'OW00008',
     'Martin Edwards (private company)', 'Inherited control on his father\'s death; chairman from 22 Mar 1980.', WIKI + 'Martin_Edwards'),
    ('1991-06-01', '2005-05-12', 'month', 'plc', 'listed_plc', 'OW00009',
     'Manchester United plc (London Stock Exchange)', 'Floated June 1991; widely held, Edwards chairman to 2002; ends when the Glazers passed 50%.',
     WIKI + 'History_of_Manchester_United_F.C._(1986%E2%80%932013)'),
    ('2005-05-12', '2012-08-10', 'day', 'glazer', 'leveraged_private', 'OW00013;OW00014',
     'Glazer family (Red Football, private)', 'Leveraged takeover; delisted 22 Jun 2005.', WIKI + 'Glazer_ownership_of_Manchester_United'),
    ('2012-08-10', '2024-02-20', 'day', 'glazer', 'listed_dual_class', 'OW00013',
     'Glazer family (NYSE listing)', 'Class A shares floated on the NYSE; Glazers keep voting control through Class B shares.',
     WIKI + 'Glazer_ownership_of_Manchester_United'),
    ('2024-02-20', '', 'day', 'glazer_ineos', 'listed_dual_class_with_strategic_minority', 'OW00013;OW00017',
     'Glazer family with Ratcliffe/INEOS minority', 'Ratcliffe bought about 25% and took over football operations; Glazers keep majority.',
     WIKI + 'Glazer_ownership_of_Manchester_United'),
]

def month_end(d, prec):
    """End (exclusive) of the uncertainty window that starts at d."""
    y, m = int(d[:4]), int(d[5:7])
    if prec == 'month':
        return f'{y + (m == 12)}-{(m % 12) + 1:02d}-01'
    if prec == 'year':
        return f'{y + 1}-01-01'
    return d

def build_periods(pub):
    rows = []
    for i, p in enumerate(PERIODS, 1):
        st, en, prec, era, struct, owners, name, note, src = p
        rows.append({'ownership_period_id': f'OP{i:02d}', 'period_name': name, 'ownership_era': era, 'ownership_structure': struct,
                     'start_date': st, 'start_date_precision': prec, 'end_date': en,
                     'end_date_status': 'observed' if en else 'ongoing', 'controlling_owner_ids': owners,
                     'has_controlling_owner': 'false' if struct in ('board_no_controlling_owner', 'members_limited_company', 'listed_plc') else 'true',
                     'period_note': note, 'source_url': src, 'retrieved_at': RETRIEVED})
    write(os.path.join(pub, 'mufc_ownership_periods.csv'), rows)
    return rows

def period_for(date, periods):
    """Half-open rule: start <= date < end. Partial dates (YYYY or YYYY-MM) use their first day."""
    d = (date + '-01-01')[:10] if len(date) == 4 else (date + '-01')[:10] if len(date) == 7 else date
    for i, p in enumerate(periods):
        if p['start_date'] <= d and (not p['end_date'] or d < p['end_date']):
            status = 'derived'
            if i > 0 and p['start_date_precision'] in ('month', 'year') and d < month_end(p['start_date'], p['start_date_precision']):
                status = 'boundary_uncertain'
            nxt = periods[i + 1] if i + 1 < len(periods) else None
            if nxt and nxt['start_date_precision'] in ('month', 'year') and nxt['start_date'][:4] == d[:4] and nxt['start_date_precision'] == 'year':
                status = 'boundary_uncertain'
            if len(date) < 10:
                status = 'boundary_uncertain' if status != 'derived' else 'derived_partial_date'
            return p['ownership_period_id'], status
    return '', 'unknown'

# ---------------------------------------------------------------- match category
# Owner ruling 2026-12-05: expunged, void and wartime matches are kept "to honour the effort of those players", but
# they are not official. counts_as_competitive is false for every category except `official`, so official totals do
# not change; filter on match_category to include any of them on purpose.
WAR_WINDOWS = [('1915-09-01', '1919-08-30'), ('1939-09-03', '1946-08-31')]
CATEGORIES = ('official', 'expunged', 'void', 'abandoned', 'wartime', 'friendly', 'preseason')

def match_category(m):
    if m['match_status'] in ('expunged', 'void', 'abandoned'):
        return m['match_status']
    if m['competition_code'] == 'FRIENDLY':
        return 'friendly'
    if any(a <= m['match_date'] < b for a, b in WAR_WINDOWS) and m['competition_code'] != 'FA_CUP':
        return 'wartime'   # the 1945-46 FA Cup was a full official competition
    if m['counts_as_competitive'] == 'false':
        return 'preseason'  # Watney Cup (owner ruling: pre-season matches are not official)
    return 'official'

# ---------------------------------------------------------------- helpers
def read(path):
    with open(path, encoding='utf-8') as f:
        return list(csv.DictReader(f))

def write(path, rows, header=None):
    header = header or list(rows[0].keys())
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, header); w.writeheader(); w.writerows(rows)

def norm(s):
    s = unicodedata.normalize('NFKD', s or '').encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z ]', '', re.sub(r'[-.\']', ' ', s)).split()

# ---------------------------------------------------------------- captains
# MUFCInfo match notes that name the United captain FOR THAT MATCH (curated by hand from every note that says
# captain/skipper; notes about opponents' captains, former/future captains or absent captains are left out).
MUFCINFO_NOTES = {
    '1898-01-01': ('Harry Stafford', 'sent off for a foul on Newton Heath Captain Harry Stafford'),
    '1905-11-04': ('Charlie Roberts', 'captain Charlie Roberts had to appeal to them to "mend their manners"'),
    '1974-04-29': ('Brian Greenhoff', 'Both Greenhoff brothers are captains of their respective sides'),
    '1978-09-02': ('Martin Buchan', 'Captain Martin Buchan scores a late equaliser from long range'),
    '1986-03-05': ('Bryan Robson', "Bryan Robson 3' injures his shoulder ... the Utd skipper"),
    '1989-01-07': ('Bryan Robson', 'Captain Bryan Robson is stretchered off after a clash of heads'),
    '1990-09-04': ('Steve Bruce', "Captain Steve Bruce 70' is the 1st player to be sent off under the new FIFA rules"),
    '2001-12-01': ('Roy Keane', 'starting with skipper Roy Keane alongside Laurent Blanc'),
    '2002-05-11': ('Denis Irwin', 'Denis Irwin captained the Reds on his 527th and last appearance'),
    '2002-11-09': ('Gary Neville', 'Captain Gary Neville is dispossessed by Goater'),
    '2016-02-18': ('Michael Carrick', 'Carrick is captain in absence of Rooney'),
    '2019-09-25': ('Axel Tuanzebe', 'Axel Tuanzebe is named as captain'),
    '2019-10-24': ('Harry Maguire', 'Harry Maguire is named Captain'),
    '2020-10-20': ('Bruno Fernandes', 'Bruno Fernandes is named Captain in the absence of Harry Maguire'),
    '2021-01-09': ('Scott McTominay', 'Scott McTominay captains Utd'),
    '2021-11-28': ('Bruno Fernandes', 'Fernandes is captain'),
    '2022-02-20': ('Harry Maguire', 'captain Harry Maguire nods home'),
    '2023-12-17': ('Scott McTominay', 'Scott McTominay is named captain'),
    '2024-05-06': ('Carlos Casemiro', 'Casemiro is named as Captain'),
    '2024-10-24': ('Lisandro Martinez', 'Lisandro Martinez is named captain in the absence of Bruno Fernandes'),
    '2024-12-26': ('Bruno Fernandes', "Manchester United captain Bruno Fernandes 47' is sent of for a second bookable offence"),
    '2025-05-01': ('Bruno Fernandes', 'captain Bruno Fernandes scores the resulting penalty'),
}

CAP_RX = re.compile(r'<a[^>]*title="([^"]+)"[^>]*>([^<]+)</a>\s*(?:<[^>]+>\s*)*\(\s*(?:<a[^>]*>|<abbr[^>]*>)?\s*c(?:aptain)?\s*(?:</a>|</abbr>)?\s*\)', re.I)

def wiki_captains(path):
    t = open(path, encoding='utf-8', errors='replace').read()
    return [(H.unescape(m.group(1)), H.unescape(m.group(2))) for m in CAP_RX.finditer(t)]

def match_lineup(names, lineup, players):
    """Return the lineup player whose name matches any of names (full-name, then unique surname)."""
    hits = set()
    for nm in names:
        toks = norm(re.sub(r'\s*\(.*?\)', '', nm))
        if not toks:
            continue
        for pid in lineup:
            p = players[pid]
            for cand in (p['display_name'], p['full_name'], *(p.get('aliases') or '').split(';')):
                c = norm(cand)
                if c and (c == toks or (len(toks) > 1 and c[-1] == toks[-1] and c[0] == toks[0])):
                    hits.add(pid)
    if len(hits) == 1:
        return hits.pop()
    if not hits:
        for nm in names:
            sur = norm(re.sub(r'\s*\(.*?\)', '', nm))[-1:]
            cand = [pid for pid in lineup if norm(players[pid]['display_name'])[-1:] == sur]
            if len(cand) == 1:
                return cand[0]
    return None

def build_captains(pub, ptd, finals_dir, jsonl, matches):
    players = {r['canonical_player_id']: r for r in read(os.path.join(ptd, 'mufc_players.csv'))}
    apps = collections.defaultdict(dict)
    for r in read(os.path.join(ptd, 'mufc_match_appearances.csv')):
        apps[r['match_id']][r['canonical_player_id']] = r['role']
    seasonal = collections.defaultdict(list)
    for r in read(os.path.join(ptd, 'mufc_seasonal_captaincy.csv')):
        if r['seasonal_captain'] == 'Yes':
            seasonal[r['season_id']].append(r)
    by_date = collections.defaultdict(list)
    for m in matches:
        by_date[m['match_date']].append(m['match_id'])

    observed, problems = {}, []
    # 1. Wikipedia final articles: line-up tables mark the captain with (c).
    for f in json.load(open(os.path.join(finals_dir, 'finals.json'), encoding='utf-8')):
        page = os.path.join(finals_dir, 'wkf', f['wiki'] + '.html')
        mid = f['match_id']
        if not os.path.exists(page) or not apps.get(mid):
            problems.append((mid, 'no cached page or no line-up')); continue
        caps = wiki_captains(page)
        lineup = [p for p, role in apps[mid].items() if role == 'starter'] or list(apps[mid])
        hit = [pid for pid in {match_lineup([t, x], lineup, players) for t, x in caps} if pid]
        if len(hit) == 1:
            observed[mid] = (hit[0], 'wikipedia', WIKI + f['wiki'], 'Line-up in the match article marks him (c)')
        else:
            problems.append((mid, f'{len(caps)} (c) marks, {len(hit)} matched to the United line-up'))
    # 2. MUFCInfo match notes (MUFCInfo is the authority, so these win over Wikipedia).
    for date, (sur, quote) in MUFCINFO_NOTES.items():
        for mid in by_date.get(date, []):
            pid = match_lineup([sur], list(apps.get(mid, {})), players)
            if pid:
                prev = observed.get(mid)
                if prev and prev[0] != pid:
                    problems.append((mid, f'Wikipedia captain {prev[0]} differs from MUFCInfo {pid}; MUFCInfo kept'))
                observed[mid] = (pid, 'mufcinfo', MI + date, f'MUFCInfo match note: "{quote}"')
            else:
                problems.append((mid, f'MUFCInfo note names {sur} but no unique line-up match'))

    out = []
    for m in matches:
        mid, sid = m['match_id'], m['season_id']
        lineup = apps.get(mid, {})
        obs = observed.get(mid)
        caps = seasonal.get(sid, [])
        # Season captain(s) in force on the match date; dated captaincy rows narrow it, undated ones apply all season.
        dated = [c for c in caps if c['captaincy_start_date'] and c['captaincy_start_date'] <= m['match_date']
                 and (not c['captaincy_end_date'] or m['match_date'] < c['captaincy_end_date'])]
        cands = dated or [c for c in caps if not c['captaincy_start_date']]
        sc = cands[0]['canonical_player_id'] if len(cands) == 1 else ''
        if not caps:
            sc_status, der, basis = 'unknown', '', 'no_season_captain_recorded'
        elif not sc:
            sc_status, der, basis = 'ambiguous', '', 'multiple_season_captains'
        else:
            sc_status = 'observed'
            if not lineup:
                der, basis = '', 'no_line_up'
            elif lineup.get(sc) == 'starter':
                der, basis = sc, 'season_captain_started'
            elif sc in lineup:
                der, basis = '', 'season_captain_came_off_bench'
            else:
                der, basis = '', 'season_captain_did_not_play'
        out.append({
            'match_id': mid, 'season_id': sid, 'match_date': m['match_date'],
            'captain_player_id': obs[0] if obs else '',
            'captain_status': 'observed' if obs else 'unknown',
            'captain_source': obs[1] if obs else '',
            'captain_evidence': obs[3] if obs else '',
            'season_captain_player_id': sc, 'season_captain_status': sc_status,
            'season_captain_in_line_up': ('starter' if lineup.get(sc) == 'starter' else 'substitute' if sc in lineup else 'absent') if sc and lineup else '',
            'derived_captain_player_id': der, 'derived_captain_basis': basis,
            'source_url': obs[2] if obs else '', 'retrieved_at': RETRIEVED,
        })
    write(os.path.join(pub, 'mufc_match_captains.csv'), out)
    return out, problems

def main(pub, ptd, finals_dir, jsonl):
    periods = build_periods(pub)
    path = os.path.join(pub, 'mufc_matches.csv')
    matches = read(path)
    added = ('ownership_period_id', 'ownership_period_status', 'opponent_id', 'match_category')
    hdr = [h for h in matches[0].keys() if h not in added]
    i = hdr.index('season_id') + 1
    hdr = hdr[:i] + ['ownership_period_id', 'ownership_period_status'] + hdr[i:]
    i = hdr.index('counts_as_competitive') + 1
    hdr = hdr[:i] + ['match_category'] + hdr[i:]
    i = hdr.index('opponent_name')
    hdr = hdr[:i] + ['opponent_id'] + hdr[i:]
    opp = build_opponents(pub, matches)
    for m in matches:
        m['ownership_period_id'], m['ownership_period_status'] = period_for(m['match_date'], periods)
        m['opponent_id'] = opp[m['opponent_name']]
        m['match_category'] = match_category(m)
        if m['match_category'] != 'official':
            m['counts_as_competitive'] = 'false'
    write(path, matches, hdr)
    caps, problems = build_captains(pub, ptd, finals_dir, jsonl, matches)
    rep = {
        'matches': len(matches),
        'matches_per_period': collections.Counter(m['ownership_period_id'] for m in matches),
        'ownership_period_status': collections.Counter(m['ownership_period_status'] for m in matches),
        'match_category': collections.Counter(m['match_category'] for m in matches),
        'captain_observed': collections.Counter(c['captain_source'] for c in caps if c['captain_status'] == 'observed'),
        'derived_captain_basis': collections.Counter(c['derived_captain_basis'] for c in caps),
        'captain_problems': problems,
    }
    with open(os.path.join(pub, 'match_links_report.json'), 'w', encoding='utf-8') as f:
        json.dump(rep, f, indent=1, default=str)
    print(json.dumps(rep, indent=1, default=str))


# ---------------------------------------------------------------- opponents
# One opponent_id per club lineage, so a club's record survives renames (Ardwick -> Manchester City and so on).
# MUFCInfo uses today's names for most clubs (e.g. "Arsenal" for Woolwich Arsenal in 1894); rows added from Wikipedia
# for 1880-1902 use the name at the time. Both point to the same opponent_id.
LINEAGE = {  # name in mufc_matches.opponent_name -> lineage (canonical current) name
    'Ardwick': 'Manchester City', 'Small Heath': 'Birmingham City', 'The Wednesday': 'Sheffield Wednesday',
    'Stoke': 'Stoke City', 'Burslem Port Vale': 'Port Vale', 'Walsall Town Swifts': 'Walsall',
    'Southport Central': 'Southport', 'Southport Vulcan': 'Southport', 'Chester': 'Chester City',
    'Bradford': 'Bradford Park Avenue',  # wartime pages link "Bradford" to Bradford Park Avenue A.F.C.
    'Croatia Zagreb': 'Dinamo Zagreb', 'FCSB': 'FCSB (Steaua Bucharest)',
}
LINEAGE_NOTE = {
    'Wimbledon': 'Original Wimbledon FC; relocated in 2003 and became Milton Keynes Dons in 2004. Kept as a separate opponent because the lineage is disputed (AFC Wimbledon claims the heritage).',
    'Milton Keynes Dons': 'Successor company of Wimbledon FC (see Wimbledon); kept separate.',
    'Burton United': 'Formed 1901 by the merger of Burton Swifts and Burton Wanderers; kept separate from both.',
    'Sunderland Albion': 'A separate club from Sunderland (1888-1892).',
}
PARENT = {'Bolton Wanderers reserves': 'Bolton Wanderers', 'Blackburn Olympic XI': 'Blackburn Olympic', 'Bootle Reserves': 'Bootle',
          "Astley Bridge 'A'": 'Astley Bridge', 'Astley Bridge Reserves': 'Astley Bridge'}
COUNTRY = {
    'AC Milan': 'Italy', 'ASK Vorwarts': 'Germany (East Germany at the time)', 'AZ Alkmaar': 'Netherlands', 'Aa Aalborg': 'Denmark',
    'Ajax Amsterdam': 'Netherlands', 'Anderlecht': 'Belgium', 'Atalanta': 'Italy', 'Athinaikos': 'Greece', 'Athletic Bilbao': 'Spain',
    'Atletico Madrid': 'Spain', 'Barcelona': 'Spain', 'Bari': 'Italy', 'Basel': 'Switzerland', 'Bayer 04 Leverkusen': 'Germany',
    'Bayern Munich': 'Germany', 'Benfica': 'Portugal', 'Besiktas JK': 'Turkey', 'Boavista': 'Portugal', 'Bodo Glimt': 'Norway',
    'Bordeaux': 'France', 'Borussia Dortmund': 'Germany', 'Brondby': 'Denmark', 'Bursaspor': 'Turkey', 'CFR Cluj': 'Romania',
    'CSKA Moscow': 'Russia', 'Celta Vigo': 'Spain', 'Celtic': 'Scotland', 'Club Brugge': 'Belgium', 'Como': 'Italy',
    'Copenhagen': 'Denmark', 'Croatia Zagreb': 'Croatia', 'Debreceni Vsc': 'Hungary', 'Deportivo La Coruna': 'Spain',
    'Dinamo Bucharest': 'Romania', 'Djurgardens IF': 'Sweden', 'Dukla Prague': 'Czech Republic (Czechoslovakia at the time)',
    'Dundee United': 'Scotland', 'Dynamo Kiev': 'Ukraine (Soviet Union at the time)', 'Estudiantes De La Plata': 'Argentina',
    'FC Astana': 'Kazakhstan', 'FC Midtjylland': 'Denmark', 'FC Twente': 'Netherlands', 'FCSB': 'Romania', 'Fenerbahce': 'Turkey',
    'Ferencvaros': 'Hungary', 'Feyenoord': 'Netherlands', 'Fiorentina': 'Italy', 'Galatasaray': 'Turkey', 'Gamba Osaka': 'Japan',
    'Gornik Zabrze': 'Poland', 'Gothenburg': 'Sweden', 'Granada CF': 'Spain', 'Hellas Verona': 'Italy', 'Hibernians': 'Malta',
    'Hjk Helsinki': 'Finland', 'Honved': 'Hungary', 'Inter Milan': 'Italy', 'Istanbul Basaksehir': 'Turkey', 'Juventus': 'Italy',
    'Kosice': 'Slovakia', 'LASK Linz': 'Austria', 'LDU Quito': 'Ecuador', 'Lazio': 'Italy', 'Legia Warsaw': 'Poland', 'Lille': 'France',
    'Lks Lodz': 'Poland', 'Maccabi Haifa': 'Israel', 'Monaco': 'Monaco', 'Montpellier Herault': 'France', 'Nantes Atlantique': 'France',
    'Olympiakos Piraeus': 'Greece', 'Olympique Lyonnais': 'France', 'Olympique Marseille': 'France', 'Omonia Nicosia': 'Cyprus',
    'Otelul Galati': 'Romania', 'PAOK': 'Greece', 'PSV Eindhoven': 'Netherlands', 'Palmeiras': 'Brazil', 'Panathinaikos': 'Greece',
    'Paris Saint Germain': 'France', 'Partizan Belgrade': 'Serbia (Yugoslavia at the time)', 'Pecsi Munkas': 'Hungary',
    'Porto': 'Portugal', 'RB Leipzig': 'Germany', 'Raba Vasas Eto': 'Hungary', 'Rangers': 'Scotland', 'Rapid Vienna': 'Austria',
    'Rayos Del Nexaca': 'Mexico', 'Real Betis': 'Spain', 'Real Madrid': 'Spain', 'Real Sociedad': 'Spain',
    'Red Star Belgrade': 'Serbia (Yugoslavia at the time)', 'Roma': 'Italy', 'Rostov': 'Russia', 'Rotor Volgograd': 'Russia',
    'SC Braga': 'Portugal', 'Sabah FK': 'Azerbaijan', 'Saint Etienne': 'France', 'Sarajevo': 'Bosnia and Herzegovina (Yugoslavia at the time)',
    'Schalke 04': 'Germany', 'Sevilla': 'Spain', 'Shakhtar Donetsk': 'Ukraine', 'Shamrock Rovers': 'Republic of Ireland',
    'Sheriff Tiraspol': 'Moldova', 'South Melbourne': 'Australia', 'Sparta Prague': 'Czech Republic', 'Spartak Varna': 'Bulgaria',
    'Sporting Club Lisbon': 'Portugal', 'Strasbourg': 'France', 'Sturm Graz': 'Austria', 'Stuttgart': 'Germany',
    'Torpedo Moscow': 'Russia (Soviet Union at the time)', 'Valencia': 'Spain', 'Vasco Da Gama': 'Brazil', 'Videoton': 'Hungary',
    'Viktoria Plzen': 'Czech Republic', 'Villarreal': 'Spain', 'Waterford': 'Republic of Ireland', 'Widzew Lodz': 'Poland',
    'Willem II': 'Netherlands', 'Wolfsburg': 'Germany', 'Young Boys': 'Switzerland', 'Zalaegerszeg': 'Hungary',
    'Zenit Saint Petersburg': 'Russia', 'Zorya Luhansk': 'Ukraine',
    'Cardiff City': 'Wales', 'Swansea City': 'Wales', 'Newport County': 'Wales', 'Wrexham': 'Wales',
}

def build_opponents(pub, matches):
    names = sorted({m['opponent_name'] for m in matches})
    lineages = sorted({LINEAGE.get(n, n) for n in names})
    # Stable ids: keep the id already published for a lineage; new lineages get the next free number.
    path = os.path.join(pub, 'mufc_opponents.csv')
    lid = {r['lineage_name']: r['opponent_id'] for r in read(path)} if os.path.exists(path) else {}
    nxt = max([int(v[3:]) for v in lid.values()] + [0]) + 1
    for n in lineages:
        if n not in lid:
            lid[n] = f'OPP{nxt:04d}'; nxt += 1
    first, last, count = {}, {}, collections.Counter()
    for m in matches:
        n = m['opponent_name']; count[n] += 1
        first[n] = min(first.get(n, '9999'), m['match_date']); last[n] = max(last.get(n, ''), m['match_date'])
    rows = []
    for n in names:
        lin = LINEAGE.get(n, n)
        par = PARENT.get(n)
        rows.append({'opponent_name': n, 'opponent_id': lid[lin], 'lineage_name': lin,
                     'parent_opponent_id': lid.get(par, '') if par else '',
                     'team_level': 'reserve_or_select' if par else 'first_team',
                     'country': COUNTRY.get(n, COUNTRY.get(lin, 'England')),
                     'country_status': 'observed' if (n in COUNTRY or lin in COUNTRY) else 'inferred',
                     'first_match_date': first[n], 'last_match_date': last[n], 'matches': count[n],
                     'lineage_note': LINEAGE_NOTE.get(n, f'Renamed; same club as {lin}' if lin != n else (f'Second XI of {par}' if par else ''))})
    write(os.path.join(pub, 'mufc_opponents.csv'), rows)
    return {r['opponent_name']: r['opponent_id'] for r in rows}

if __name__ == '__main__':
    main(*sys.argv[1:5])
