"""Tests for ``src/schema/stats.py`` — the typed row models for the statistics datasets.

Authority: ``docs/DATA_DICTIONARY.md`` Part 2a (dataset 3, P-2a-1/2a-27),
Part 2b-1/2b-2 (dataset 2; P-2b-4 helper column, P-2b-5) and Part 2b-3
(breakdown dataset; composite key, required ``competition_rows_included``,
P-2b-7 six core metrics). Field names and declaration order follow the
dictionary tables exactly; metric column order comes from
``src.schema.metrics`` (the Part 2a family sub-pass order). Cross-metric
relations are never auto-corrected — they surface via ``consistency_flags()``.
The P-2a-27 total_red_cards sum is a hard error on dataset-3 rows and a
consistency flag on seasonal rows. All fixtures are synthetic — no real player
or competition data is used.
"""

import pytest
from pydantic import ValidationError

from src.schema.common import Precision, ValueStatus
from src.schema.metrics import METRIC_NAMES, all_metric_columns, blank_metric_columns, metric_columns
from src.schema.stats import (
    CompetitionCategory,
    CompetitionScope,
    CompetitionStats,
    SeasonalBreakdown,
    SeasonalStats,
)


# The six core metrics carried by breakdown rows (P-2b-7; dictionary line 531).
_CORE_METRICS = (
    "appearances", "starts", "substitute_appearances", "minutes", "goals", "assists",
)

def _base_row(literal: dict, **overrides) -> dict:
    """Literal key columns + blank metric triples, then test overrides (in order)."""
    data = dict(literal)
    data.update(blank_metric_columns())
    data.update(overrides)
    return data


_BASES = {
    CompetitionStats: lambda **overrides: _base_row(
        {"canonical_player_id": "P00001", "season_id": "2022-23",
         "competition_code": "FIXTURE_CUP"},
        **overrides,
    ),
    SeasonalStats: lambda **overrides: _base_row(
        {"canonical_player_id": "P00001", "season_id": "2022-23"},
        **overrides,
    ),
}


def _ds3_base(**overrides):
    """A fully valueless dataset-3 row; tests override fields as needed."""
    return _base_row(
        {"canonical_player_id": "P00001", "season_id": "2022-23",
         "competition_code": "FIXTURE_CUP"},
        **overrides,
    )


def _ds2_base(**overrides):
    """A fully valueless dataset-2 row (helper column omitted → None)."""
    return _base_row(
        {"canonical_player_id": "P00001", "season_id": "2022-23"},
        **overrides,
    )


def _ds13_base(**overrides):
    """A fully valueless breakdown row: composite key + six core metrics only."""
    data = {
        "canonical_player_id": "P00001",
        "season_id": "2022-23",
        "competition_scope": CompetitionScope.DOMESTIC,
        "competition_category": CompetitionCategory.LEAGUE,
        "competition_rows_included": 2,
    }
    for name in _CORE_METRICS:
        value_col, status_col, precision_col = metric_columns(name)
        data[value_col] = None
        data[status_col] = ValueStatus.UNKNOWN
        data[precision_col] = None
    data.update(overrides)
    return data


def _core_blank(status):
    """The six core-metric columns of a fully valueless breakdown row."""
    keep = {col for name in _CORE_METRICS for col in metric_columns(name)}
    return {k: v for k, v in blank_metric_columns(status).items() if k in keep}


# ---------------------------------------------------------------------------
# Field names and declaration order (dictionary column order)
# ---------------------------------------------------------------------------

def test_competition_stats_field_order():
    expected = (
        "canonical_player_id", "season_id", "competition_code",
    ) + tuple(all_metric_columns())
    assert tuple(CompetitionStats.model_fields) == expected


def test_seasonal_stats_field_order():
    # The P-2b-4 helper column sits between the key and the metric columns.
    expected = (
        "canonical_player_id", "season_id", "competition_rows_included",
    ) + tuple(all_metric_columns())
    assert tuple(SeasonalStats.model_fields) == expected


def test_seasonal_breakdown_field_order():
    core_cols = tuple(col for name in _CORE_METRICS for col in metric_columns(name))
    expected = (
        "canonical_player_id", "season_id", "competition_scope",
        "competition_category", "competition_rows_included",
    ) + core_cols
    assert tuple(SeasonalBreakdown.model_fields) == expected


# ---------------------------------------------------------------------------
# Fully valueless rows are valid on all three models (§2 states)
# ---------------------------------------------------------------------------

def test_blank_ds3_row_valid():
    row = CompetitionStats(**_ds3_base())
    assert row.appearances is None
    assert row.appearances_status is ValueStatus.UNKNOWN
    assert row.appearances_precision is None
    assert row.consistency_flags() == []


def test_blank_ds2_row_valid():
    row = SeasonalStats(**_ds2_base())
    assert row.competition_rows_included is None
    assert row.consistency_flags() == []


@pytest.mark.parametrize("state", ["unknown", "not_tracked", "not_applicable", "disputed"])
def test_fully_valueless_rows_all_states(state):
    blank = blank_metric_columns(state)
    ds3 = CompetitionStats(canonical_player_id="P00001", season_id="2022-23",
                           competition_code="FIXTURE_CUP", **blank)
    assert ds3.appearances_status.value == state
    assert ds3.consistency_flags() == []

    ds2 = SeasonalStats(canonical_player_id="P00001", season_id="2022-23", **blank)
    assert ds2.goals_status.value == state
    assert ds2.consistency_flags() == []


@pytest.mark.parametrize("state", ["unknown", "not_tracked", "not_applicable", "disputed"])
def test_fully_valueless_breakdown_rows(state):
    row = SeasonalBreakdown(**_ds13_base(**_core_blank(state)))
    assert row.appearances_status.value == state
    assert row.consistency_flags() == []


# ---------------------------------------------------------------------------
# Every <metric>_status is required on every row (Part 2a / P-2b tables)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("name", METRIC_NAMES)
@pytest.mark.parametrize("model, base_fn", [(CompetitionStats, _ds3_base), (SeasonalStats, _ds2_base)])
def test_missing_metric_status_rejected(model, base_fn, name):
    data = base_fn()
    del data[f"{name}_status"]
    with pytest.raises(ValidationError, match=f"{name}_status is required on every row"):
        model(**data)


@pytest.mark.parametrize("name", _CORE_METRICS)
def test_breakdown_missing_core_status_rejected(name):
    data = _ds13_base()
    del data[f"{name}_status"]
    with pytest.raises(ValidationError, match=f"{name}_status is required on every row"):
        SeasonalBreakdown(**data)


# ---------------------------------------------------------------------------
# §2 value-state rules through the row models (common.validate_metric wiring)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("value, match", [
    (True, "metric values must be integers; got boolean"),
    (5.0, "requires an integer value"),
    (-3, "observed values must be positive"),
])
def test_observed_value_rules(value, match):
    with pytest.raises(ValidationError, match=match):
        CompetitionStats(**_ds3_base(goals=value, goals_status="observed"))


def test_zero_requires_exact_integer_zero():
    with pytest.raises(ValidationError, match="stores exactly the integer 0"):
        CompetitionStats(**_ds3_base(goals=1, goals_status="zero"))


def test_zero_rejects_nonexact_precision():
    with pytest.raises(ValidationError, match="requires precision exact or absent"):
        CompetitionStats(**_ds3_base(goals=0, goals_status="zero", goals_precision="at_least"))


@pytest.mark.parametrize("state", ["unknown", "not_tracked", "not_applicable"])
def test_valueless_states_reject_values(state):
    with pytest.raises(ValidationError, match="stores NULL; got value 3"):
        CompetitionStats(**_ds3_base(goals=3, goals_status=state))


@pytest.mark.parametrize("state", ["unknown", "not_tracked", "not_applicable"])
def test_valueless_states_reject_precision(state):
    with pytest.raises(ValidationError, match="carries no precision"):
        CompetitionStats(**_ds3_base(goals_status=state, goals_precision="at_least"))


def test_disputed_without_value_rejects_precision():
    with pytest.raises(ValidationError, match="a disputed metric without a value carries no precision"):
        CompetitionStats(**_ds3_base(goals_status="disputed", goals_precision="exact"))


def test_calculated_rejects_negative_value():
    with pytest.raises(ValidationError, match="values must be non-negative when present"):
        CompetitionStats(**_ds3_base(goals=-1, goals_status="calculated"))


def test_breakdown_value_rules_apply_to_core_metrics():
    with pytest.raises(ValidationError, match="metric values must be integers; got boolean"):
        SeasonalBreakdown(**_ds13_base(goals=True, goals_status="observed"))


# ---------------------------------------------------------------------------
# Normalization: string statuses → enums, missing precision → exact (D-05)
# ---------------------------------------------------------------------------

def test_observed_string_status_and_missing_precision_normalized():
    row = CompetitionStats(**_ds3_base(goals=5, goals_status="observed"))
    assert row.goals == 5
    assert row.goals_status is ValueStatus.OBSERVED
    assert row.goals_precision is Precision.EXACT


def test_zero_normalizes_to_exact():
    row = SeasonalStats(**_ds2_base(goals=0, goals_status="zero"))
    assert (row.goals, row.goals_status, row.goals_precision) == (
        0, ValueStatus.ZERO, Precision.EXACT,
    )


def test_disputed_without_value_accepted_blank():
    row = CompetitionStats(**_ds3_base(goals_status="disputed"))
    assert row.goals is None
    assert row.goals_status is ValueStatus.DISPUTED
    assert row.goals_precision is None


def test_disputed_with_value_and_precision_accepted():
    row = CompetitionStats(**_ds3_base(
        goals=3, goals_status="disputed", goals_precision="at_least",
    ))
    assert (row.goals, row.goals_status, row.goals_precision) == (
        3, ValueStatus.DISPUTED, Precision.AT_LEAST,
    )


# ---------------------------------------------------------------------------
# P-2a-27: total_red_cards hard rule on dataset-3 rows
# ---------------------------------------------------------------------------

def test_p2a27_correct_sum_accepted():
    row = CompetitionStats(**_ds3_base(
        second_yellow_dismissals=1, second_yellow_dismissals_status="observed",
        straight_red_cards=0, straight_red_cards_status="zero",
        total_red_cards=1, total_red_cards_status="calculated",
    ))
    assert row.total_red_cards == 1


def test_p2a27_zero_plus_zero_accepted():
    # U-25: a calculated value may be 0 when all inputs were zero.
    row = CompetitionStats(**_ds3_base(
        second_yellow_dismissals=0, second_yellow_dismissals_status="zero",
        straight_red_cards=0, straight_red_cards_status="zero",
        total_red_cards=0, total_red_cards_status="calculated",
    ))
    assert row.total_red_cards == 0


@pytest.mark.parametrize("overrides", [
    # Both inputs unknown (the blank base) — no exact countable inputs.
    {"total_red_cards": 0, "total_red_cards_status": "calculated"},
    # One input carries non-exact precision.
    {
        "second_yellow_dismissals": 1, "second_yellow_dismissals_status": "observed",
        "second_yellow_dismissals_precision": "at_least",
        "straight_red_cards": 0, "straight_red_cards_status": "zero",
        "total_red_cards": 1, "total_red_cards_status": "calculated",
    },
    # One input is disputed — disputed inputs are excluded.
    {
        "second_yellow_dismissals": 1, "second_yellow_dismissals_status": "disputed",
        "straight_red_cards": 0, "straight_red_cards_status": "zero",
        "total_red_cards": 1, "total_red_cards_status": "calculated",
    },
])
def test_p2a27_rejects_nonexact_or_disputed_inputs(overrides):
    with pytest.raises(ValidationError, match="requires exact, non-disputed"):
        CompetitionStats(**_ds3_base(**overrides))


def test_p2a27_wrong_sum_rejected():
    with pytest.raises(ValidationError, match=r"must equal second_yellow_dismissals \+ straight_red_cards"):
        CompetitionStats(**_ds3_base(
            second_yellow_dismissals=1, second_yellow_dismissals_status="observed",
            straight_red_cards=2, straight_red_cards_status="observed",
            total_red_cards=5, total_red_cards_status="calculated",
        ))


def test_seasonal_wrong_sum_is_flag_not_error():
    # P-2b-5: on the derived dataset the same sum is a consistency flag.
    row = SeasonalStats(**_ds2_base(
        second_yellow_dismissals=1, second_yellow_dismissals_status="observed",
        straight_red_cards=2, straight_red_cards_status="observed",
        total_red_cards=5, total_red_cards_status="calculated",
    ))
    assert row.total_red_cards == 5
    assert row.consistency_flags() == [
        "second_yellow_dismissals + straight_red_cards = total_red_cards: 1 + 2 != 5"
    ]


# ---------------------------------------------------------------------------
# Cross-metric relations (dictionary line 512 / P-2b-5): flags only, never
# auto-corrected; evaluated only when every involved metric is countable
# (observed/zero/calculated) and exact. Zero counts as countable.
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("model", [CompetitionStats, SeasonalStats])
def test_appearances_sum_flag(model):
    row = model(**_BASES[model](
        starts=5, starts_status="observed",
        substitute_appearances=2, substitute_appearances_status="observed",
        appearances=6, appearances_status="observed",
    ))
    assert row.consistency_flags() == [
        "starts + substitute_appearances = appearances: 5 + 2 != 6"
    ]


@pytest.mark.parametrize("model", [CompetitionStats, SeasonalStats])
def test_zero_counts_as_countable_in_appearances(model):
    row = model(**_BASES[model](
        starts=0, starts_status="zero",
        substitute_appearances=1, substitute_appearances_status="observed",
        appearances=1, appearances_status="observed",
    ))
    assert row.consistency_flags() == []


@pytest.mark.parametrize("model", [CompetitionStats, SeasonalStats])
@pytest.mark.parametrize("sot, shots, expected", [
    (5, 3, "shots_on_target <= shots: 5 > 3"),
    (3, 3, None),
    (0, 2, None),  # zero state is countable; 0 <= 2 holds.
])
def test_shots_relation(model, sot, shots, expected):
    row = model(**_BASES[model](
        shots_on_target=sot,
        shots_on_target_status="zero" if sot == 0 else "observed",
        shots=shots, shots_status="observed",
    ))
    assert row.consistency_flags() == ([expected] if expected is not None else [])


@pytest.mark.parametrize("model", [CompetitionStats, SeasonalStats])
@pytest.mark.parametrize("scored, missed, taken, expected", [
    (2, 2, 3, "penalties_scored + penalties_missed <= penalties_taken: 2 + 2 > 3"),
    (1, 1, 2, None),
    (0, 0, 5, None),
])
def test_penalties_relation(model, scored, missed, taken, expected):
    row = model(**_BASES[model](
        penalties_scored=scored,
        penalties_scored_status="zero" if scored == 0 else "observed",
        penalties_missed=missed,
        penalties_missed_status="zero" if missed == 0 else "observed",
        penalties_taken=taken, penalties_taken_status="observed",
    ))
    assert row.consistency_flags() == ([expected] if expected is not None else [])


@pytest.mark.parametrize("model", [CompetitionStats, SeasonalStats])
@pytest.mark.parametrize("goals_, scored, expected", [
    (1, 2, "goals >= penalties_scored: 1 < 2"),
    (2, 2, None),
    (0, 0, None),
])
def test_goals_penalties_relation(model, goals_, scored, expected):
    row = model(**_BASES[model](
        goals=goals_, goals_status="zero" if goals_ == 0 else "observed",
        penalties_scored=scored,
        penalties_scored_status="zero" if scored == 0 else "observed",
    ))
    assert row.consistency_flags() == ([expected] if expected is not None else [])


@pytest.mark.parametrize("model", [CompetitionStats, SeasonalStats])
def test_red_cards_sum_flag(model):
    # total status 'observed' (not 'calculated') so this surfaces as a flag,
    # not via the P-2a-27 hard rule.
    row = model(**_BASES[model](
        second_yellow_dismissals=1, second_yellow_dismissals_status="observed",
        straight_red_cards=0, straight_red_cards_status="zero",
        total_red_cards=3, total_red_cards_status="observed",
    ))
    assert row.consistency_flags() == [
        "second_yellow_dismissals + straight_red_cards = total_red_cards: 1 + 0 != 3"
    ]


@pytest.mark.parametrize("model", [CompetitionStats, SeasonalStats])
def test_red_cards_sum_skipped_when_input_unknown(model):
    # second_yellow_dismissals unknown (blank base) — never treated as zero.
    row = model(**_BASES[model](
        straight_red_cards=1, straight_red_cards_status="observed",
        total_red_cards=4, total_red_cards_status="observed",
    ))
    assert row.consistency_flags() == []


@pytest.mark.parametrize("model", [CompetitionStats, SeasonalStats])
def test_red_cards_sum_skipped_when_input_not_exact(model):
    row = model(**_BASES[model](
        second_yellow_dismissals=1, second_yellow_dismissals_status="observed",
        second_yellow_dismissals_precision="at_least",
        straight_red_cards=0, straight_red_cards_status="zero",
        total_red_cards=9, total_red_cards_status="observed",
    ))
    assert row.consistency_flags() == []


# ---------------------------------------------------------------------------
# SeasonalBreakdown (dataset 13; Part 2b-3): composite key enums, required
# competition_rows_included >= 1, six core metrics only, appearances check.
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("scope", ["domestic", "european", "international"])
@pytest.mark.parametrize("category", ["league", "cup", "preseason_trophy", "other"])
def test_breakdown_key_tokens_accepted(scope, category):
    row = SeasonalBreakdown(**_ds13_base(competition_scope=scope, competition_category=category))
    assert isinstance(row.competition_scope, CompetitionScope)
    assert row.competition_scope.value == scope
    assert isinstance(row.competition_category, CompetitionCategory)
    assert row.competition_category.value == category


def test_breakdown_rejects_capitalized_scope():
    with pytest.raises(ValidationError) as excinfo:
        SeasonalBreakdown(**_ds13_base(competition_scope="Domestic"))
    assert any(err["loc"] == ("competition_scope",) for err in excinfo.value.errors())


def test_breakdown_rejects_unknown_category_token():
    with pytest.raises(ValidationError) as excinfo:
        SeasonalBreakdown(**_ds13_base(competition_category="barn"))
    assert any(err["loc"] == ("competition_category",) for err in excinfo.value.errors())


@pytest.mark.parametrize("value", [0, -1])
def test_breakdown_rows_included_minimum_one(value):
    with pytest.raises(ValidationError, match="competition_rows_included must be >= 1"):
        SeasonalBreakdown(**_ds13_base(competition_rows_included=value))


def test_breakdown_rows_included_missing():
    data = _ds13_base()
    del data["competition_rows_included"]
    with pytest.raises(ValidationError) as excinfo:
        SeasonalBreakdown(**data)
    assert any(err["loc"] == ("competition_rows_included",) for err in excinfo.value.errors())


def test_breakdown_rows_included_one_accepted():
    row = SeasonalBreakdown(**_ds13_base(competition_rows_included=1))
    assert row.competition_rows_included == 1


def test_breakdown_rejects_noncore_metric_columns():
    with pytest.raises(ValidationError) as excinfo:
        SeasonalBreakdown(**_ds13_base(saves=5, saves_status="observed"))
    assert any(err["loc"] == ("saves",) for err in excinfo.value.errors())


def test_breakdown_appearances_flag():
    row = SeasonalBreakdown(**_ds13_base(
        starts=5, starts_status="observed",
        substitute_appearances=2, substitute_appearances_status="observed",
        appearances=6, appearances_status="observed",
    ))
    assert row.consistency_flags() == [
        "starts + substitute_appearances = appearances: 5 + 2 != 6"
    ]


def test_breakdown_consistent_row_no_flags():
    row = SeasonalBreakdown(**_ds13_base(
        starts=1, starts_status="observed",
        substitute_appearances=0, substitute_appearances_status="zero",
        appearances=1, appearances_status="observed",
    ))
    assert row.consistency_flags() == []


# ---------------------------------------------------------------------------
# Dataset-2 helper column competition_rows_included (P-2b-4): optional, >= 0.
# Note: pydantic's lax int coercion runs before the field validator, so a
# numeric string is coerced rather than rejected; that behavior is pinned
# below instead of asserting bool rejection.
# ---------------------------------------------------------------------------

def test_ds2_rows_included_zero_accepted():
    # 0 is valid on dataset 2 (unlike the breakdown's >= 1 minimum).
    row = SeasonalStats(**_ds2_base(competition_rows_included=0))
    assert row.competition_rows_included == 0


def test_ds2_rows_included_negative_rejected():
    with pytest.raises(ValidationError, match="competition_rows_included must be >= 0"):
        SeasonalStats(**_ds2_base(competition_rows_included=-1))


def test_ds2_rows_included_fractional_rejected():
    with pytest.raises(ValidationError) as excinfo:
        SeasonalStats(**_ds2_base(competition_rows_included=1.5))
    assert any(err["loc"] == ("competition_rows_included",) for err in excinfo.value.errors())


def test_ds2_rows_included_string_coerced():
    row = SeasonalStats(**_ds2_base(competition_rows_included="2"))
    assert row.competition_rows_included == 2


def test_breakdown_rows_included_string_coerced():
    row = SeasonalBreakdown(**_ds13_base(competition_rows_included="3"))
    assert row.competition_rows_included == 3


# ---------------------------------------------------------------------------
# Key validation, extra columns, frozen rows (all three models)
# ---------------------------------------------------------------------------

_ALL_MODELS = {
    CompetitionStats: _ds3_base,
    SeasonalStats: _ds2_base,
    SeasonalBreakdown: _ds13_base,
}


@pytest.mark.parametrize("model", list(_ALL_MODELS))
@pytest.mark.parametrize("bad_id", ["X00001", "P123456", "p00001"])
def test_bad_player_id_rejected(model, bad_id):
    with pytest.raises(ValidationError, match="invalid canonical_player_id"):
        model(**_ALL_MODELS[model](canonical_player_id=bad_id))


@pytest.mark.parametrize("model", list(_ALL_MODELS))
@pytest.mark.parametrize("bad_season", ["2022-24", "22-23", "2022"])
def test_bad_season_rejected(model, bad_season):
    with pytest.raises(ValidationError, match="invalid season_id"):
        model(**_ALL_MODELS[model](season_id=bad_season))


@pytest.mark.parametrize("bad_code", ["lowercase", "1ABC", "A!B"])
def test_bad_competition_code_rejected(bad_code):
    with pytest.raises(ValidationError, match="invalid competition_code"):
        CompetitionStats(**_ds3_base(competition_code=bad_code))


@pytest.mark.parametrize("model", list(_ALL_MODELS))
def test_extra_column_rejected(model):
    with pytest.raises(ValidationError) as excinfo:
        model(**_ALL_MODELS[model](invented_column="x"))
    assert any(err["loc"] == ("invented_column",) for err in excinfo.value.errors())


@pytest.mark.parametrize("model", list(_ALL_MODELS))
def test_frozen_assignment_raises(model):
    row = model(**_ALL_MODELS[model]())
    with pytest.raises(ValidationError):
        row.appearances = 99
