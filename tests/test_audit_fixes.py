"""Checks for the analyst-audit fixes: every code and season used is defined; stoppage-time goals counted once."""
import csv, pathlib, pytest
D = pathlib.Path(__file__).resolve().parents[1] / 'data' / 'published'

def load(name):
    with open(D / name, encoding='utf-8') as f:
        return list(csv.DictReader(f))

def test_codes_and_seasons_defined():
    comps = {r['competition_code'] for r in load('competitions.csv')}
    seasons = {r['season_id'] for r in load('mufc_seasons.csv')}
    assert {'FOOTBALL_ALLIANCE', 'THE_COMBINATION', 'MANCHESTER_SENIOR_CUP', 'FRIENDLY'} <= comps
    assert {r['season_id'] for r in load('mufc_seasonal_captaincy.csv')} <= seasons
    assert {'1880-81', '1883-84', '1888-89', '1942-43', '1943-44'} <= seasons

def test_1999_final_goals():
    players = {r['canonical_player_id']: r['display_name'] for r in load('mufc_players.csv')}
    finals = [r for r in load('mufc_finals.csv') if r['final_match_date'] == '1999-05-26' and r['goals_in_final'] not in ('', '0')]
    assert sorted((players[r['canonical_player_id']], r['goals_in_final']) for r in finals) == \
        [('Ole-Gunnar Solskjær', '1'), ('Teddy Sheringham', '1')]
