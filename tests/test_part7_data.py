"""Integrity checks for the Part 7 published tables (keys, references, value rules)."""
import csv, collections, pathlib, pytest
D = pathlib.Path(__file__).resolve().parents[1] / 'data' / 'published'
pytestmark = pytest.mark.skipif(not (D / 'mufc_matches.csv').exists(), reason='Part 7 data not built')

def load(name):
    with open(D / name, encoding='utf-8') as f:
        return list(csv.DictReader(f))

def test_unique_keys():
    for name, key in [('mufc_matches.csv', ('match_id',)), ('mufc_staff.csv', ('staff_id',)),
                      ('mufc_staff_tenures.csv', ('tenure_id',)), ('mufc_owners.csv', ('owner_id',)),
                      ('mufc_ownership_stakes.csv', ('stake_id',)), ('mufc_finance_events.csv', ('event_id',)),
                      ('mufc_club_finances.csv', ('fiscal_year_id', 'reporting_entity')),
                      ('mufc_match_staff.csv', ('match_id', 'staff_id', 'role_code'))]:
        c = collections.Counter(tuple(r[k] for k in key) for r in load(name))
        assert all(v == 1 for v in c.values()), name

def test_references():
    staff = {r['staff_id'] for r in load('mufc_staff.csv')}
    matches = {r['match_id'] for r in load('mufc_matches.csv')}
    roles = {r['role_code'] for r in load('staff_roles.csv')}
    teams = {r['team_code'] for r in load('teams.csv')}
    owners = {r['owner_id'] for r in load('mufc_owners.csv')}
    for r in load('mufc_staff_tenures.csv'):
        assert r['staff_id'] in staff and r['role_code'] in roles and r['team_code'] in teams
    for r in load('mufc_match_staff.csv'):
        assert r['match_id'] in matches and r['staff_id'] in staff and r['role_code'] in roles
    for r in load('mufc_ownership_stakes.csv'):
        assert r['owner_id'] in owners

def test_one_person_in_charge_per_match():
    rows = [r for r in load('mufc_match_staff.csv') if r['in_charge_of_team'] == 'true']
    c = collections.Counter(r['match_id'] for r in rows)
    named = {r['match_id'] for r in load('mufc_matches.csv') if r['mufcinfo_manager']}
    # Matches with no documented manager (the 1880s, before the club named a secretary) have no in-charge row.
    # Wartime matches (not on MUFCInfo) take the manager from the tenure in force, marked derived_from_tenure.
    assert named <= set(c)
    assert all(r['link_basis'] == 'derived_from_tenure' for r in rows if r['match_id'] not in named)
    assert all(v == 1 for v in c.values())

def test_unknown_is_not_zero():
    for r in load('mufc_matches.csv'):
        for f in ('mufc_goals', 'opponent_goals'):
            assert (r[f] == '') == (r[f + '_status'] == 'unknown')
            if r[f] == '0':
                assert r[f + '_status'] == 'zero'

def test_result_matches_score():
    for r in load('mufc_matches.csv'):
        if r['result']:
            a, b = int(r['mufc_goals']), int(r['opponent_goals'])
            assert r['result'] == ('win' if a > b else 'draw' if a == b else 'loss')
