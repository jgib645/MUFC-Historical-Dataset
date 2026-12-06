"""Append early Newton Heath matches (1880 to 1902) to the match register.

Inputs: cached Wikipedia season pages and two competition articles (HTML), and the
existing data/published/mufc_matches.csv. Rows already in the register (same date and
the same competition family) are not added again: MUFCInfo stays the authority.
New rows get match_ids from the next free id; existing ids are never changed.

Usage: python tools/early_matches/build.py <wiki_html_dir> <data/published> [mufc_players.csv]
Outputs (in data/published): mufc_matches.csv (appended), early_matches_overlap.csv,
early_season_player_totals.csv; report on stdout.
"""
import csv, glob, json, os, re, sys, datetime
from urllib.parse import unquote
from bs4 import BeautifulSoup

RETRIEVED = '2026-12-05'
WIKI = 'https://en.wikipedia.org/wiki/'
MONTHS = {m: i for i, m in enumerate(['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August',
                                      'September', 'October', 'November', 'December'], 1)}

# Wikipedia section -> (competition_code, category, counts_as_competitive)
SECTIONS = {
    'Football Alliance': ('FOOTBALL_ALLIANCE', 'league', True),
    'The Combination': ('THE_COMBINATION', 'league', True),
    'Lancashire Cup': ('LANCASHIRE_CUP', 'cup', True),
    'Lancashire Senior Cup': ('LANCASHIRE_CUP', 'cup', True),
    'Manchester and District Senior Cup': ('MANCHESTER_SENIOR_CUP', 'cup', True),
    'Manchester and District Challenge Cup': ('MANCHESTER_SENIOR_CUP', 'cup', True),
    'Manchester Senior Cup': ('MANCHESTER_SENIOR_CUP', 'cup', True),
    'Friendlies': ('FRIENDLY', 'friendly', False),
    'FA Cup': ('FA_CUP', 'cup', True),
}
SKIP_SECTIONS = {'Lancashire Junior Cup'}  # a bye and a match played by the reserve side (Newton Heath Swifts)
LEAGUE_CODES = {'FOOTBALL_ALLIANCE', 'THE_COMBINATION', 'FIRST_DIV', 'SECOND_DIV'}

def season_id(s):
    a, b = re.split('[–-]', s)
    return f'{a}-{b[-2:]}'

def parse_date(t):
    m = re.match(r'(\d{1,2}) (\w+) (\d{4})', t)
    return f'{int(m.group(3)):04d}-{MONTHS[m.group(2)]:02d}-{int(m.group(1)):02d}' if m else ''

def clean(t):
    return re.sub(r'\s*\[ ?[^\]]*\]', '', t).replace(' ,', ',').replace('( ', '(').replace(' )', ')').strip()

def name_map(cell):
    """Surname/initial text -> full name from the Wikipedia link target."""
    out = {}
    for a in cell.find_all('a'):
        h = a.get('href', '')
        if '/wiki/' in h or h.startswith('./'):
            full = re.sub(r'\s*\(.*\)$', '', unquote(h.split('/')[-1]).replace('_', ' '))
            out[a.get_text(' ', strip=True)] = full
    return out

def scorers(cell, season_names):
    raw = clean(cell.get_text(' ', strip=True))
    if not raw or raw.lower() == 'unknown':
        return '', raw
    names = dict(season_names); names.update(name_map(cell))
    parts = []
    for p in re.split(r',\s*(?![^()]*\))', raw):
        p = p.strip()
        if not p: continue
        og = re.match(r'(.+?)\s*\(o\.g\.\)', p)
        if og:
            parts.append(f'own goal ({og.group(1).strip()})'); continue
        if p.lower() == 'own goal':
            parts.append('own goal'); continue
        m = re.match(r'(.+?)\s*(\(.*\))?$', p)
        who, n = m.group(1).strip(), (m.group(2) or '')
        if re.fullmatch(r'(\d+ )?unknown', who, re.I):
            parts.append(f'unknown scorer {n}'.strip() if not who[0].isdigit() else f'unknown scorer ({who.split()[0]})'); continue
        parts.append(f'{names.get(who, who)} {n}'.strip())
    return ', '.join(parts), raw

def footnotes(soup, tr):
    notes = []
    for a in tr.select('sup a[href*="#"]'):
        li = soup.find(id=a['href'].split('#')[-1])
        if li:
            t = re.sub(r'^[↑\d\s]+', '', li.get_text(' ', strip=True))
            if 'Retrieved' in t or 'via British Newspaper' in t: continue
            notes.append(t)
    return notes

def home_ground(d):
    return 'North Road' if d < '1893-09-01' else 'Bank Street'

def parse_season(path, soup):
    season = os.path.basename(path)[:-5]
    url = WIKI + unquote(soup.find('link', rel='canonical')['href'].split('/wiki/')[-1]) if soup.find('link', rel='canonical') else ''
    body = soup.select_one('.mw-parser-output')
    sec = sub = None; rows = []
    for el in body.find_all(['h2', 'h3', 'table']):
        if el.name == 'h2': sec, sub = el.get_text(' ', strip=True).replace('[ edit ]', '').strip(), None; continue
        if el.name == 'h3': sub = el.get_text(' ', strip=True).replace('[ edit ]', '').strip(); continue
        if 'wikitable' not in (el.get('class') or []): continue
        trs = el.find_all('tr'); hdr = [c.get_text(' ', strip=True) for c in trs[0].find_all(['th', 'td'])]
        if not hdr or not hdr[0].startswith('Date'): continue
        for tr in trs[1:]:
            cells = tr.find_all(['td', 'th'])
            if len(cells) < len(hdr): continue
            rec = dict(zip(hdr, cells))
            rows.append(dict(season=season, section=sec, sub=sub, rec=rec, tr=tr, url=url))
    return rows

def main(wiki_dir, out):
    reg_path = f'{out}/mufc_matches.csv'
    with open(reg_path, encoding='utf-8') as f:
        reg = list(csv.DictReader(f))
    H = list(reg[0].keys())
    by_date = {}
    for m in reg: by_date.setdefault(m['match_date'], []).append(m)
    next_id = max(int(m['match_id'][1:]) for m in reg) + 1
    new, overlap, skipped = [], [], []

    for path in sorted(glob.glob(f'{wiki_dir}/1*.html')):
        soup = BeautifulSoup(open(path, encoding='utf-8'), 'lxml')
        rows_s = parse_season(path, soup)
        cand = {}
        for r in rows_s:
            if 'Scorers' in r['rec']:
                for k, v in name_map(r['rec']['Scorers']).items(): cand.setdefault(k, set()).add(v)
        season_names = {k: next(iter(v)) for k, v in cand.items() if len(v) == 1}
        for r in rows_s:
            rec = r['rec']; d = parse_date(rec['Date'].get_text(' ', strip=True))
            sec = r['section']; sub = r['sub'] or ''
            if sec in SKIP_SECTIONS:
                skipped.append((d, sec, clean(rec.get('Opponents').get_text(' ', strip=True)), 'reserve side / bye')); continue
            if sub.lower().startswith('test match') or sec.startswith('Football League') or sec == 'Second Division':
                code = 'TEST_MATCH' if sub.lower().startswith('test') else ('FIRST_DIV' if 'First' in sec else 'SECOND_DIV')
                cat, comp = ('cup', True)
            elif sec in SECTIONS:
                code, cat, comp = SECTIONS[sec]
            else:
                skipped.append((d, sec, '', 'unmapped section')); continue
            opp_cell = rec.get('Opponents') or rec.get('Opponent')
            opp = clean(opp_cell.get_text(' ', strip=True))
            res_raw = rec['Result F–A'].get_text(' ', strip=True)
            notes = footnotes(soup, r['tr'])
            sc = re.search(r'(\d+)\s*[–-]\s*(\d+)', res_raw)
            mg, og = (int(sc.group(1)), int(sc.group(2))) if sc else (None, None)
            same_day = [m for m in by_date.get(d, [])]
            existing = [m for m in same_day if m['competition_code'] == code
                        or (code == 'FA_CUP' and m['competition_code'] == 'FRIENDLY')]
            if existing:
                m = existing[0]
                overlap.append(dict(match_id=m['match_id'], match_date=d, register_competition=m['competition_code'],
                    wikipedia_competition=code, register_opponent=m['opponent_name'], wikipedia_opponent=opp,
                    register_score=f"{m['mufc_goals']}-{m['opponent_goals']}", wikipedia_score=f'{mg}-{og}',
                    score_agrees=str(f"{m['mufc_goals']}-{m['opponent_goals']}" == f'{mg}-{og}').lower(),
                    wikipedia_scorers=clean(rec['Scorers'].get_text(' ', strip=True)) if 'Scorers' in rec else '',
                    action='kept register row (MUFCInfo is the authority)', wikipedia_url=r['url']))
                continue
            note_txt = ' '.join(notes)
            status = 'played'
            if re.search(r'annulled', note_txt, re.I): status = 'void'
            elif re.search(r'abandoned', note_txt, re.I): status = 'abandoned'
            if re.search(r'played as (a )?friendly', note_txt, re.I):
                code, cat, comp = 'FRIENDLY', 'friendly', False
            rnd = clean(rec['Round'].get_text(' ', strip=True)) if 'Round' in rec else ''
            ha_cell = rec.get('H / A') or rec.get('Venue')
            ha = clean(ha_cell.get_text(' ', strip=True)) if ha_cell else ''
            if ha == 'H': vt, ground = 'home', home_ground(d)
            elif ha == 'A': vt, ground = 'away', ''
            elif ha == 'N': vt, ground = 'neutral', ''
            elif ha: vt, ground = 'neutral', ha
            else: vt, ground = '', ''
            att = clean(rec['Attendance'].get_text(' ', strip=True)) if 'Attendance' in rec else ''
            att_n = re.sub(r'\D', '', att) if re.fullmatch(r'[\d,]+', att or '') else ''
            mufc_sc, sc_raw = scorers(rec['Scorers'], season_names) if 'Scorers' in rec else ('', '')
            aet = bool(re.search(r'a\.e\.t', res_raw))
            res = '' if mg is None else ('win' if mg > og else 'draw' if mg == og else 'loss')
            if status in ('void', 'abandoned'): result_status = 'calculated'
            dec = 'not_applicable' if code in LEAGUE_CODES or code == 'FRIENDLY' else ('extra_time' if aet else '')
            needs = []
            extra = []
            if same_day:
                needs.append('same day as ' + ', '.join(f"{m['match_id']} ({m['competition_code']} v {m['opponent_name']})" for m in same_day)
                             + '; the club may have fielded a second XI in one of them')
            if code == 'FRIENDLY': extra.append('Friendly; not an official match.')
            if code == 'THE_COMBINATION': extra.append('The Combination 1888-89 was never completed; the league folded in April 1889.')
            if status == 'void': extra.append('Match annulled; it does not count toward results.')
            if status == 'abandoned': extra.append('Match abandoned; it does not count toward results.')
            if att and not att_n: extra.append(f'Attendance given as {att}.'); needs.append('attendance not numeric')
            if sc_raw.lower() == 'unknown': extra.append('Scorers not recorded.')
            if vt == 'home': extra.append(f'Ground inferred from the club\'s home ground at the time ({ground}).')
            if 'unknown' in mufc_sc: needs.append('some scorers unknown')
            mgr = 'alf-albut' if d >= '1889-09-01' else ''
            if mgr: extra.append('Manager per the Wikipedia season infobox (A. H. Albut).')
            row = {k: '' for k in H}
            row.update(match_id=f'M{next_id:05d}', season_id=season_id(r['season']), competition_code=code,
                raw_competition_name=sec if not sub else f'{sec} / {sub}', match_date=d, match_date_status='observed',
                match_date_granularity='day', match_status=status, counts_as_competitive=str(comp).lower(),
                club_name_at_time='Newton Heath LYR' if d < '1892-06-01' else 'Newton Heath',
                venue_type=vt, venue_type_status='observed' if ha in ('H', 'A', 'N') else ('calculated' if vt else 'unknown'),
                ground_name=ground, opponent_name=opp, raw_opponent_name=opp, raw_round_name=rnd,
                mufc_goals='' if mg is None else mg, mufc_goals_status='unknown' if mg is None else ('zero' if mg == 0 else 'observed'),
                opponent_goals='' if og is None else og, opponent_goals_status='unknown' if og is None else ('zero' if og == 0 else 'observed'),
                result=res, result_status='calculated' if res else 'unknown', decided_by=dec,
                decided_by_status='not_applicable' if dec == 'not_applicable' else ('observed' if dec else 'unknown'),
                attendance=att_n, attendance_status='observed' if att_n else 'unknown', mufc_scorers=mufc_sc,
                opponent_scorers='', match_note=' '.join(extra + notes).strip(), mufcinfo_manager=mgr, opponent_manager='',
                needs_review='true' if needs else 'false', review_reason='; '.join(needs), source_url=r['url'],
                retrieved_at=RETRIEVED, data_origin='raw_observation', verification_status='single_source')
            new.append(row); next_id += 1
            by_date.setdefault(d, []).append(row)

    # Finals listed only in the competition articles (seasons whose Wikipedia page has no cup table).
    for (d, gran, code, sec, rnd, opp, mg, og, ground, att, note, url) in [
        ('1898', 'year', 'LANCASHIRE_CUP', 'Lancashire Senior Cup', 'Final', 'Blackburn Rovers', 2, 1, 'Goodison Park', '5000',
         'Played at Goodison Park, Liverpool. Day not given by the source.', WIKI + 'Lancashire_Senior_Cup'),
        ('1901-04-29', 'day', 'MANCHESTER_SENIOR_CUP', 'Manchester Senior Cup', 'Final', 'Manchester City', 0, 4, 'Hyde Road', '5000',
         "Played at Hyde Road, Manchester City's ground; attendance given as around 5,000.", WIKI + 'Manchester_Senior_Cup'),
        ('1902-04-26', 'day', 'MANCHESTER_SENIOR_CUP', 'Manchester Senior Cup', 'Final', 'Manchester City', 2, 1, 'Hyde Road', '',
         "Played at Hyde Road, Manchester City's ground; attendance given as between 10,000 and 15,000. The source calls it Newton Heath's last match before the club became Manchester United.",
         WIKI + 'Manchester_Senior_Cup')]:
        if any(m['competition_code'] == code and m['match_date'][:4] == d[:4] for m in by_date.get(d, [])): continue
        res = 'win' if mg > og else 'draw' if mg == og else 'loss'
        y = int(d[:4]); sid = f'{y-1}-{str(y)[-2:]}'
        row = {k: '' for k in H}
        row.update(match_id=f'M{next_id:05d}', season_id=sid, competition_code=code, raw_competition_name=sec, match_date=d,
            match_date_status='observed', match_date_granularity=gran, match_status='played', counts_as_competitive='true',
            club_name_at_time='Newton Heath', venue_type='neutral', venue_type_status='calculated', ground_name=ground,
            opponent_name=opp, raw_opponent_name=opp, raw_round_name=rnd, mufc_goals=mg, mufc_goals_status='zero' if mg == 0 else 'observed',
            opponent_goals=og, opponent_goals_status='zero' if og == 0 else 'observed', result=res, result_status='calculated',
            decided_by='', decided_by_status='unknown', attendance=att, attendance_status='observed' if att else 'unknown',
            match_note=note + ' Scorers not given by the source.', mufcinfo_manager='alf-albut' if y <= 1900 else 'james-west',
            needs_review='true' if gran != 'day' else 'false', review_reason='match day unknown' if gran != 'day' else '',
            source_url=url, retrieved_at=RETRIEVED, data_origin='raw_observation', verification_status='single_source')
        new.append(row); next_id += 1

    # 20 November 1880: first recorded match (Manchester United F.C. article).
    row = {k: '' for k in H}
    row.update(match_id=f'M{next_id:05d}', season_id='1880-81', competition_code='FRIENDLY', raw_competition_name='Friendly',
        match_date='1880-11-20', match_date_status='observed', match_date_granularity='day', match_status='played',
        counts_as_competitive='false', club_name_at_time='Newton Heath LYR', venue_type='', venue_type_status='unknown',
        opponent_name='Bolton Wanderers reserves', raw_opponent_name="Bolton Wanderers' reserve team", mufc_goals=0,
        mufc_goals_status='zero', opponent_goals=6, opponent_goals_status='observed', result='loss', result_status='calculated',
        decided_by='not_applicable', decided_by_status='not_applicable', attendance_status='unknown',
        match_note="Friendly; not an official match. The club's first recorded match, played in the railway company's green and gold.",
        needs_review='false', source_url=WIKI + 'Manchester_United_F.C.', retrieved_at=RETRIEVED, data_origin='raw_observation',
        verification_status='single_source')
    new.append(row); next_id += 1

    first = max(int(m['match_id'][1:]) for m in reg) + 1
    new.sort(key=lambda r: (r['match_date'], r['competition_code']))
    old2new = {}
    for i, r in enumerate(new):
        old2new[r['match_id']] = f'M{first + i:05d}'
    for r in new:
        r['match_id'] = old2new[r['match_id']]
        r['review_reason'] = re.sub(r'M\d{5}', lambda x: old2new.get(x.group(0), x.group(0)), r['review_reason'])
    allrows = reg + new
    with open(reg_path, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, H); w.writeheader(); w.writerows(allrows)
    if overlap:
        with open(f'{out}/early_matches_overlap.csv', 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, list(overlap[0].keys())); w.writeheader(); w.writerows(overlap)
    import collections
    print(json.dumps(dict(added=len(new), first_new=new[0]['match_id'], last_new=new[-1]['match_id'],
        by_competition=collections.Counter(r['competition_code'] for r in new),
        by_status=collections.Counter(r['match_status'] for r in new),
        overlap_rows=len(overlap), overlap_score_disagree=sum(o['score_agrees'] == 'false' for o in overlap),
        skipped=skipped), indent=1, default=str))



def season_player_totals(wiki_dir, out, players_csv):
    """1889-90 squad statistics table (the only early season page that has one)."""
    import csv as _csv
    names = {}
    if players_csv and os.path.exists(players_csv):
        for p in _csv.DictReader(open(players_csv, encoding='utf-8')):
            for n in {p['display_name'], re.sub(r'^Alfred', 'Alf', p['display_name'])} | set(filter(None, p.get('aliases', '').split('|'))):
                names.setdefault(n.strip(), set()).add(p['canonical_player_id'])
    rows = []
    for path in sorted(glob.glob(f'{wiki_dir}/1*.html')):
        soup = BeautifulSoup(open(path, encoding='utf-8'), 'lxml')
        url = WIKI + unquote(soup.find('link', rel='canonical')['href'].split('/wiki/')[-1])
        for t in soup.select('table.wikitable'):
            trs = t.find_all('tr')
            if not trs[0].get_text(' ', strip=True).startswith('Pos.'): continue
            comps = [c.get_text(' ', strip=True) for c in trs[0].find_all(['th', 'td'])][2:]
            for tr in trs[2:]:
                c = [x.get_text(' ', strip=True) for x in tr.find_all(['td', 'th'])]
                if len(c) < 2 + 2 * len(comps): continue
                a = next((x for x in tr.find_all(['td', 'th'])[1].find_all('a') if x.get_text(strip=True) == c[1]), None)
                full = re.sub(r'\s*\(.*\)$', '', unquote(a['href'].split('/')[-1]).replace('_', ' ')) if a else c[1]
                ids = names.get(c[1], set()) | names.get(full, set())
                for i, comp in enumerate(comps):
                    if comp == 'Total': continue
                    code = {'Alliance': 'FOOTBALL_ALLIANCE', 'FA Cup': 'FA_CUP'}.get(comp, comp)
                    rows.append(dict(season_id=season_id(os.path.basename(path)[:-5]), competition_code=code, player_name=c[1],
                        player_name_linked=full, canonical_player_id=next(iter(ids)) if len(ids) == 1 else '',
                        canonical_player_id_status='observed' if len(ids) == 1 else ('disputed' if ids else 'unknown'),
                        position=c[0], appearances=c[2 + 2 * i], goals=c[3 + 2 * i], source_url=url, retrieved_at=RETRIEVED,
                        note='Season totals from the Wikipedia squad statistics table; match-by-match line-ups are not recorded in the source.'))
    with open(f'{out}/early_season_player_totals.csv', 'w', newline='', encoding='utf-8') as f:
        w = _csv.DictWriter(f, list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    print('season player totals:', len(rows), 'rows;', sum(1 for r in rows if r['canonical_player_id']), 'linked to a player id')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
    season_player_totals(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else '')
