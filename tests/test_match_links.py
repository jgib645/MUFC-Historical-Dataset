"""Checks for the match link tables: ownership periods, opponents and per-match captains."""
import csv, collections, pathlib, pytest
D = pathlib.Path(__file__).resolve().parents[1] / 'data' / 'published'
pytestmark = pytest.mark.skipif(not (D / 'mufc_ownership_periods.csv').exists(), reason='match links not built')

def load(name):
    with open(D / name, encoding='utf-8') as f:
        return list(csv.DictReader(f))

def test_periods_are_contiguous_and_half_open():
    p = load('mufc_ownership_periods.csv')
    for a, b in zip(p, p[1:]):
        assert a['end_date'] == b['start_date'] and a['start_date'] < a['end_date']
    assert p[-1]['end_date'] == '' and p[-1]['end_date_status'] == 'ongoing'
    owners = {r['owner_id'] for r in load('mufc_owners.csv')}
    for r in p:
        assert all(o in owners for o in r['controlling_owner_ids'].split(';') if o)

def test_every_match_has_the_period_its_date_falls_in():
    p = load('mufc_ownership_periods.csv')
    for m in load('mufc_matches.csv'):
        d = (m['match_date'] + '-01-01')[:10]
        hit = [r['ownership_period_id'] for r in p if r['start_date'] <= d and (not r['end_date'] or d < r['end_date'])]
        assert hit == [m['ownership_period_id']], m['match_id']
        assert m['ownership_period_status'] in ('derived', 'boundary_uncertain', 'derived_partial_date')

def test_opponents():
    opp = load('mufc_opponents.csv')
    names = {r['opponent_name']: r['opponent_id'] for r in opp}
    ids = set(names.values())
    for r in opp:
        assert not r['parent_opponent_id'] or r['parent_opponent_id'] in ids
    for m in load('mufc_matches.csv'):
        assert names[m['opponent_name']] == m['opponent_id']
    assert names['Ardwick'] == names['Manchester City'] and names['Small Heath'] == names['Birmingham City']

def test_captains_one_row_per_match_and_labelled():
    caps = load('mufc_match_captains.csv')
    assert [c['match_id'] for c in caps] == [m['match_id'] for m in load('mufc_matches.csv')]
    for c in caps:
        assert c['captain_status'] in ('observed', 'unknown')
        assert (c['captain_player_id'] != '') == (c['captain_status'] == 'observed') == (c['source_url'] != '')
        assert c['captain_source'] in ('', 'mufcinfo', 'wikipedia')
        if c['derived_captain_player_id']:
            assert c['derived_captain_basis'] == 'season_captain_started'
            assert c['derived_captain_player_id'] == c['season_captain_player_id']

@pytest.mark.skipif(not (D / 'mufc_match_appearances.csv').exists(), reason='player tables not merged yet')
def test_observed_captain_played():
    apps = collections.defaultdict(set)
    for a in load('mufc_match_appearances.csv'):
        apps[a['match_id']].add(a['canonical_player_id'])
    for c in load('mufc_match_captains.csv'):
        if c['captain_player_id']:
            assert c['captain_player_id'] in apps[c['match_id']]

def test_match_category_controls_official_flag():
    for m in load('mufc_matches.csv'):
        assert m['match_category'] in ('official', 'expunged', 'void', 'abandoned', 'wartime', 'friendly', 'preseason')
        assert (m['counts_as_competitive'] == 'true') == (m['match_category'] == 'official'), m['match_id']
        if m['competition_code'].startswith(('WARTIME_', 'WAR_')):
            assert m['match_category'] == 'wartime'

@pytest.mark.skipif(not (D / 'mufc_wartime_scorers.csv').exists(), reason='wartime matches not built')
def test_wartime_scorers_reference_wartime_matches():
    cat = {m['match_id']: m['match_category'] for m in load('mufc_matches.csv')}
    for r in load('mufc_wartime_scorers.csv'):
        assert cat[r['match_id']] == 'wartime'
        assert (r['canonical_player_id'] != '') == r['canonical_player_id_status'].startswith('matched')
