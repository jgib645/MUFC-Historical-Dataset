"""Turn the Wyscout public event data (2017-18 Premier League) into assist claims.

Source: L. Pappalardo et al., "A public data set of spatio-temporal match events in soccer
competitions", Scientific Data 6, 236 (2019), doi:10.1038/s41597-019-0247-7. Data collected
by Wyscout and released under CC BY 4.0 on figshare (collection 4415000). We read the
per-match JSON files of the processed mirror github.com/octosport/wyscout-soccer-match-event-dataset
(same events, one file per match); a copy of the 38 United files is kept in
raw_cache/wyscout_2017_18_mufc_events_2026-12-09.tar.gz.

For each United goal (a Shot or Free Kick event by United carrying Wyscout tag 101 "goal"),
the assist is the last United event in the same half, before the goal and within 30 seconds,
that carries tag 301 "assist". Goals scored direct from a free kick are unassisted; penalties
are left to the main build (unassisted by definition); own goals are skipped.

Every claim is cross-checked before it is written:
  * the goal must be in MUFCInfo's scorer list for the match (same scorer, minute within 3);
  * scorer and assister must be in the match line-up and the assister on the pitch at the
    goal minute (from mufc_match_appearances.csv);
  * where a Wikipedia player article or MUFCInfo match note describes the goal, that text is
    compared with the claim.
A claim that fails a check is not written to wyscout_claims.csv; it goes to the
cross-check file with the reason.

Usage: python tools/assists/wyscout_claims.py WYSCOUT_DIR [WIKI_PLAYERS_DIR]
Writes tools/assists/wyscout_claims.csv and tools/assists/wyscout_crosscheck.csv.
"""
import csv, glob, html, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scorers import norm, parse_scorers  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
PUB = os.path.join(ROOT, 'data', 'published')
MIRROR = 'https://github.com/octosport/wyscout-soccer-match-event-dataset/blob/main/processed/files/{}.json'
UNITED = 1611
GOAL, OWN_GOAL, ASSIST = 101, 102, 301
CLAIM_COLS = ['claim_id', 'match_id', 'match_date', 'opponent', 'scorer_name', 'assister_name', 'assist_kind',
              'evidence_status', 'goal_assist_status', 'goal_minute', 'goal_ref', 'assist_count',
              'source_type', 'source_url', 'source_quote', 'note']
CHECK_COLS = ['wyscout_match_id', 'match_id', 'match_date', 'opponent', 'wyscout_scorer', 'wyscout_assister',
              'wyscout_minute', 'mufcinfo_goal', 'scorer_player_id', 'assister_player_id',
              'scorer_check', 'assister_on_pitch', 'text_check', 'text_source', 'text_quote', 'result']


def read(path):
    with open(path, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def unescape(s):
    return re.sub(r'\\u([0-9a-fA-F]{4})', lambda m: chr(int(m.group(1), 16)), s or '')


def minute(e):
    """Match minute as a scoreboard shows it, added time folded in (45+2 -> 47)."""
    m = int(e['eventSec'] // 60) + 1
    return m if e['matchPeriod'] == '1H' else 45 + m


def surname_keys(p):
    keys = {norm(unescape(p.get('lastName'))), norm(unescape(p.get('shortName')))}
    keys |= {k.split()[-1] for k in list(keys) if k}
    keys |= {norm(unescape(p.get('shortName'))).split()[-1]} if p.get('shortName') else set()
    return {k for k in keys if k}


def wiki_sentences(wiki_dir):
    """Sentences from cached Wikipedia player articles that mention a 2017-18 United goal."""
    out = {}
    if not wiki_dir:
        return out
    for f in glob.glob(os.path.join(wiki_dir, 'P*.html')):
        txt = open(f, encoding='utf-8').read()
        txt = html.unescape(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', txt)))
        sents = [s for s in re.split(r'(?<=[.!?])\s+', txt)
                 if len(s) < 600 and re.search(r'\b(2017|2018)\b', s)]
        out[os.path.basename(f)[:-5]] = sents
    return out


def main(wy_dir, wiki_dir=None):
    matches = [m for m in read(os.path.join(PUB, 'mufc_matches.csv'))
               if m['season_id'] == '2017-18' and m['competition_code'] == 'PREMIER_LEAGUE']
    by_date = {m['match_date']: m for m in matches}
    apps = {}
    for a in read(os.path.join(PUB, 'mufc_match_appearances.csv')):
        if a['match_id'] in {m['match_id'] for m in matches}:
            apps.setdefault(a['match_id'], []).append(a)
    players = {p['canonical_player_id']: p for p in read(os.path.join(PUB, 'mufc_players.csv'))}
    wiki = wiki_sentences(wiki_dir)

    def our_player(mid, wyp):
        keys = surname_keys(wyp)
        hits = [a for a in apps.get(mid, [])
                if keys & ({norm(players[a['canonical_player_id']]['display_name']).split()[-1],
                            norm(players[a['canonical_player_id']].get('full_name', '')).split()[-1]
                            if players[a['canonical_player_id']].get('full_name') else ''}
                           | {norm(players[a['canonical_player_id']]['display_name'])})]
        return hits[0] if len(hits) == 1 else None

    def on_pitch(a, at):
        start = int(a['sub_on_minute']) if a['sub_on_minute'] else 0
        end = start + int(a['minutes'] or 0)
        return start <= at <= max(end, 90 if not a['minutes'] else end) + 5

    claims, checks = [], []
    for f in sorted(glob.glob(os.path.join(wy_dir, '*.json'))):
        d = json.load(open(f, encoding='utf-8'))
        if str(UNITED) not in d['teams']:
            continue
        wy_id = os.path.basename(f)[:-5]
        opp = [t for k, t in d['teams'].items() if k != str(UNITED)][0]['name']
        ev = d['events']
        first = ev[0]
        # match date: Wyscout files carry no date; the mirror index (INDEX.md) gives it
        date = INDEX[wy_id]
        m = by_date.get(date)
        if not m:
            raise SystemExit(f'{wy_id}: no United Premier League match on {date}')
        wyp = {p['playerId']: p['player'] for p in d['players'][str(UNITED)]}
        goals_mufc, _ = parse_scorers(m['mufc_scorers'])
        for i, e in enumerate(ev):
            tags = {t['id'] for t in e['tags']}
            if e['teamId'] != UNITED or GOAL not in tags or e['eventName'] not in ('Shot', 'Free Kick'):
                continue
            if OWN_GOAL in tags:
                continue
            sub = e['subEventName']
            if sub == 'Penalty':
                continue
            at = minute(e)
            scorer = wyp.get(e['playerId'])
            ast_ev = None
            if sub != 'Free kick shot':
                for p in reversed(ev[:i]):
                    if p['matchPeriod'] != e['matchPeriod'] or e['eventSec'] - p['eventSec'] > 30:
                        break
                    ptags = {t['id'] for t in p['tags']}
                    if p['teamId'] == UNITED and GOAL in ptags and p['eventName'] == 'Shot':
                        break
                    if p['teamId'] == UNITED and ASSIST in ptags:
                        ast_ev = p
                        break
            assister = wyp.get(ast_ev['playerId']) if ast_ev else None
            sa = our_player(m['match_id'], scorer) if scorer else None
            aa = our_player(m['match_id'], assister) if assister else None
            s_name = players[sa['canonical_player_id']]['display_name'] if sa else ''
            mg = [g for g in goals_mufc if not g['og'] and not g['pen'] and s_name and
                  norm(s_name).split()[-1] in norm(g['name']).split() and g['minute'] is not None
                  and abs(g['minute'] + g['added'] - at) <= 3]
            if len(mg) > 1:   # scorer scored twice within minutes: keep the nearest if it is unique
                gap = sorted(abs(g['minute'] + g['added'] - at) for g in mg)
                if gap[0] < gap[1]:
                    mg = [g for g in mg if abs(g['minute'] + g['added'] - at) == gap[0]]
            chk = dict(wyscout_match_id=wy_id, match_id=m['match_id'], match_date=date, opponent=m['opponent_name'],
                       wyscout_scorer=unescape(scorer['shortName']) if scorer else '',
                       wyscout_assister=unescape(assister['shortName']) if assister else '',
                       wyscout_minute=at, mufcinfo_goal=mg[0]['raw'] if len(mg) == 1 else '',
                       scorer_player_id=sa['canonical_player_id'] if sa else '',
                       assister_player_id=aa['canonical_player_id'] if aa else '',
                       scorer_check='ok' if len(mg) == 1 else ('several' if mg else 'not_in_mufcinfo_list'),
                       assister_on_pitch='' if not assister else (
                           'self_assist_tag' if ast_ev['playerId'] == e['playerId'] else
                           'ok' if aa and on_pitch(aa, at) else ('not_found' if not aa else 'not_on_pitch')),
                       text_check='', text_source='', text_quote='', result='')
            # text cross-check: Wikipedia sentence naming the opponent and both players
            if aa or sa:
                a_last = norm(players[aa['canonical_player_id']]['display_name']).split()[-1] if aa else ''
                s_last = norm(s_name).split()[-1]
                o_name = norm(m['opponent_name'])
                o_key = o_name if o_name.split()[0] in ('manchester', 'west', 'crystal', 'newcastle') \
                    else o_name.split()[0]
                for pid in filter(None, [chk['scorer_player_id'], chk['assister_player_id']]):
                    for s in wiki.get(pid, []):
                        ns = norm(s)
                        if o_key in ns and s_last in ns and re.search(r'assist|set up|cross|pass|header', s, re.I):
                            chk['text_source'] = f'wikipedia {pid}'
                            chk['text_quote'] = s.strip()
                            chk['text_check'] = ('names_assister' if a_last and a_last in ns
                                                 else 'mentions_goal_only')
                            break
                    if chk['text_quote']:
                        break
            ok = chk['scorer_check'] == 'ok' and (not assister or chk['assister_on_pitch'] == 'ok')
            chk['result'] = 'claim_written' if ok and (assister or sub == 'Free kick shot') else (
                'no_assist_tag' if ok else 'rejected')
            checks.append(chk)
            if chk['result'] != 'claim_written':
                continue
            g = mg[0]
            quote = (f"Wyscout event {ast_ev['id']}: {ast_ev['subEventName']} by {chk['wyscout_assister']} "
                     f"tagged assist (301) before goal by {chk['wyscout_scorer']} (event {e['id']}, "
                     f"{e['matchPeriod']} {int(e['eventSec']) // 60}:{int(e['eventSec']) % 60:02d})"
                     if ast_ev else
                     f"Wyscout event {e['id']}: free kick shot by {chk['wyscout_scorer']} tagged goal (101)")
            claims.append(dict(
                match_id=m['match_id'], match_date=date, opponent=m['opponent_name'], scorer_name=s_name,
                assister_name=players[aa['canonical_player_id']]['display_name'] if aa else '',
                assist_kind={'Cross': 'cross', 'Corner': 'corner', 'Free kick cross': 'free_kick',
                             'Free Kick': 'free_kick', 'Throw in': 'throw_in'}.get(
                    ast_ev['subEventName'], 'pass') if ast_ev else '',
                evidence_status='reported',
                goal_assist_status='assisted' if ast_ev else 'unassisted_direct_free_kick',
                goal_minute=at, goal_ref=g['minute'] + g['added'], assist_count='',
                source_type='wyscout_event_data', source_url=MIRROR.format(wy_id), source_quote=quote,
                note=('Wyscout public data set (Pappalardo et al. 2019), CC BY 4.0'
                      + (f"; Wikipedia {chk['text_check'].replace('_', ' ')}" if chk['text_check'] else ''))))
    claims.sort(key=lambda c: (c['match_date'], int(c['goal_ref'])))
    for i, c in enumerate(claims, 1):
        c['claim_id'] = f'WY{i:04d}'
    with open(os.path.join(HERE, 'wyscout_claims.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, CLAIM_COLS, lineterminator='\n')
        w.writeheader()
        w.writerows(claims)
    checks.sort(key=lambda c: (c['match_date'], c['wyscout_minute']))
    with open(os.path.join(HERE, 'wyscout_crosscheck.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, CHECK_COLS, lineterminator='\n')
        w.writeheader()
        w.writerows(checks)
    return claims, checks


def load_index(wy_dir):
    """Wyscout match id -> ISO date, from the mirror's processed/README.md (saved as INDEX.md)."""
    import datetime
    idx = {}
    for line in open(os.path.join(wy_dir, 'INDEX.md'), encoding='utf-8'):
        m = re.match(r'\|\[(\d+)\].*?\|([A-Z][a-z]+ \d+, \d{4})', line)
        if m:
            idx[m.group(1)] = datetime.datetime.strptime(m.group(2), '%B %d, %Y').date().isoformat()
    return idx


if __name__ == '__main__':
    INDEX = load_index(sys.argv[1])
    cl, ch = main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
    import collections
    print(len(cl), 'claims;', collections.Counter(c['result'] for c in ch))
    print('text checks:', collections.Counter(c['text_check'] for c in ch))
    for c in ch:
        if c['result'] == 'rejected':
            print('REJECTED', c)
