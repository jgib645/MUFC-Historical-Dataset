"""Append matches missing from the Part 7 match register (owner request 2026-12-05).

Existing rows M00001-M06063 are kept unchanged; new rows get ids from the next free number upward,
in date order. Two kinds of match are added:

1. Matches MUFCInfo has under a different date from the one its sitemap gave (4) or that the first crawl
   missed (3). These are parsed from MUFCInfo match pages (``parse_mufcinfo_match.py``) and turned into rows
   with the Part 7 builder's own ``build_matches`` so they match the existing rows exactly.
2. Matches MUFCInfo does not cover at all (20): the abandoned 1939-40 league season, two wartime Lancashire
   Cup matches, and the Watney Cup, Anglo-Italian Cup, Football League Super Cup and Football League
   Centenary Trophy. These come from mufc1878.com match pages (``parse_m1878.py``); round, attendance,
   home/away and extra time come from the Wikipedia season pages where those list the match.

Usage: python build_supplement.py MATCHES_CSV MUFCINFO_JSONL M1878_JSON WIKI_SEASON_DIR PART7_BUILD_PY OUT_DIR
Writes OUT_DIR/mufc_matches.csv (old + new rows), OUT_DIR/mufcinfo_matches_supplement.jsonl (line-ups of the
MUFCInfo matches, for the player build) and OUT_DIR/match_date_conflicts.csv (for review).
"""
import csv, datetime, html, importlib.util, json, os, re, sys

RETRIEVED = '2026-12-05'
M1878 = 'https://www.mufc1878.com'

# mufc1878 competition name -> (competition_code, counts_as_competitive, match_status, wikipedia section id)
COMP = {
    'League Division One': ('FIRST_DIV', 'true', 'expunged', 'First_Division'),   # only 1939-40 rows reach here
    'Lancashire Cup': ('LANCASHIRE_CUP', 'false', 'played', None),
    'Watney Cup': ('WATNEY_CUP', 'false', 'played', 'Watney_Cup'),   # pre-season: not an official match (owner 2026-12-05)
    'Anglo-Italian Cup': ('ANGLO_ITALIAN_CUP', 'true', 'played', 'Anglo-Italian_Cup'),
    'Screen Sports Super Cup': ('FOOTBALL_LEAGUE_SUPER_CUP', 'true', 'played', 'Football_League_Super_Cup'),
    'Football League Centenary Tournament': ('CENTENARY_TROPHY', 'true', 'played', 'Football_League_Centenary_Trophy'),
}
# mufc1878 manager name -> MUFCInfo manager slug used by the Part 7 staff builder
MANAGER = {'Walter Crickmer': 'walter-crickmer', 'Wilf McGuiness': 'wilf-mcguinness', "Frank O'Farell": 'frank-o-farrell',
           'Tommy Docherty': 'tommy-docherty', 'Ron Atkinson': 'ron-atkinson', 'Sir Alex Ferguson': 'alex-ferguson',
           'Sir Matt Busby': 'matt-busby', 'Alf Albut': 'alf-albut'}
MONTHS = {m: i for i, m in enumerate(['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August',
                                      'September', 'October', 'November', 'December'], 1)}


def season_of(d):
    y = int(d[:4]) if int(d[5:7]) >= 7 else int(d[:4]) - 1
    return f'{y}-{str(y + 1)[2:]}'


def wiki_rows(path, section):
    """Rows of the first match table under a Wikipedia section heading, as dicts keyed by header."""
    s = open(path, encoding='utf-8').read()
    m = re.search(r'<h[23][^>]*id="' + re.escape(section) + '"', s)
    if not m:
        return []
    seg = s[m.end():]
    nxt = re.search(r'<h[23]', seg)
    seg = seg[:nxt.start()] if nxt else seg
    out, head = [], None
    for tr in re.findall(r'<tr.*?</tr>', seg, re.S):
        cells = [re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', c))).strip()
                 for c in re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', tr, re.S)]
        if cells and cells[0] == 'Date':
            head = cells
            continue
        if head and len(cells) == len(head) and re.match(r'\d{1,2} \w+ \d{4}$', cells[0]):
            d, mo, y = cells[0].split()
            r = dict(zip(head, cells))
            r['iso'] = f'{y}-{MONTHS[mo]:02d}-{int(d):02d}'
            out.append(r)
        elif head and cells and not re.match(r'\d{1,2} \w+ \d{4}$', cells[0]):
            head = None if len(cells) != len(head or []) else head
    return out


def scorer_text(entries):
    """'Name 10', 56'' per scorer, in first-goal order; one entry per name as on MUFCInfo."""
    merged = {}
    for name, times in entries:
        if name == 'None recorded.':
            continue
        name = re.sub(r'\s+', ' ', name.replace('\xa0', ' ')).strip()
        merged.setdefault(name, []).extend(times)
    return ', '.join(f"{n} {', '.join(t)}".strip() for n, t in merged.items())


def m1878_row(r, wiki_dir):
    code, competitive, status, section = COMP[r['competition']]
    date = r['date']
    us_home = r['home'] == 'Man United'
    opp = r['away'] if us_home else r['home']
    hg, ag = [int(x) for x in re.findall(r'\d+', r['score'])]
    mg, og = (hg, ag) if us_home else (ag, hg)
    res = 'win' if mg > og else 'draw' if mg == og else 'loss'
    if res[0].upper() != r.get('result'):
        raise ValueError(f'{date}: result letter {r.get("result")} does not match score')
    wiki, wurl = None, None
    if section:
        y = int(season_of(date)[:4])
        path = os.path.join(wiki_dir, f'{y}.html')
        rows = wiki_rows(path, section) if os.path.exists(path) else []
        wurl = f'https://en.wikipedia.org/wiki/{y}%E2%80%93{str(y + 1)[2:]}_Manchester_United_F.C._season'
        same = [w for w in rows if w['Opponents'].split()[0] in opp or opp.split()[-1] in w['Opponents']]
        wiki = next((w for w in same if w['iso'] == date), None) or (same[0] if len(same) == 1 else None)
    review, notes, conflicts = [], [], []
    venue = 'home' if us_home else 'away'
    att, rnd, dec, so = '', '', '', None
    if wiki:
        wv = {'H': 'home', 'A': 'away', 'N': 'neutral'}.get(wiki.get('H / A'))
        if wv and wv != venue:
            if wv == 'neutral':
                venue = 'neutral'
            else:
                review.append(f'home/away differs (Wikipedia {wv})')
        att = re.sub(r'\D', '', wiki.get('Attendance', ''))
        rnd = wiki.get('Round', '') or ('Group stage' if code == 'ANGLO_ITALIAN_CUP' else '')
        wres = wiki.get('ResultF–A', '')
        ws = re.findall(r'\d+', wres.split('(')[0])
        if ws and [int(x) for x in ws[:2]] != [mg, og]:
            review.append(f'score differs (Wikipedia {wres})')
            conflicts.append(('score', f'{mg}-{og}', wres, wurl))
        pm = re.search(r'(\d+)–(\d+) p', wres)
        if pm:
            dec, so = 'penalty_shootout', (pm.group(1), pm.group(2))
        elif 'a.e.t' in wres:
            dec = 'extra_time'
        if wiki['iso'] != date:
            review.append(f'date differs (Wikipedia {wiki["iso"]})')
            conflicts.append(('match_date', date, wiki['iso'], wurl))
        notes.append('Round, attendance and extra-time details from the Wikipedia season page.')
    elif section:
        review.append('not found on the Wikipedia season page')
    if code == 'FIRST_DIV':
        notes.append('1939-40 Football League season abandoned after three matches when war broke out; results expunged.')
    if code == 'WATNEY_CUP':
        notes.append('Pre-season tournament; does not count toward official matches (owner ruling 2026-12-05).')
    if code == 'LANCASHIRE_CUP':
        notes.append('Wartime regional competition; wartime matches are outside the official first-team record.')
        review.append('wartime match from a single source; season set by date')
    league = code == 'FIRST_DIV'
    mgr = MANAGER.get(r.get('manager', ''))
    if not mgr:
        review.append(f'manager not mapped: {r.get("manager")}')
    notes.insert(0, f"Not in MUFCInfo's match archive; from mufc1878.com (manager given as {r.get('manager')}).")
    return dict(
        season_id=season_of(date), competition_code=code, raw_competition_name=r['competition'],
        match_date=date, match_date_status='disputed' if any(c[0] == 'match_date' for c in conflicts) else 'observed',
        match_date_granularity='day', match_status=status, counts_as_competitive=competitive,
        club_name_at_time='Manchester United', venue_type=venue, venue_type_status='observed', ground_name=r.get('stadium', ''),
        opponent_name=opp, raw_opponent_name=opp, raw_round_name=rnd,
        mufc_goals=mg, mufc_goals_status='zero' if mg == 0 else 'observed',
        opponent_goals=og, opponent_goals_status='zero' if og == 0 else 'observed',
        result=res, result_status='calculated',
        decided_by='not_applicable' if league else dec, decided_by_status='not_applicable' if league else ('observed' if dec else 'unknown'),
        shootout_mufc=so[0] if so else '', shootout_opponent=so[1] if so else '',
        attendance=att, attendance_status='observed' if att else 'unknown',
        mufc_scorers=scorer_text(r['scorers'].get('Man United', [])),
        opponent_scorers=scorer_text(next((v for k, v in r['scorers'].items() if k != 'Man United'), [])),
        match_note=' '.join(notes), mufcinfo_manager=mgr or '', opponent_manager='',
        needs_review='true' if review else 'false', review_reason='; '.join(review),
        source_url=M1878 + r['href'] if r.get('href') else M1878 + '/match_history',
        retrieved_at=RETRIEVED, data_origin='raw_observation',
        verification_status='corroborated' if wiki and not conflicts else 'single_source'), conflicts, wurl


def main(matches_csv, mi_jsonl, m1878_json, wiki_dir, part7_build, out):
    spec = importlib.util.spec_from_file_location('part7_build', part7_build)
    p7 = importlib.util.module_from_spec(spec)
    sys.path.insert(0, os.path.dirname(os.path.abspath(part7_build)))
    spec.loader.exec_module(p7)
    p7.RETRIEVED = RETRIEVED
    with open(matches_csv, encoding='utf-8') as f:
        rd = csv.DictReader(f)
        header, old = rd.fieldnames, list(rd)
    have = {r['match_date'] for r in old}
    new, conflicts = [], []
    mi_rows, _ = p7.build_matches(mi_jsonl)
    for r in mi_rows:
        if r['match_date'] in have:
            continue
        r['needs_review'] = 'true'
        reason = 'added 2026-12-05: missed by the first crawl of the MUFCInfo sitemap'
        r['review_reason'] = '; '.join(x for x in (r['review_reason'], reason) if x)
        new.append(r)
    lst = {x['date']: x for x in json.load(open(os.path.join(os.path.dirname(m1878_json), 'list.json')))} \
        if os.path.exists(os.path.join(os.path.dirname(m1878_json), 'list.json')) else {}
    for r in json.load(open(m1878_json, encoding='utf-8')):
        if r['competition'] not in COMP or (r['competition'] == 'League Division One' and not r['date'].startswith('1939')):
            continue   # matches MUFCInfo has under another date are added from MUFCInfo above
        if r['date'] in have:
            continue
        r['href'] = lst.get(r['date'], {}).get('href')
        row, cf, wurl = m1878_row(r, wiki_dir)
        new.append(row)
        for field, ours, theirs, url in cf:
            conflicts.append(dict(match_date=r['date'], opponent=row['opponent_name'], field=field, value_used=ours,
                                  value_used_source='mufc1878.com', other_value=theirs, other_source='Wikipedia', other_url=url,
                                  resolution='mufc1878.com kept (MUFCInfo has no page for this match); flagged disputed'))
    new.sort(key=lambda r: r['match_date'])
    nxt = max(int(r['match_id'][1:]) for r in old) + 1
    for i, r in enumerate(new):
        r['match_id'] = f'M{nxt + i:05d}'
    # date conflicts between the MUFCInfo register and mufc1878 (same opponent within a week)
    mi_dates = {r['match_date']: r for r in old + new if 'mufcinfo.com' in r['source_url']}
    for d, x in sorted(lst.items()):
        if d in mi_dates or d > max(mi_dates):
            continue
        opp = re.sub(r' (VS|v) .*', '', x['text'])
        dd = datetime.date.fromisoformat(d)
        for k in range(-7, 8):
            m = mi_dates.get((dd + datetime.timedelta(k)).isoformat())
            if m and (m['opponent_name'] in x['text']):
                conflicts.append(dict(match_date=m['match_date'], opponent=m['opponent_name'], field='match_date',
                                      value_used=m['match_date'], value_used_source='MUFCInfo', other_value=d,
                                      other_source='mufc1878.com', other_url=M1878 + x['href'],
                                      resolution='MUFCInfo kept (owner ruling: MUFCInfo is the authority)'))
                break
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, 'mufc_matches.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=header)
        w.writeheader()
        w.writerows(old + new)
    keep = {r['match_date'] for r in new}
    with open(os.path.join(out, 'mufcinfo_matches_supplement.jsonl'), 'w', encoding='utf-8') as f:
        for line in open(mi_jsonl, encoding='utf-8'):
            if json.loads(line)['source_match_date'] in keep:
                f.write(line)
    cols = ['match_date', 'opponent', 'field', 'value_used', 'value_used_source', 'other_value', 'other_source', 'other_url', 'resolution']
    with open(os.path.join(out, 'match_date_conflicts.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(sorted(conflicts, key=lambda c: c['match_date']))
    print(json.dumps({'old': len(old), 'new': len(new), 'first_new': new[0]['match_id'], 'last_new': new[-1]['match_id'],
                      'conflicts': len(conflicts)}, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:7])
