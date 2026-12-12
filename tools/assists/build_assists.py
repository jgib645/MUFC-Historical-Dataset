"""Build the goal-assist tables from hand-checked assist claims.

Inputs
  tools/assists/assist_claims.csv          one row per source statement (hand-checked, frozen)
  tools/assists/wyscout_claims.csv         assists from the Wyscout public event data (CC BY 4.0),
                                           made by wyscout_claims.py and cross-checked there
  tools/assists/reported_totals_claims.csv season or career totals a source states
  mufc_matches.csv (Part 7)                 match ids, dates and MUFCInfo scorer lists
  data/published/mufc_match_appearances.csv  who played in each match
  data/published/mufc_players.csv            player names

Outputs (data/published/)
  mufc_goal_assists.csv            one row per United goal whose assist is known, or whose
                                   lack of an assist is known (direct free kicks, direct
                                   corners, penalties); plus match-level rows where a source
                                   gives an assist count but not the goals
  mufc_assist_coverage.csv         per season: United goals vs goals with assist information
  mufc_assist_totals_reported.csv  totals stated by a source (never summed by us)
  assists_build_report.json
  README_ASSISTS.md                copy of GOAL_ASSISTS.md (definition, sources, coverage)

Rules
  * An assist is recorded only when a source says or describes it. Nothing is guessed.
  * The assist definition is in GOAL_ASSISTS.md ("Assist definition").
  * evidence_status: reported (the source says "assist"/"set up"), observed (recorded from video
    by the named observer, source_type video_review), inferred_from_description
    (the source describes the pass or cross the goal came from), deduced_from_count (the
    source gives a count that pins the goals), by_definition (penalties have no assist).
  * Woodwork or goalkeeper rebounds, defensive deflections and own goals give no assist; the
    claims file already applies this, and its note column says where a judgement was made.

Usage: python tools/assists/build_assists.py MATCHES_CSV [REPO_ROOT]
"""
import collections, csv, json, os, re, shutil, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scorers import norm, parse_scorers  # noqa: E402

EVIDENCE_RANK = {'reported': 0, 'observed': 0, 'deduced_from_count': 1, 'inferred_from_description': 2, 'by_definition': 3}
ERAS = [('1878-79', '1914-15', 'pre-1915'), ('1915-16', '1945-46', '1915-1946'),
        ('1946-47', '1969-70', '1946-1970'), ('1970-71', '1991-92', '1970-1992'),
        ('1992-93', '2003-04', '1992-2004'), ('2004-05', '2011-12', '2004-2012'),
        ('2012-13', '2099-00', '2012-present')]
OUT_COLS = ['goal_assist_id', 'match_id', 'match_date', 'season_id', 'competition_code',
            'counts_as_competitive', 'opponent_name', 'goal_list_position', 'goal_minute', 'goal_added_time',
            'scorer_player_id', 'scorer_name', 'assister_player_id', 'assister_name', 'assist_count',
            'goal_assist_status', 'assist_kind', 'evidence_status', 'goal_link_status',
            'conflict_status', 'source_types', 'source_urls', 'source_quote', 'claim_ids', 'note']


def era_of(season):
    for lo, hi, name in ERAS:
        if lo <= season <= hi:
            return name
    return 'unknown'


def read(path):
    with open(path, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def name_keys(display, full):
    keys = set()
    for s in (display, full):
        n = norm(s or '')
        if n:
            keys.add(n)
            keys.add(n.split()[-1])
            toks = n.split()
            for i in range(1, len(toks)):
                keys.add(' '.join(toks[i:]))       # "van nistelrooy", "da silva"
    return keys


def weak_keys(display, full):
    """First names and quoted nicknames ("Fred", "Rafael", "Antony"): used only when no surname matches."""
    keys = set()
    for s in (display, full):
        keys.update(norm(q) for q in re.findall(r'"([^"]+)"', s or ''))
        n = norm(s or '')
        if n:
            keys.add(n.split()[0])
    return keys


class Lineups:
    def __init__(self, apps, players):
        self.by_match = collections.defaultdict(list)
        for a in apps:
            self.by_match[a['match_id']].append(a['canonical_player_id'])
        self.players = {p['canonical_player_id']: p for p in players}

    def find(self, match_id, name):
        """Return (player_id, display_name) for a name among the match's players, or ('', '')."""
        n = norm(name or '')
        if not n:
            return '', ''
        hits = []
        for pid in self.by_match.get(match_id, []):
            p = self.players.get(pid, {})
            full = norm(p.get('display_name', '')) == n or norm(p.get('full_name', '')) == n
            if full or n in name_keys(p.get('display_name'), p.get('full_name')):
                hits.append((0 if full else 1, pid))
            elif n in weak_keys(p.get('display_name'), p.get('full_name')):
                hits.append((2, pid))
        hits.sort()
        if not hits or (len(hits) > 1 and hits[0][0] == hits[1][0]):
            return '', ''
        pid = hits[0][1]
        return pid, self.players[pid]['display_name']


def link_goal(goals, scorer_pid, scorer_name, minute, lineups, match_id, goal_ref=''):
    """Pick the United goal a claim refers to. Returns (goal, link_status).

    goal_ref, when the claims file gives one, is the goal's minute as MUFCInfo lists it
    (set by hand where the source's minute differs or the scorer scored more than once).
    """
    surname = norm(scorer_name).split()[-1] if norm(scorer_name) else ''
    mine = []
    for g in goals:
        if g['og']:
            continue
        pid, _ = lineups.find(match_id, g['name'])
        if (scorer_pid and pid == scorer_pid) or (surname and surname in norm(g['name']).split()):
            mine.append(g)
    if not mine:
        return None, 'scorer_not_in_scorer_list'
    if goal_ref:
        m = [g for g in mine if g['minute'] is not None and g['minute'] + g['added'] == int(goal_ref)]
        if len(m) == 1:
            return m[0], 'goal_linked_by_hand'
        raise ValueError(f'{match_id}: goal_ref {goal_ref} not among {scorer_name} goals')
    if minute:
        at = [g for g in mine if g['minute'] is not None]
        m = [g for g in at if g['minute'] + g['added'] == int(minute) or
             (g['minute'] == int(minute) and not g['added'])]
        if len(m) == 1:
            return m[0], 'goal_linked_by_minute'
        near = [g for g in at if abs(g['minute'] + g['added'] - int(minute)) <= 3]
        if len(near) == 1:
            return near[0], 'goal_linked_by_near_minute'
        return None, 'minute_not_in_scorer_list'
    if len(mine) == 1:
        return mine[0], 'goal_linked_only_goal_by_scorer'
    return None, 'scorer_has_several_goals'


def main(matches_csv, root):
    here = os.path.dirname(os.path.abspath(__file__))
    pub = os.path.join(root, 'data', 'published')
    matches = {m['match_id']: m for m in read(matches_csv)}
    lineups = Lineups(read(os.path.join(pub, 'mufc_match_appearances.csv')),
                      read(os.path.join(pub, 'mufc_players.csv')))
    claims = read(os.path.join(here, 'assist_claims.csv'))
    wy = os.path.join(here, 'wyscout_claims.csv')      # Wyscout public data, 2017-18 Premier League
    if os.path.exists(wy):
        claims += read(wy)
    video = os.path.join(here, 'video_review_claims.csv')  # owner's own video review (source_type video_review)
    if os.path.exists(video):
        claims += read(video)
    problems = []

    goals_by_match = {}
    for mid, m in matches.items():
        gl, _ = parse_scorers(m['mufc_scorers'])
        for i, g in enumerate(gl, 1):
            g['number'] = i
        goals_by_match[mid] = gl

    # 1. per-goal claims
    rows = {}            # key -> row
    count_claims = []
    for c in claims:
        mid = c['match_id']
        m = matches.get(mid)
        if not m:
            problems.append(f"{c['claim_id']}: match {mid} not in matches file")
            continue
        if m['match_date'] != c['match_date']:
            problems.append(f"{c['claim_id']}: date {c['match_date']} != {m['match_date']}")
        if not c['scorer_name']:
            count_claims.append(c)
            continue
        s_pid, s_name = lineups.find(mid, c['scorer_name'])
        a_pid, a_name = lineups.find(mid, c['assister_name']) if c['assister_name'] else ('', '')
        if c['assister_name'] and not a_pid:
            problems.append(f"{c['claim_id']}: assister {c['assister_name']} not found in {mid} lineup")
        if not s_pid:
            problems.append(f"{c['claim_id']}: scorer {c['scorer_name']} not found in {mid} lineup")
        goal, link = link_goal(goals_by_match[mid], s_pid, c['scorer_name'], c['goal_minute'], lineups, mid,
                               c.get('goal_ref', ''))
        gkey = goal['number'] if goal else 'x' + c['claim_id']
        key = (mid, gkey)
        new = dict(match_id=mid, goal_list_position=goal['number'] if goal else '',
                   goal_minute=(goal['minute'] if goal and goal['minute'] is not None else c['goal_minute']),
                   goal_added_time=(goal['added'] or '') if goal else '',
                   scorer_player_id=s_pid, scorer_name=s_name or c['scorer_name'],
                   assister_player_id=a_pid, assister_name=a_name or c['assister_name'],
                   assist_count=1 if c['assister_name'] else '',
                   goal_assist_status=c['goal_assist_status'], assist_kind=c['assist_kind'],
                   evidence_status=c['evidence_status'], goal_link_status=link, conflict_status='',
                   source_types=[c['source_type']], source_urls=[c['source_url']],
                   source_quote=c['source_quote'], claim_ids=[c['claim_id']],
                   note=[c['note']] if c['note'] else [])
        old = rows.get(key)
        if old is None:
            rows[key] = new
            continue
        same = (old['assister_player_id'], old['assister_name'], old['goal_assist_status']) == \
               (new['assister_player_id'], new['assister_name'], new['goal_assist_status'])
        if not same:
            old['conflict_status'] = 'disputed'
            old['note'].append(f"{c['claim_id']} ({c['source_type']}) gives "
                               f"{c['assister_name'] or c['goal_assist_status']}")
            problems.append(f"{c['claim_id']}: conflicts with {old['claim_ids']}")
        else:
            old['conflict_status'] = old['conflict_status'] or 'corroborated'
        for f in ('source_types', 'source_urls', 'claim_ids'):
            for v in new[f]:
                if v not in old[f]:
                    old[f].append(v)
        old['note'] += [n for n in new['note'] if n not in old['note']]
        if same and EVIDENCE_RANK[new['evidence_status']] < EVIDENCE_RANK[old['evidence_status']]:
            old['evidence_status'], old['source_quote'] = new['evidence_status'], new['source_quote']
        if same and not old['assist_kind'] and new['assist_kind']:
            old['assist_kind'] = new['assist_kind']

    # 2. penalties: no assist by definition (skipped where a claim already covers the goal)
    for mid, gl in goals_by_match.items():
        m = matches[mid]
        if m['match_status'] != 'played':
            continue
        for g in gl:
            if g['pen'] and not g['og'] and (mid, g['number']) not in rows:
                pid, nm = lineups.find(mid, g['name'])
                rows[(mid, g['number'])] = dict(
                    match_id=mid, goal_list_position=g['number'], goal_minute=g['minute'] if g['minute'] is not None else '',
                    goal_added_time=g['added'] or '', scorer_player_id=pid, scorer_name=nm or g['name'],
                    assister_player_id='', assister_name='', assist_count='',
                    goal_assist_status='unassisted_penalty', assist_kind='', evidence_status='by_definition',
                    goal_link_status='goal_linked_from_scorer_list', conflict_status='',
                    source_types=['mufcinfo_match'], source_urls=[m['source_url']], source_quote=g['raw'],
                    claim_ids=[], note=[])

    # 3. match-level counts ("set up three goals") minus the goals already linked
    for c in count_claims:
        mid = c['match_id']
        a_pid, a_name = lineups.find(mid, c['assister_name'])
        if not a_pid:
            problems.append(f"{c['claim_id']}: assister {c['assister_name']} not found in {mid} lineup")
        n = int(c['assist_count'] or 1)
        linked = sum(1 for (k_mid, _), r in rows.items()
                     if k_mid == mid and r['assister_player_id'] == a_pid and r['assister_player_id'])
        left = n - linked
        if left <= 0:
            continue
        key = (mid, 'count-' + c['claim_id'])
        rows[key] = dict(match_id=mid, goal_list_position='', goal_minute='', goal_added_time='',
                         scorer_player_id='', scorer_name='', assister_player_id=a_pid,
                         assister_name=a_name or c['assister_name'], assist_count=left,
                         goal_assist_status='assisted', assist_kind=c['assist_kind'],
                         evidence_status=c['evidence_status'], goal_link_status='match_level_count',
                         conflict_status='', source_types=[c['source_type']], source_urls=[c['source_url']],
                         source_quote=c['source_quote'], claim_ids=[c['claim_id']],
                         note=([c['note']] if c['note'] else []) +
                              ([f'source gives {n}; {linked} linked to goals in other rows'] if linked else []))

    # write
    out = []
    for key, r in rows.items():
        m = matches[r['match_id']]
        r.update(match_date=m['match_date'], season_id=m['season_id'], competition_code=m['competition_code'],
                 counts_as_competitive=m['counts_as_competitive'], opponent_name=m['opponent_name'])
        out.append(r)
    out.sort(key=lambda r: (r['match_date'], r['match_id'], r['goal_list_position'] == '',
                            r['goal_list_position'] if r['goal_list_position'] != '' else 0, r['assister_name']))
    for i, r in enumerate(out, 1):
        r['goal_assist_id'] = f'GA{i:05d}'
        for f in ('source_types', 'source_urls', 'claim_ids'):
            r[f] = ' | '.join(r[f])
        r['note'] = '; '.join(r['note'])
    with open(os.path.join(pub, 'mufc_goal_assists.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, OUT_COLS, lineterminator='\n')
        w.writeheader()
        w.writerows(out)

    # coverage by season
    cov = collections.OrderedDict()
    for mid, m in sorted(matches.items(), key=lambda kv: kv[1]['match_date']):
        if m['match_status'] != 'played' or m['counts_as_competitive'] != 'true':
            continue
        s = cov.setdefault(m['season_id'], collections.Counter())
        try:
            s['united_goals'] += int(m['mufc_goals'] or 0)
        except ValueError:
            pass
    for r in out:
        if r['counts_as_competitive'] != 'true' or r['season_id'] not in cov:
            continue
        s = cov[r['season_id']]
        if r['goal_assist_status'] == 'assisted':
            s['assists_recorded'] += int(r['assist_count'] or 1)
            if r['goal_link_status'] == 'match_level_count':
                s['assists_not_linked_to_goal'] += int(r['assist_count'])
        elif r['goal_assist_status'] == 'unassisted_penalty':
            s['penalties'] += 1
        else:
            s['unassisted_set_piece'] += 1
    event_seasons = {r['season_id'] for r in out if 'wyscout_event_data' in r['source_types']}
    cov_cols = ['season_id', 'era', 'united_goals', 'assists_recorded', 'assists_not_linked_to_goal',
                'unassisted_set_piece', 'penalties', 'goals_with_assist_information',
                'goals_with_assist_information_pct', 'coverage_note']
    with open(os.path.join(pub, 'mufc_assist_coverage.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, cov_cols, lineterminator='\n')
        w.writeheader()
        for season, s in cov.items():
            known = s['assists_recorded'] + s['unassisted_set_piece'] + s['penalties']
            w.writerow(dict(season_id=season, era=era_of(season), united_goals=s['united_goals'],
                            assists_recorded=s['assists_recorded'],
                            assists_not_linked_to_goal=s['assists_not_linked_to_goal'],
                            unassisted_set_piece=s['unassisted_set_piece'], penalties=s['penalties'],
                            goals_with_assist_information=known,
                            goals_with_assist_information_pct=round(100 * known / s['united_goals'], 1)
                            if s['united_goals'] else '',
                            coverage_note=('partial: Premier League goals from Wyscout event data, other '
                                           'competitions from anecdotal and descriptive sources; '
                                           if season in event_seasons else
                                           'partial: anecdotal and descriptive sources only; ')
                                          + 'a missing assist is unknown, never zero'))

    # reported totals: copied as the source states them
    tot = read(os.path.join(here, 'reported_totals_claims.csv'))
    players = lineups.players
    by_name = collections.defaultdict(list)
    for pid, p in players.items():
        by_name[norm(p['display_name'])].append(pid)
    for t in tot:
        pids = by_name.get(norm(t['player_name']), [])
        t['canonical_player_id'] = pids[0] if len(pids) == 1 else ''
        if len(pids) != 1:
            problems.append(f"totals {t['claim_id']}: player {t['player_name']} matched {len(pids)} ids")
    tcols = ['claim_id', 'canonical_player_id', 'player_name', 'scope', 'season_id', 'competition_scope',
             'assists', 'assists_precision', 'as_of_date', 'source_type', 'source_url', 'source_quote']
    with open(os.path.join(pub, 'mufc_assist_totals_reported.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, tcols, lineterminator='\n', extrasaction='ignore')
        w.writeheader()
        w.writerows(tot)

    era = collections.OrderedDict((e[2], collections.Counter()) for e in ERAS)
    for season, s in cov.items():
        era[era_of(season)].update(s)
    report = dict(
        claims=len(claims), rows=len(out),
        by_status=collections.Counter(r['goal_assist_status'] for r in out),
        by_evidence=collections.Counter(r['evidence_status'] for r in out),
        by_link=collections.Counter(r['goal_link_status'] for r in out),
        corroborated=sum(1 for r in out if r['conflict_status'] == 'corroborated'),
        disputed=sum(1 for r in out if r['conflict_status'] == 'disputed'),
        coverage_by_era={k: dict(v) for k, v in era.items()},
        reported_totals=len(tot), problems=problems)
    with open(os.path.join(pub, 'assists_build_report.json'), 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=1, default=dict)
        f.write('\n')
    # ship the assist definition and coverage notes with the release (release/notes/)
    shutil.copyfile(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'GOAL_ASSISTS.md'),
                    os.path.join(pub, 'README_ASSISTS.md'))
    return report


if __name__ == '__main__':
    rep = main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else
               os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    print(json.dumps({k: v for k, v in rep.items() if k != 'problems'}, indent=1, default=dict))
    print(len(rep['problems']), 'problems')
    for p in rep['problems']:
        print(' ', p)
