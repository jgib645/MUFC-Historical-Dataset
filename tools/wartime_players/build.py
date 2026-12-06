"""Add player records for wartime-only players (guests and never-capped club players) and link the wartime scorers.

Owner request 2026-12-06: honour the players of 1915-19 and 1939-46 wartime football who have no player record,
"mostly guest players". Records are appended to mufc_players.csv with new ids (never renumbering) and
player_scope = wartime_only, so official player counts (player_scope = official) do not change.

Sources: MUFCInfo is the authority for players but has no wartime line-ups or squads, so identification comes from
Wikipedia (secondary): the wartime season pages' scorer links, the category "Manchester United F.C. wartime guest
players", and individual player articles. The hand-checked identifications, with the evidence for each, are in
tools/wartime_players/identifications.csv:
  action = new        -> a new wartime_only record (identified, probable, or name_only when only a surname is known)
  action = existing   -> the scorer is an existing official player (linked by the Wikipedia link target)
  action = uncertain  -> left unlinked; a candidate id is kept in candidate_player_id for review

Re-runnable: ids already given (kept in mufc_wartime_players.csv by wartime_key) are reused. Run after
tools/wartime_matches/build.py and after anything that rewrites mufc_players.csv (tools/mufcinfo/*).

Usage: python tools/wartime_players/build.py data/published
"""
import csv, collections, json, os, sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))
from src.schema.players import MufcPlayer  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
RETRIEVED = '2026-12-06'
CATEGORY_URL = 'https://en.wikipedia.org/wiki/Category:Manchester_United_F.C._wartime_guest_players'
WARS = {'WWI': ('1915', '1919'), 'WWII': ('1939', '1946')}
ROLE_TEXT = {'guest': 'wartime guest player', 'club_player': 'registered with United but no official appearance',
             '': 'role not known'}


def read(path):
    with open(path, encoding='utf-8') as f:
        r = csv.DictReader(f)
        return list(r.fieldnames), list(r)


def write(path, header, rows):
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, header, extrasaction='raise')
        w.writeheader(); w.writerows(rows)


def war_of(date):
    return 'WWI' if date < '1920' else 'WWII'


def status(v):
    return 'observed' if v else 'unknown'


def player_row(header, pid, ident, scorer_names):
    row = {k: '' for k in header}
    st = ident['identification_status']
    notes = [f"Wartime-only record ({ident['war']}; {ROLE_TEXT[ident['wartime_role']]}): no official United appearance,"
             f" so not counted in official totals."]
    if st == 'name_only':
        notes.append('Identity unresolved: the source gives only the name as recorded in the match report.')
    elif st == 'probable':
        notes.append('Identity is probable, not confirmed (see mufc_wartime_players.csv).')
    notes.append(ident['note'])
    has_death = bool(ident['date_of_death'])
    row.update(
        canonical_player_id=pid, display_name=ident['display_name'],
        full_name=ident['full_name'], full_name_status=status(ident['full_name']),
        date_of_birth=ident['date_of_birth'], date_of_birth_status=status(ident['date_of_birth']),
        date_of_birth_approximate='false' if ident['date_of_birth'] else '',
        place_of_birth=ident['place_of_birth'], place_of_birth_status=status(ident['place_of_birth']),
        date_of_death=ident['date_of_death'], date_of_death_status=status(ident['date_of_death']),
        date_of_death_approximate='false' if has_death else '',
        place_of_death=ident['place_of_death'], place_of_death_status=status(ident['place_of_death']),
        nationality='', nationality_status='unknown',
        position_group=ident['position_group'], position_group_status=status(ident['position_group']),
        primary_position=ident['primary_position'], primary_position_status=status(ident['primary_position']),
        secondary_positions=ident['secondary_positions'],
        preferred_foot='', preferred_foot_status='unknown', height_cm='', height_cm_status='unknown',
        # No official appearance: debut / last appearance / seasons do not apply to these records.
        mufc_debut_date_status='not_applicable', mufc_last_appearance_date_status='not_applicable',
        mufc_first_season_status='not_applicable', mufc_last_season_status='not_applicable',
        mufc_academy_graduate='',
        identity_verification_status='unverified' if st == 'identified' else 'pending_review',
        player_record_status='candidate',
        aliases='|'.join(n for n in scorer_names if n != ident['display_name']),
        identity_notes=' '.join(notes), academy_needs_review='false', player_scope='wartime_only')
    MufcPlayer(**{k: (v if v != '' else None) for k, v in row.items()})  # schema check
    return row


def main(pub):
    _, idents = read(os.path.join(HERE, 'identifications.csv'))
    ph, players = read(os.path.join(pub, 'mufc_players.csv'))
    if 'player_scope' not in ph:
        ph.append('player_scope')
        for p in players: p['player_scope'] = 'official'
    known = {p['canonical_player_id'] for p in players}

    wp_path = os.path.join(pub, 'mufc_wartime_players.csv')
    old_ids = {r['wartime_key']: r['canonical_player_id'] for r in read(wp_path)[1]} if os.path.exists(wp_path) else {}
    next_id = max(int(p['canonical_player_id'][1:]) for p in players) + 1

    sh, scorers = read(os.path.join(pub, 'mufc_wartime_scorers.csv'))
    for col in ('candidate_player_id', 'link_note'):
        if col not in sh: sh.append(col)

    by_name = {}  # (war, scorer name) -> identification
    ids = {}
    new_players = []
    for ident in idents:
        names = [n for n in ident['scorer_names'].split('|') if n]
        for n in names: by_name[(ident['war'], n)] = ident
        if ident['action'] != 'new': continue
        pid = old_ids.get(ident['key'])
        if not pid:
            pid = f'P{next_id:05d}'; next_id += 1
        ids[ident['key']] = pid
        if pid not in known:
            new_players.append(player_row(ph, pid, ident, names))

    # Link the scorer rows.
    stats = collections.defaultdict(lambda: dict(matches=set(), goals=0, dates=[]))
    for s in scorers:
        s.setdefault('candidate_player_id', ''); s.setdefault('link_note', '')
        ident = by_name.get((war_of(s['match_date']), s['scorer_name']))
        if not ident: continue
        if ident['action'] == 'new':
            pid = ids[ident['key']]
            s['canonical_player_id'] = pid
            s['canonical_player_id_status'] = {'identified': 'matched_wartime_record',
                                               'probable': 'matched_wartime_record_probable',
                                               'name_only': 'matched_wartime_record_name_only'}[ident['identification_status']]
            st = stats[ident['key']]; st['matches'].add(s['match_id']); st['goals'] += int(s['goals']); st['dates'].append(s['match_date']); st['url'] = s['source_url']
            s['candidate_player_id'] = ''
        elif ident['action'] == 'existing':
            s['canonical_player_id'] = ident['existing_player_id']
            s['canonical_player_id_status'] = 'matched_by_wikipedia_link'
            s['candidate_player_id'] = ''
        else:  # uncertain
            s['canonical_player_id'] = ''
            s['canonical_player_id_status'] = 'uncertain'
            cand = ident['existing_player_id'] or (ids.get('ireland') if ident['key'] == 'ireland_wwii' else '')
            s['candidate_player_id'] = cand or ''
        s['link_note'] = ident['note']

    wartime_rows = []
    for ident in idents:
        if ident['action'] != 'new': continue
        st = stats.get(ident['key'], dict(matches=set(), goals=0, dates=[]))
        wartime_rows.append(dict(
            canonical_player_id=ids[ident['key']], wartime_key=ident['key'], display_name=ident['display_name'],
            recorded_scorer_names=ident['scorer_names'], war=ident['war'],
            war_seasons=f"{WARS[ident['war']][0]}-{WARS[ident['war']][1]}",
            wartime_role=ident['wartime_role'] or 'unknown', identification_status=ident['identification_status'],
            needs_review='false' if ident['identification_status'] == 'identified' else 'true',
            recorded_scoring_matches=len(st['matches']), recorded_goals=st['goals'],
            first_recorded_goal_date=min(st['dates']) if st['dates'] else '',
            last_recorded_goal_date=max(st['dates']) if st['dates'] else '',
            in_scorer_records='true' if st['matches'] else 'false',
            wikipedia_url=ident['wikipedia_url'],
            evidence_source='wikipedia_article' if ident['wikipedia_url'] and ident['identification_status'] == 'identified'
            else 'wikipedia_category' if ident['identification_status'] == 'probable'
            else 'wikipedia_season_page_scorer_text',
            source_url=ident['wikipedia_url'] or st.get('url') or CATEGORY_URL,
            retrieved_at=RETRIEVED, note=ident['note']))

    write(os.path.join(pub, 'mufc_players.csv'), ph, players + new_players)
    write(os.path.join(pub, 'mufc_wartime_scorers.csv'), sh, scorers)
    write(wp_path, list(wartime_rows[0].keys()), wartime_rows)
    report = dict(
        new_player_records=len(new_players), id_range=[new_players[0]['canonical_player_id'], new_players[-1]['canonical_player_id']] if new_players else [],
        wartime_records=len(wartime_rows),
        by_war=collections.Counter(r['war'] for r in wartime_rows),
        by_identification=collections.Counter(r['identification_status'] for r in wartime_rows),
        by_role=collections.Counter(r['wartime_role'] for r in wartime_rows),
        not_in_scorer_records=sum(r['in_scorer_records'] == 'false' for r in wartime_rows),
        scorer_rows=len(scorers),
        scorer_link_status=collections.Counter(s['canonical_player_id_status'] for s in scorers),
        scorer_rows_unlinked=sum(not s['canonical_player_id'] for s in scorers if not s['scorer_name'].startswith(('own goal', 'unknown'))))
    with open(os.path.join(pub, 'wartime_players_report.json'), 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=1, default=str)
    print(json.dumps(report, indent=1, default=str))


if __name__ == '__main__':
    main(sys.argv[1])
