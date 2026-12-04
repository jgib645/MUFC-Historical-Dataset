"""Tests for ``src/schema/metrics.py`` — the registry of the 27 club metrics.

Authority: ``docs/DATA_DICTIONARY.md`` Part 2a-3 (the six family headings and
their per-metric tables) and §2 (valueless states). Metric names, family
membership, metric order within a family, and the sibling-column spellings
must equal the dictionary's backticked column names exactly. All fixtures are
synthetic — no real player or competition data is used.
"""

import pytest

from src.schema.common import ValueStatus
from src.schema.metrics import (
    METRIC_FAMILIES,
    METRIC_NAMES,
    all_metric_columns,
    blank_metric_columns,
    metric_columns,
)


# The registry pinned to the Part 2a-3 dataset tables. Family keys are the
# snake_case form of the Part 2a-3 headings; order follows the dataset-3 tables.
_EXPECTED_FAMILIES = {
    "playing_time": (
        "appearances", "starts", "substitute_appearances", "minutes",
    ),
    "attacking_core": (
        "goals", "assists", "winning_goals", "shots", "shots_on_target",
        "chances_created",
    ),
    "penalties_own_goals_key_passes": (
        "penalties_taken", "penalties_scored", "penalties_missed",
        "own_goals", "key_passes",
    ),
    "defensive": (
        "tackles", "interceptions", "clearances", "blocks",
    ),
    "goalkeeping": (
        "saves", "clean_sheets", "goals_conceded", "penalties_saved",
    ),
    "disciplinary": (
        "yellow_cards", "second_yellow_dismissals", "straight_red_cards",
        "total_red_cards",
    ),
}


# ---------------------------------------------------------------------------
# Registry shape: families, names, order
# ---------------------------------------------------------------------------

def test_families_match_dictionary_tables():
    assert METRIC_FAMILIES == _EXPECTED_FAMILIES


def test_family_order_matches_dataset_table_order():
    assert tuple(METRIC_FAMILIES) == (
        "playing_time",
        "attacking_core",
        "penalties_own_goals_key_passes",
        "defensive",
        "goalkeeping",
        "disciplinary",
    )


def test_metric_names_unique_and_complete():
    assert len(METRIC_NAMES) == 27
    assert len(set(METRIC_NAMES)) == 27
    expected = {name for family in _EXPECTED_FAMILIES.values() for name in family}
    assert set(METRIC_NAMES) == expected


# ---------------------------------------------------------------------------
# Sibling columns (<metric>, <metric>_status, <metric>_precision)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("name", METRIC_NAMES)
def test_metric_columns_triple_shape(name):
    assert metric_columns(name) == (name, f"{name}_status", f"{name}_precision")


def test_all_metric_columns_81_unique_in_order():
    cols = all_metric_columns()
    assert len(cols) == 81
    assert len(set(cols)) == 81
    assert cols[:3] == ("appearances", "appearances_status", "appearances_precision")
    assert cols[-3:] == ("total_red_cards", "total_red_cards_status",
                         "total_red_cards_precision")


def test_metric_columns_unknown_name_raises():
    with pytest.raises(ValueError, match="unknown metric 'invented'"):
        metric_columns("invented")


# ---------------------------------------------------------------------------
# blank_metric_columns: fully valueless rows (§2)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("status", ["unknown", "not_tracked", "not_applicable", "disputed"])
def test_blank_metric_columns_valueless_states(status):
    data = blank_metric_columns(status)
    assert set(data) == set(all_metric_columns())
    for name in METRIC_NAMES:
        assert data[name] is None
        assert data[f"{name}_precision"] is None
        assert data[f"{name}_status"].value == status


def test_blank_metric_columns_accepts_enum_input():
    data = blank_metric_columns(ValueStatus.NOT_TRACKED)
    assert data["goals_status"] is ValueStatus.NOT_TRACKED


@pytest.mark.parametrize("status", ["observed", "zero", "calculated"])
def test_blank_metric_columns_rejects_value_states(status):
    with pytest.raises(ValueError, match="stores NULL"):
        blank_metric_columns(status)


def test_blank_metric_columns_rejects_unknown_status_string():
    with pytest.raises(ValueError, match="unknown value status 'bogus'"):
        blank_metric_columns("bogus")
