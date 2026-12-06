"""Checks for the match-winning goal table and its scorer-string parser."""
import csv, pathlib, sys, pytest
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools' / 'winning_goals'))
import build  # noqa: E402

D = ROOT / 'data' / 'published'


def load(name):
    with open(D / name, encoding='utf-8') as f:
        return list(csv.DictReader(f))


@pytest.mark.parametrize('text,expected', [
    ("Jack Doughty 10', 56'", [('Jack Doughty', 10, 0), ('Jack Doughty', 56, 0)]),
    ("Ole Gunnar Solskjaer 90'+3", [('Ole Gunnar Solskjaer', 90, 3)]),
    ("Paul Scholes 90+1'", [('Paul Scholes', 90, 1)]),
    ("Billy Tout (pen) 45'", [('Billy Tout', 45, 0)]),
    ("Johnny Berry, 5', Colin Webster 57'", [('Johnny Berry', 5, 0), ('Colin Webster', 57, 0)]),
    ("Joe Jordan 12', 38' Sammy McIlroy 44'", [('Joe Jordan', 12, 0), ('Joe Jordan', 38, 0), ('Sammy McIlroy', 44, 0)]),
    ("Bob Donaldson ??', ??'", [('Bob Donaldson', None, 0), ('Bob Donaldson', None, 0)]),
    ("Jack Peddie, Alfred Schofield,", [('Jack Peddie', None, 0), ('Alfred Schofield', None, 0)]),
])
def test_parse(text, expected):
    goals, _ = build.parse_scorers(text)
    assert [(g['name'], g['minute'], g['added']) for g in goals] == expected


def test_flags():
    goals, _ = build.parse_scorers("*Wilson Greenwood 1' (o.g.), Harry Rowley 44' (pen) 79'")
    assert goals[0]['og'] and not goals[0]['pen']
    assert goals[1]['pen'] and not goals[2]['pen']


def test_order_rules():
    g, _ = build.parse_scorers("A 45'+2, B 46'")
    assert build.rank_candidates(g, 0)[0]['name'] == 'A'
    g, _ = build.parse_scorers("A ??', B 10'")
    assert {x['name'] for x in build.rank_candidates(g, 1)} == {'A', 'B'}
    g, _ = build.parse_scorers("A 44', B 44'")
    assert len(build.rank_candidates(g, 0)) == 2


@pytest.mark.skipif(not (D / 'mufc_match_winning_goals.csv').exists(), reason='not built')
def test_table():
    matches = {r['match_id']: r for r in load('mufc_matches.csv')}
    rows = load('mufc_match_winning_goals.csv')
    assert len({r['match_id'] for r in rows}) == len(rows)
    for r in rows:
        m = matches[r['match_id']]
        assert m['counts_as_competitive'] == 'true' and m['match_status'] == 'played'
        if r['winning_goal_type'] == 'penalty_shootout':
            assert m['result'] == 'draw' and m['decided_by'] == 'penalty_shootout'
            assert r['scorer_name'] and r['canonical_player_id'] and not r['winning_goal_minute']
            assert r['shootout_clinched_by'] in ('mufc_kick', 'opponent_failed_kick', 'unknown')
            continue
        assert m['result'] == 'win'
        assert int(r['winning_goal_number']) == int(m['opponent_goals']) + 1
        if r['winning_goal_status'] in ('determined', 'scorer_determined_minute_unknown'):
            assert r['scorer_name'] and r['scorer_type'] in ('player', 'own_goal')
            if r['scorer_type'] == 'own_goal':
                assert r['scorer_name'] == 'own goal' and not r['canonical_player_id']
        else:
            assert not r['scorer_name'] and not r['canonical_player_id']
        if r['winning_goal_status'] == 'determined':
            assert r['winning_goal_minute'].isdigit()


@pytest.mark.skipif(not (D / 'mufc_match_winning_goals.csv').exists(), reason='not built')
def test_known_winners():
    rows = {r['match_id']: r for r in load('mufc_match_winning_goals.csv')}
    final_1999 = rows['M04515']   # 1999 European Cup final v Bayern Munich
    assert final_1999['scorer_name'].startswith('Ole Gunnar') and final_1999['winning_goal_added_time'] == '3'
    moscow = rows['M05041']   # 2008 final: Giggs scored United's last kick, Anelka's save ended it
    assert moscow['winning_goal_type'] == 'penalty_shootout' and moscow['scorer_name'] == 'Ryan Giggs'
    assert moscow['shootout_clinched_by'] == 'opponent_failed_kick'


def test_shootout_parse():
    k = build.parse_shootout("MUFC win 5-4 in penalty shootout. Paul Ince (+), Denis Irwin (X Saved), "
                             "Bryan Robson (+). Arsenal: Nigel Winterburn (+), David Seaman (X Saved).")
    assert [n for n, _ in k['mufc']] == ['Paul Ince', 'Denis Irwin', 'Bryan Robson']
    k = build.parse_shootout("shootout. Arsenal: Martin Odegaard (+) - MUFC - Bruno Fernandes (+), Leny Yoro (+).")
    assert k['mufc'][0][0] == 'Bruno Fernandes' and len(k['opp']) == 1


def test_clincher():
    yes, no = ('a', True), ('b', False)
    assert build.shootout_clincher({'mufc': [yes] * 4, 'opp': [no, yes, no]}) == 'mufc_kick'
    assert build.shootout_clincher({'mufc': [yes] * 3, 'opp': [no, yes, no, no]}) == 'opponent_failed_kick'
    assert build.shootout_clincher({'mufc': [yes] * 3, 'opp': [no] * 3}) == 'unknown'
