"""Build the Part 7 tables (DATA_DICTIONARY proposal Part 7) as CSVs.
Inputs: parsed MUFCInfo match records (JSONL) and tools/part7/curated.py.
Usage: python tools/part7/build.py <mufcinfo_matches.jsonl | mufc_matches.csv> <out_dir>
(A .csv input keeps existing match_ids, so appended rows keep their IDs.)
"""
import csv, json, re, sys, os, datetime, collections
sys.path.insert(0, os.path.dirname(__file__))
import curated as C

RETRIEVED = '2026-12-04'
MI = 'https://www.mufcinfo.com'

def rows(block, n):
    out = []
    for line in block.strip().splitlines():
        p = line.split('|'); p += [''] * (n - len(p)); out.append([x.strip() for x in p[:n]])
    return out

def srcs(keys):
    return ' ; '.join(C.SRC[k] for k in keys.split(';') if k)

def write(path, header, data):
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f); w.writerow(header); w.writerows(data)

def season_id(s):
    m = re.match(r'(\d{4})-(\d{4})', s or '')
    return f'{m.group(1)}-{m.group(2)[2:]}' if m else ''

COMP = {  # MUFCInfo competition name -> provisional competition_code
    'League Division One': 'FIRST_DIV', 'League Division Two': 'SECOND_DIV', 'Premier League': 'PREMIER_LEAGUE',
    'Premiership': 'PREMIER_LEAGUE', 'FA Cup': 'FA_CUP', 'Test Match': 'TEST_MATCH', 'Charity Shield': 'CHARITY_SHIELD',
    'Community Shield': 'COMMUNITY_SHIELD', 'League Cup': 'LEAGUE_CUP', 'European Cup': 'EUROPEAN_CUP',
    'Champions League': 'EUROPEAN_CUP', 'UEFA Cup': 'UEFA_CUP', 'Europa League': 'UEFA_CUP', 'Cup Winners Cup': 'CUP_WINNERS_CUP',
    'European Cup Winners Cup': 'CUP_WINNERS_CUP', 'Super Cup': 'UEFA_SUPER_CUP', 'UEFA Super Cup': 'UEFA_SUPER_CUP',
    'Inter-Cities Fairs Cup': 'FAIRS_CUP', 'Fairs Cup': 'FAIRS_CUP', 'Intercontinental Cup': 'INTERCONTINENTAL_CUP',
    'Club World Cup': 'CLUB_WORLD_CUP', 'FIFA Club World Cup': 'CLUB_WORLD_CUP', 'Football Alliance': 'FOOTBALL_ALLIANCE',
}
def comp_code(name):
    return COMP.get(name) or re.sub(r'[^A-Z0-9]+', '_', name.upper()).strip('_')

LEAGUES = {'FIRST_DIV', 'SECOND_DIV', 'PREMIER_LEAGUE', 'FOOTBALL_ALLIANCE'}
# Owner ruling 2026-12-04: MUFCInfo trophy room is the authority for title seasons.
SEASON_OVERRIDE = {'1908-04-27': '1908-09', '1908-08-29': '1908-09'}  # 1908 Charity Shield (trophy room: 1908/09)

DATE_RX = re.compile(r'(\d{1,2})(?:st|nd|rd|th)? (\w+) (\d{4})')

def build_matches(jsonl):
    recs = [json.loads(l) for l in open(jsonl, encoding='utf-8')]
    recs.sort(key=lambda r: r['source_match_date'])
    out = []; unknown_comp = collections.Counter()
    for i, r in enumerate(recs, 1):
        d = r.get('details', [])
        comp = d[1] if len(d) > 1 else ''
        season = next((x for x in d if re.fullmatch(r'\d{4}-\d{4}', x)), '')
        venue = next((x for x in d if x.startswith('Venue:')), '')
        att = next((x for x in d if x.startswith('Attendance:')), '')
        si = d.index(season) if season in d else 2
        vi = d.index(venue) if venue in d else len(d)
        rnd = ' / '.join(d[si + 1:vi])
        vm = re.match(r'Venue:\s*(.*?)\s*\(([HAN])\)', venue)
        ground, han = (vm.group(1), vm.group(2)) if vm else ('', '')
        t1 = r.get('team1', ''); mufc_first = t1 in ('Manchester United', 'Newton Heath', 'Newton Heath LYR')
        mg, og = (r.get('team1_goals'), r.get('team2_goals')) if mufc_first else (r.get('team2_goals'), r.get('team1_goals'))
        opp = r.get('team2') if mufc_first else t1
        mufc_name = t1 if mufc_first else r.get('team2', '')
        def num(x):
            return int(x) if x and re.fullmatch(r'\d+', str(x)) else None
        mgi, ogi = num(mg), num(og)
        res = '' if mgi is None or ogi is None else ('win' if mgi > ogi else 'draw' if mgi == ogi else 'loss')
        a = re.sub(r'\D', '', att.split(':', 1)[1]) if ':' in att else ''
        misc = r.get('misc_info', '')
        so = re.search(r'([A-Za-z .\'&-]+?) win (\d+)\s*-\s*(\d+) (?:in|on) penalt', misc)
        pens = None
        if so:
            w = so.group(1).strip().split('.')[-1].strip()
            us = w.upper().startswith(('MUFC', 'UNITED', 'MANCHESTER UNITED', 'NEWTON HEATH', 'REDS'))
            pens = (so.group(2), so.group(3)) if us else (so.group(3), so.group(2))
        dec = 'not_applicable' if comp_code(comp) in LEAGUES else ''
        if so or re.search(r'penalty shoot', misc, re.I): dec = 'penalty_shootout'
        elif re.search(r'after extra.time|a\.e\.t|\baet\b', misc, re.I) and dec != 'not_applicable': dec = 'extra_time'
        needs = []
        if r['source_match_date'] in SEASON_OVERRIDE: needs.append('season set by owner ruling (trophy room); MUFCInfo match page gives ' + season_id(season))
        if res == '': needs.append('score not parsed')
        if not season: needs.append('season missing')
        if comp not in COMP: unknown_comp[comp] += 1
        if re.search(r'abandon', misc, re.I): needs.append('abandonment mentioned in notes')
        if re.search(r'awarded', misc, re.I): needs.append('awarded result mentioned in notes')
        out.append(dict(
            match_id=f'M{i:05d}', season_id=SEASON_OVERRIDE.get(r['source_match_date'], season_id(season)), competition_code=comp_code(comp), raw_competition_name=comp,
            match_date=r['source_match_date'], match_date_status='observed', match_date_granularity='day',
            match_status='played', counts_as_competitive='true', club_name_at_time=mufc_name,
            venue_type={'H': 'home', 'A': 'away', 'N': 'neutral'}.get(han, ''), venue_type_status='observed' if han else 'unknown',
            ground_name=ground, opponent_name=opp or '', raw_opponent_name=opp or '', raw_round_name=rnd,
            mufc_goals='' if mgi is None else mgi, mufc_goals_status='unknown' if mgi is None else ('zero' if mgi == 0 else 'observed'),
            opponent_goals='' if ogi is None else ogi, opponent_goals_status='unknown' if ogi is None else ('zero' if ogi == 0 else 'observed'),
            result=res, result_status='calculated' if res else 'unknown', decided_by=dec, decided_by_status=('not_applicable' if dec == 'not_applicable' else 'observed' if dec else 'unknown'),
            shootout_mufc=pens[0] if pens else '', shootout_opponent=pens[1] if pens else '',
            attendance=a, attendance_status='observed' if a else 'unknown',
            mufc_scorers=r.get('team1_scorers' if mufc_first else 'team2_scorers', ''),
            opponent_scorers=r.get('team2_scorers' if mufc_first else 'team1_scorers', ''),
            match_note=misc, mufcinfo_manager=';'.join(x[1] for x in r.get('mufc_managers', [])),
            opponent_manager=';'.join(x[0] for x in r.get('opponent_managers', [])),
            needs_review='true' if needs else 'false', review_reason='; '.join(needs),
            source_url=r['source_url'], retrieved_at=RETRIEVED, data_origin='raw_observation', verification_status='single_source'))
    return out, unknown_comp

# MUFCInfo manager slug -> staff name used in curated tenures
SLUG = {'alf-albut': 'Alf Albut', 'albut': 'Alf Albut', 'james-west': 'James West', 'ernest-mangnall': 'Ernest Mangnall',
        'mangnall-ernest': 'Ernest Mangnall', 'tj-wallworth': 'T. J. Wallworth', 'john-bentley': 'John Bentley',
        'john-robson': 'John Robson', 'john-chapman': 'John Chapman', 'clarence-hilditch': 'Clarence Hilditch',
        'herbert-bamlett': 'Herbert Bamlett', 'walter-crickmer': 'Walter Crickmer', 'scott-duncan': 'Scott Duncan',
        'matt-busby': 'Matt Busby', 'jimmy-murphy': 'Jimmy Murphy', 'wilf-mcguinness': 'Wilf McGuinness',
        'frank-o-farrell': "Frank O'Farrell", 'tommy-docherty': 'Tommy Docherty', 'dave-sexton': 'Dave Sexton',
        'ron-atkinson': 'Ron Atkinson', 'alex-ferguson': 'Alex Ferguson', 'david-moyes': 'David Moyes', 'ryan-giggs': 'Ryan Giggs',
        'louis-van-gaal': 'Louis van Gaal', 'jose-mourinho': 'José Mourinho', 'mourinho-jose': 'José Mourinho',
        'ole-gunnar-solskjaer': 'Ole Gunnar Solskjær', 'michael-carrick': 'Michael Carrick', 'ralf-rangnick': 'Ralf Rangnick',
        'rangnick-2c-ralf': 'Ralf Rangnick', 'erik-ten-hag': 'Erik ten Hag', 'ruud-van-nistelrooy': 'Ruud van Nistelrooy',
        'ruben-amorim': 'Ruben Amorim', 'darren-fletcher': 'Darren Fletcher', 'mauricio-pochettino': 'Mauricio Pochettino'}

def bounds(start, sg, end, eg, reason):
    """Return (lo, hi) dates such that any match lo <= d < hi is certainly inside the tenure; None if unusable."""
    def lo(s):
        if not s: return None
        if len(s) == 4: return datetime.date(int(s) + 1, 1, 1)
        if len(s) == 7: y, m = map(int, s.split('-')); return datetime.date(y + (m == 12), m % 12 + 1, 1)
        return datetime.date.fromisoformat(s)
    def hi(e):
        if not e: return datetime.date(9999, 1, 1) if reason == 'current' else None
        if len(e) == 4: return datetime.date(int(e), 1, 1)
        if len(e) == 7: y, m = map(int, e.split('-')); return datetime.date(y, m, 1)
        return datetime.date.fromisoformat(e)
    a, b = lo(start), hi(end)
    return (a, b) if a and b and a < b else None

def gran(d, g):
    return g or ('day' if len(d) == 10 else 'month' if len(d) == 7 else 'year' if len(d) == 4 else '')

def main(jsonl, out):
    os.makedirs(out, exist_ok=True)
    if jsonl.endswith('.csv'):
        # Use an existing match register (e.g. with appended supplementary rows) and keep its match_ids.
        with open(jsonl, encoding='utf-8') as f:
            matches = list(csv.DictReader(f))
        unk = {}
        if os.path.abspath(jsonl) != os.path.abspath(f'{out}/mufc_matches.csv'):
            H = list(matches[0].keys())
            write(f'{out}/mufc_matches.csv', H, [[m[k] for k in H] for m in matches])
    else:
        matches, unk = build_matches(jsonl)
        H = list(matches[0].keys())
        write(f'{out}/mufc_matches.csv', H, [[m[k] for k in H] for m in matches])

    write(f'{out}/teams.csv', ['team_code', 'team_name', 'team_type', 'age_level', 'valid_from', 'valid_to'], rows('\n'.join(C.TEAMS), 6))
    write(f'{out}/staff_roles.csv', ['role_code', 'role_name', 'role_group', 'description'], rows('\n'.join(C.ROLES), 4))
    group = {r[0]: r[2] for r in rows('\n'.join(C.ROLES), 4)}

    ten = rows(C.TENURES, 12)
    owners = rows(C.OWNERS, 6)
    staff = {}
    for t in ten:
        staff.setdefault(t[0], f'S{len(staff) + 1:05d}')
    for name in SLUG.values():
        staff.setdefault(name, f'S{len(staff) + 1:05d}')
    owner_names = {o[0] for o in owners}
    write(f'{out}/mufc_staff.csv', ['staff_id', 'full_name', 'known_as', 'date_of_birth', 'date_of_birth_status', 'canonical_player_id',
          'canonical_player_id_status', 'owner_id', 'needs_review'],
          [[sid, n, '', '', 'unknown', '', 'unknown', '', 'false'] for n, sid in staff.items()])
    trows = []; tid = {}
    for i, t in enumerate(ten, 1):
        (name, role, team, title, appt, s, sg, e, eg, reason, src, note) = t
        k = f'T{i:05d}'
        tid[k] = (staff[name], role, team, bounds(s, sg, e, eg, reason))
        nr = 'true' if (not s or 'review' in note or 'conflict' in note.lower() or 'only' in note) else 'false'
        trows.append([k, staff[name], name, role, team, title, appt, s, 'observed' if s else 'unknown', gran(s, sg),
                      e, ('observed' if e else ('not_applicable' if reason == 'current' else 'unknown')), gran(e, eg),
                      reason, note, nr, srcs(src), RETRIEVED, 'raw_observation',
                      'corroborated' if ';' in src or note.startswith('Wikipedia') else 'single_source'])
    write(f'{out}/mufc_staff_tenures.csv', ['tenure_id', 'staff_id', 'staff_name', 'role_code', 'team_code', 'title_as_used',
          'appointment_type', 'start_date', 'start_date_status', 'start_date_granularity', 'end_date', 'end_date_status',
          'end_date_granularity', 'end_reason', 'tenure_note', 'needs_review', 'source_url', 'retrieved_at', 'data_origin',
          'verification_status'], trows)

    # Bridge: documented manager per match from MUFCInfo, plus coaching staff derived from tenure dates.
    brows = []; mismatch = 0; nomgr = 0
    mgr_tenures = [(k, v) for k, v in tid.items() if v[2] == 'first_team' and group[v[1]] == 'head_of_team' and v[3]]
    for m in matches:
        md = m['match_date']  # year- or month-only dates use the first day of that period for tenure checks
        d = datetime.date.fromisoformat(md + {4: '-01-01', 7: '-01'}.get(len(md), ''))
        slugs = [s for s in m['mufcinfo_manager'].split(';') if s]
        if not slugs: nomgr += 1
        in_force = [k for k, v in mgr_tenures if v[3][0] <= d <= v[3][1]]  # end day counted: sources give the last day in charge
        for s in slugs:
            name = SLUG.get(s, s); sid = staff.setdefault(name, f'S{len(staff) + 1:05d}')
            match_t = [k for k in in_force if tid[k][0] == sid]
            role = tid[match_t[0]][1] if match_t else 'manager'
            if not match_t: mismatch += 1
            brows.append([m['match_id'], sid, name, role, match_t[0] if match_t else '', 'documented', 'true', 'observed', '',
                          '' if match_t else 'MUFCInfo names this manager but no tenure in force on this date',
                          'false' if (match_t and len(md) == 10) else 'true', m['source_url']])
        for k, (sid, role, team, b) in tid.items():
            if team != 'first_team' or group[role] != 'coaching_staff' or not b: continue
            if b[0] <= d < b[1]:
                name = next(n for n, x in staff.items() if x == sid)
                brows.append([m['match_id'], sid, name, role, k, 'derived_from_tenure', 'false', 'observed', '', '', 'false',
                              trows[int(k[1:]) - 1][16]])
    write(f'{out}/mufc_match_staff.csv', ['match_id', 'staff_id', 'staff_name', 'role_code', 'tenure_id', 'link_basis',
          'in_charge_of_team', 'in_charge_of_team_status', 'absence_note', 'link_note', 'needs_review', 'source_url'], brows)
    # rewrite staff (bridge may have added names)
    write(f'{out}/mufc_staff.csv', ['staff_id', 'full_name', 'known_as', 'date_of_birth', 'date_of_birth_status', 'canonical_player_id',
          'canonical_player_id_status', 'owner_id', 'needs_review'],
          [[sid, n, '', '', 'unknown', '', 'unknown', '', 'false'] for n, sid in staff.items()])

    oid = {o[0]: f'OW{i:05d}' for i, o in enumerate(owners, 1)}
    write(f'{out}/mufc_owners.csv', ['owner_id', 'owner_name', 'owner_type', 'controlled_by_owner_id', 'staff_id', 'owner_note',
          'needs_review', 'source_url'],
          [[oid[o[0]], o[0], o[1], oid.get(o[2], ''), staff.get(o[0], ''), o[5], 'false', srcs(o[4])] for o in owners])
    srows = []
    for i, s in enumerate(rows(C.STAKES, 11), 1):
        (own, ent, st, sg, en, eg, pct, prec, ctl, src, note) = s
        srows.append([f'OS{i:05d}', oid[own], own, ent, st, gran(st, sg), en, gran(en, eg),
                      'observed' if en else 'unknown', pct, 'observed' if pct else 'unknown', prec if pct else '', '',
                      'not_tracked', ctl.strip(), note, 'true' if ('review' in note or not pct) else 'false', srcs(src), RETRIEVED])
    write(f'{out}/mufc_ownership_stakes.csv', ['stake_id', 'owner_id', 'owner_name', 'holding_entity', 'start_date',
          'start_date_granularity', 'end_date', 'end_date_granularity', 'end_date_status', 'equity_share_pct',
          'equity_share_pct_status', 'equity_share_pct_precision', 'voting_share_pct', 'voting_share_pct_status', 'control_role',
          'stake_note', 'needs_review', 'source_url', 'retrieved_at'], srows)
    erows = []
    for i, e in enumerate(rows(C.EVENTS, 11), 1):
        (dt, g, typ, own, amt, prec, ramt, rcur, bor, src, note) = e
        status = 'calculated' if prec == 'calculated' else ('observed' if amt else 'unknown')
        erows.append([f'FE{i:05d}', dt, gran(dt, g), typ, oid.get(own, ''), own, amt, status,
                      '' if prec == 'calculated' else prec, ramt, rcur, bor, note,
                      'true' if (status != 'observed' or 'review' in note) else 'false', srcs(src), RETRIEVED])
    write(f'{out}/mufc_finance_events.csv', ['event_id', 'event_date', 'event_date_granularity', 'event_type', 'owner_id',
          'party_name', 'amount_gbp', 'amount_gbp_status', 'amount_gbp_precision', 'reported_amount', 'reported_currency',
          'debt_borrower_entity', 'event_note', 'needs_review', 'source_url', 'retrieved_at'], erows)
    frows = []
    fin = [['Manchester United plc (consolidated)'] + f for f in rows(C.FIN, 11)] + rows(C.FIN_CH, 12)
    for f in fin:
        (ent, fy, pe, ssn, gross, gst, cash, net, nst, fc, src, note) = f
        frows.append([fy, ent, pe, ssn, gross, gst or 'unknown', cash,
                      'observed' if cash else 'unknown', net, nst or 'unknown', fc, 'observed' if fc else 'unknown',
                      '', 'unknown', 'GBP', note, 'true' if not gross else 'false', srcs(src), RETRIEVED])
    write(f'{out}/mufc_club_finances.csv', ['fiscal_year_id', 'reporting_entity', 'period_end_date', 'season_id', 'gross_debt',
          'gross_debt_status', 'cash', 'cash_status', 'net_debt', 'net_debt_status', 'finance_costs', 'finance_costs_status',
          'net_transfer_payables', 'net_transfer_payables_status', 'currency', 'finance_note', 'needs_review', 'source_url',
          'retrieved_at'], frows)
    print(json.dumps({'matches': len(matches), 'unmapped_competitions': unk, 'staff': len(staff), 'tenures': len(trows),
                      'bridge_rows': len(brows), 'documented_without_tenure': mismatch, 'matches_without_manager': nomgr,
                      'owners': len(owners), 'stakes': len(srows), 'events': len(erows), 'finance_years': len(frows)}, indent=1, default=str))

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
