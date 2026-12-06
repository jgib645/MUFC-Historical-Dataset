"""Checks for the wartime-only player records (tools/wartime_players/build.py, 2026-12-06)."""
import csv
from pathlib import Path

import pytest

D = Path(__file__).resolve().parents[1] / 'data' / 'published'
pytestmark = pytest.mark.skipif(not (D / 'mufc_wartime_players.csv').exists(), reason='wartime players not built')


def load(name):
    with open(D / name, encoding='utf-8') as f:
        return list(csv.DictReader(f))


def test_original_player_ids_unchanged_and_official():
    players = load('mufc_players.csv')
    ids = [p['canonical_player_id'] for p in players]
    assert ids == sorted(ids) and len(ids) == len(set(ids))
    for p in players:
        if int(p['canonical_player_id'][1:]) <= 988:
            assert p['player_scope'] == 'official', p['canonical_player_id']


def test_wartime_records_have_no_official_career():
    players = {p['canonical_player_id']: p for p in load('mufc_players.csv')}
    wartime = load('mufc_wartime_players.csv')
    assert {p for p, r in players.items() if r['player_scope'] == 'wartime_only'} == {w['canonical_player_id'] for w in wartime}
    for w in wartime:
        p = players[w['canonical_player_id']]
        assert p['player_record_status'] == 'candidate'
        assert p['mufc_first_season'] == '' and p['mufc_first_season_status'] == 'not_applicable'
        assert p['mufc_debut_date'] == '' and p['mufc_debut_date_status'] == 'not_applicable'
        assert (p['identity_verification_status'] == 'pending_review') == (w['identification_status'] != 'identified')
        assert (w['needs_review'] == 'true') == (w['identification_status'] != 'identified')


def test_wartime_records_never_appear_in_official_tables():
    wartime = {w['canonical_player_id'] for w in load('mufc_wartime_players.csv')}
    for name in ('mufc_match_appearances.csv', 'mufc_seasonal_stats.csv', 'mufc_competition_stats.csv'):
        assert not wartime & {r['canonical_player_id'] for r in load(name)}, name


def test_scorer_links_point_to_real_players():
    players = {p['canonical_player_id']: p for p in load('mufc_players.csv')}
    for s in load('mufc_wartime_scorers.csv'):
        if s['canonical_player_id']:
            assert s['canonical_player_id'] in players
            scope = players[s['canonical_player_id']]['player_scope']
            assert (scope == 'wartime_only') == s['canonical_player_id_status'].startswith('matched_wartime_record')
        if s['candidate_player_id']:
            assert s['canonical_player_id'] == '' and s['canonical_player_id_status'] == 'uncertain'
            assert s['candidate_player_id'] in players


def test_recorded_goals_add_up():
    scorers = load('mufc_wartime_scorers.csv')
    for w in load('mufc_wartime_players.csv'):
        goals = sum(int(s['goals']) for s in scorers if s['canonical_player_id'] == w['canonical_player_id'])
        assert goals == int(w['recorded_goals']), w['canonical_player_id']
