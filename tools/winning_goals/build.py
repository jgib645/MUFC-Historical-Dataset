"""Build the match-winning goal table from the Part 7 match register.

Usage:
  python tools/winning_goals/build.py <mufc_matches.csv> <mufcinfo_matches.jsonl>[,<supplement.jsonl>...] \
      <player_source_identities.csv> <mufc_match_appearances.csv> <out_dir>

Definition (owner, 2026-12-05): in a United win the winning goal is United's goal
number (opponent_goals + 1), counted in chronological order. Goals are ordered by
minute, then added time (45'+2 comes before 46'). Where the order cannot be fixed
(unknown minutes, or a tie in the same minute between different scorers), the
scorer is only recorded if every goal that could be in that position was scored
by the same player.
"""
import csv, json, os, re, sys, unicodedata, collections

MIN_RE = re.compile(r"(\?\?|\d+)\s*'?\s*(?:\+\s*(\d+))?\s*'?")
FLAG_RE = re.compile(r"\((pen|o\.?g\.?)\)", re.I)


def norm(s):
    for a, b in (('æ', 'ae'), ('Æ', 'Ae'), ('ø', 'o'), ('Ø', 'O'), ('ß', 'ss'), ('-', ' ')):
        s = s.replace(a, b)
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode()
    s = re.sub(r'"[^"]*"', ' ', s)          # drop nicknames: Ron "Tudor" Davies
    s = re.sub(r"[^a-z ]", ' ', s.lower())
    return ' '.join(s.split())


def parse_scorers(text):
    """Return list of goals: dict(name, minute, added, pen, og, raw)."""
    goals, problems = [], []
    text = (text or '').strip().rstrip(',').strip()
    if not text:
        return goals, problems
    # split before a new name: comma, or a minute followed directly by a capitalised word
    text = re.sub(r"(\d'|\?\?'?)\s*\*{0,2}(?=[A-Z])", r"\1, ", text)
    name = None
    for piece in [p.strip() for p in text.split(',')]:
        if not piece:
            continue
        flags = {f.lower().replace('.', '') for f in FLAG_RE.findall(piece)}
        body = FLAG_RE.sub(' ', piece)
        m = re.match(r"^\s*\*{0,2}([^\d?]*?)\s*((?:\?\?|\d).*)?$", body)
        lead, rest = (m.group(1).strip(), m.group(2) or '') if m else ('', body)
        if lead:
            name = lead.strip(' *')
        if name is None:
            problems.append(f'no scorer name before "{piece}"')
            continue
        mins = MIN_RE.findall(rest)
        if not lead and goals and goals[-1]['name'] == name and goals[-1].get('placeholder'):
            goals.pop()   # "Johnny Berry, 5'": the minute belongs to the name before the comma
        placeholder = not mins
        if not mins:
            mins = [('??', '')]   # name listed without a minute
        # a "(pen) 49'" placed before the minute applies to that goal; "(pen)" after
        # the first of several minutes is ambiguous, so it goes to the first goal.
        for i, (mn, add) in enumerate(mins):
            goals.append(dict(
                name=name,
                minute=None if mn == '??' else int(mn),
                added=int(add) if add else 0,
                pen='pen' in flags and i == 0,
                og='og' in flags,
                raw=piece, placeholder=placeholder))
    return goals, problems


def rank_candidates(goals, k):
    """Goals that could be the k-th (0-based) goal in time order."""
    known = [g for g in goals if g['minute'] is not None]
    u = len(goals) - len(known)
    key = lambda g: (g['minute'], g['added'])
    out = []
    for g in goals:
        if g['minute'] is None:
            lo, hi = 0, len(goals) - 1
        else:
            lo = sum(1 for h in known if key(h) < key(g))
            hi = sum(1 for h in known if key(h) <= key(g)) - 1 + u
        if lo <= k <= hi:
            out.append(g)
    return out


def scorer_key(g):
    return ('og' if g['og'] else 'pl', norm(g['name']))


def main(matches_csv, jsonls, ident_csv, apps_csv, out_dir):
    matches = list(csv.DictReader(open(matches_csv, encoding='utf-8')))
    recs = {}
    for path in jsonls.split(','):
        for line in open(path, encoding='utf-8'):
            r = json.loads(line)
            recs[r['source_url']] = r
    ident = {}
    for r in csv.DictReader(open(ident_csv, encoding='utf-8')):
        if r['source'] == 'mufcinfo':
            ident[r['source_player_id']] = r['canonical_player_id']
    players = collections.defaultdict(set)
    for r in csv.DictReader(open(os.path.join(os.path.dirname(ident_csv), 'mufc_players.csv'), encoding='utf-8')):
        if not r['merged_into_player_id']:
            for nm in (r['display_name'], r['full_name']):
                players[norm(nm)].add(r['canonical_player_id'])
    app_goals = collections.defaultdict(dict)
    for r in csv.DictReader(open(apps_csv, encoding='utf-8')):
        if r['goals'] and r['goals'] != '0':
            app_goals[r['match_id']][r['canonical_player_id']] = int(r['goals'])

    rows, report = [], collections.Counter()
    for mt in matches:
        if mt['counts_as_competitive'] != 'true' or mt['match_status'] != 'played':
            continue
        shootout_win = (mt['decided_by'] == 'penalty_shootout' and mt['shootout_mufc'] and
                        mt['shootout_opponent'] and int(mt['shootout_mufc']) > int(mt['shootout_opponent']))
        if mt['result'] != 'win' and not (mt['result'] == 'draw' and shootout_win):
            continue
        row = dict(match_id=mt['match_id'], season_id=mt['season_id'],
                   competition_code=mt['competition_code'], match_date=mt['match_date'],
                   opponent_name=mt['opponent_name'], venue_type=mt['venue_type'],
                   mufc_goals=mt['mufc_goals'], opponent_goals=mt['opponent_goals'],
                   decided_by=mt['decided_by'], winning_goal_number='',
                   winning_goal_status='', canonical_player_id='', scorer_name='',
                   scorer_type='', winning_goal_minute='', winning_goal_added_time='',
                   winning_goal_minute_status='', is_penalty='', scored_in_extra_time='',
                   is_last_minute_winner='', candidate_scorers='', review_reason='',
                   mufc_scorers=mt['mufc_scorers'], source_url=mt['source_url'],
                   data_origin='calculated')
        if mt['result'] == 'draw':
            row['winning_goal_status'] = 'not_applicable_shootout'
            row['review_reason'] = (f"drawn {mt['mufc_goals']}-{mt['opponent_goals']}, "
                                    f"won {mt['shootout_mufc']}-{mt['shootout_opponent']} on penalties")
            rows.append(row); report[row['winning_goal_status']] += 1
            continue
        mg, og = int(mt['mufc_goals']), int(mt['opponent_goals'])
        k = og  # 0-based index of goal number og+1
        row['winning_goal_number'] = k + 1
        goals, problems = parse_scorers(mt['mufc_scorers'])
        rec = recs.get(mt['source_url'])
        lineup = rec['lineup'] if rec else []
        reasons = list(problems)
        if len(goals) != mg:
            reasons.append(f'scorer list has {len(goals)} goals, score says {mg}')
        cands = rank_candidates(goals, k) if len(goals) == mg else []
        keys = {scorer_key(g) for g in cands}
        if len(goals) != mg or not cands:
            status = 'unknown'
        elif len(keys) > 1:
            status = 'ambiguous_order'
            names = sorted({('own goal: ' if g['og'] else '') + g['name'] for g in cands})
            row['candidate_scorers'] = '; '.join(names)
            unk = sum(1 for g in goals if g['minute'] is None)
            reasons.append(f'{unk} United goal(s) without a minute' if unk else 'two goals in the same minute')
        else:
            g0 = cands[0]
            exact = len(cands) == 1 or all(g['minute'] is not None and
                                           (g['minute'], g['added']) == (g0['minute'], g0['added']) for g in cands)
            status = 'determined' if exact and g0['minute'] is not None else 'scorer_determined_minute_unknown'
            row['scorer_name'] = g0['name']
            row['scorer_type'] = 'own_goal' if g0['og'] else 'player'
            if exact and g0['minute'] is not None:
                row['winning_goal_minute'] = g0['minute']
                row['winning_goal_added_time'] = g0['added'] or ''
                row['winning_goal_minute_status'] = 'observed'
                row['is_penalty'] = 'true' if g0['pen'] else 'false'
                et = g0['minute'] > 90 or (g0['minute'] == 105 and g0['added'] > 0)
                row['scored_in_extra_time'] = 'true' if et else 'false'
                # winner in the 90th or 120th minute, including its added time
                row['is_last_minute_winner'] = 'true' if g0['minute'] in (90, 120) else 'false'
            else:
                row['winning_goal_minute_status'] = 'unknown'
                reasons.append('scorer known, but not which of their goals')
            if not g0['og']:
                pid = resolve(g0['name'], lineup, ident, app_goals.get(mt['match_id'], {}), players)
                if pid:
                    row['canonical_player_id'] = pid
                else:
                    reasons.append(f'could not link "{g0["name"]}" to a player id')
        row['winning_goal_status'] = status
        row['review_reason'] = '; '.join(reasons)
        rows.append(row); report[status] += 1

    os.makedirs(out_dir, exist_ok=True)
    cols = list(rows[0].keys())
    with open(f'{out_dir}/mufc_match_winning_goals.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, cols); w.writeheader(); w.writerows(rows)

    # player summary
    agg = collections.defaultdict(lambda: collections.Counter())
    names = {}
    for r in rows:
        if r['canonical_player_id'] and r['winning_goal_status'] in ('determined', 'scorer_determined_minute_unknown'):
            a = agg[r['canonical_player_id']]
            names.setdefault(r['canonical_player_id'], r['scorer_name'])
            a['winning_goals'] += 1
            a['winning_goals_competitive_1_0'] += r['mufc_goals'] == '1' and r['opponent_goals'] == '0'
            a['winning_penalties'] += r['is_penalty'] == 'true'
            a['extra_time_winners'] += r['scored_in_extra_time'] == 'true'
            a['last_minute_winners'] += r['is_last_minute_winner'] == 'true'
    with open(f'{out_dir}/mufc_player_winning_goals.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['canonical_player_id', 'scorer_name', 'winning_goals', 'one_nil_winners',
                    'winning_penalties', 'extra_time_winners', 'last_minute_winners', 'data_origin'])
        for pid, a in sorted(agg.items(), key=lambda x: (-x[1]['winning_goals'], x[0])):
            w.writerow([pid, names[pid], a['winning_goals'], a['winning_goals_competitive_1_0'],
                        a['winning_penalties'], a['extra_time_winners'], a['last_minute_winners'], 'calculated'])
    json.dump(dict(report), open(f'{out_dir}/winning_goals_report.json', 'w'), indent=1)
    print(dict(report), len(rows))


def resolve(name, lineup, ident, goals_by_pid, players):
    """Link a scorer name to a canonical id using the match line-up, else the player table."""
    n = norm(name)
    sur = n.split()[-1] if n else ''

    def pid_of(p):
        return ident.get(p['player_page'].rsplit('/', 1)[-1].replace('.html', ''))

    people = []
    for p in lineup:
        last, _, first = p['name'].partition(',')
        nick = re.findall(r'"([^"]+)"', p['name'])
        aliases = {norm(first + ' ' + last)} | {norm(x) for x in nick} | {norm(x + ' ' + last) for x in nick}
        people.append((aliases, norm(last), p))
    scorers = [p for _, _, p in people if p.get('goal_times') or p.get('goal_icons')]
    hits = [p for al, _, p in people if n in al]
    if not hits:
        hits = [p for _, last, p in people if last.split()[-1:] == [sur]]
        if len(hits) > 1:
            hits = [p for p in hits if p in scorers]
    if not hits and lineup:
        import difflib
        close = [p for _, last, p in people if p in scorers and
                 difflib.SequenceMatcher(None, last, sur).ratio() >= 0.8]
        hits = close if len(close) == 1 else (scorers if len(scorers) == 1 else [])
    if len(hits) == 1:
        pid = pid_of(hits[0])
        if pid and (not goals_by_pid or pid in goals_by_pid):
            return pid
    if not lineup:   # matches with no MUFCInfo line-up (mufc1878.com): unique name in the player table
        ids = players.get(n, set())
        if len(ids) == 1:
            return next(iter(ids))
    return ''


if __name__ == '__main__':
    main(*sys.argv[1:6])
