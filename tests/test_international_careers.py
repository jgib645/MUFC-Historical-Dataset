"""Tests for ``src/schema/international_careers.py`` — the dataset 7 row model.

Authority: ``docs/DATA_DICTIONARY.md`` Part 3 §3-1 (dataset 7,
``international_careers.csv``, decisions P-3-1 to P-3-5) with Part 1 conventions
(value states §2, D-03/D-05; identifiers §1). One row per player × nation over the
whole senior career; key ``(canonical_player_id, nation_code)``, FK → dataset 1.
``caps`` is the appearances metric — there is no ``appearances`` field, and
``chances_created``, ``key_passes``, ``own_goals`` are not in this dataset (P-3-4).
Every ``<metric>_status`` is required; unknown never becomes zero (P-3-5); a missing
precision on a present value normalizes to exact (D-05). The P-2b-5 cross-checks and
the ``tournament_appearances <= caps`` subset rule surface via
``consistency_flags()`` — flags only, never auto-corrected; non-calculated totals
keep that flag-only mismatch treatment. A stored ``total_red_cards`` with status
``calculated`` must instead equal the sum of exact, non-disputed
``second_yellow_dismissals`` + ``straight_red_cards`` (P-3-17; dataset 3's P-2a-27
pattern) or it is a validation error at row validation. All fixtures are synthetic —
no real player or nation data is used.
"""

import pytest
from pydantic import ValidationError

from src.schema.common import Precision, ValueStatus
from src.schema.international_careers import InternationalCareer


# The 25 metrics of dataset 7 in dictionary column order (Part 3 §3-1).
_METRICS = (
    "caps",
    "starts",
    "substitute_appearances",
    "minutes",
    "tournament_appearances",
    "goals",
    "assists",
    "winning_goals",
    "shots",
    "shots_on_target",
    "penalties_taken",
    "penalties_scored",
    "penalties_missed",
    "tackles",
    "interceptions",
    "clearances",
    "blocks",
    "saves",
    "clean_sheets",
    "goals_conceded",
    "penalties_saved",
    "yellow_cards",
    "second_yellow_dismissals",
    "straight_red_cards",
    "total_red_cards",
)


def _blank(status: ValueStatus = ValueStatus.UNKNOWN) -> dict:
    """All 25 metric triples of a fully valueless row."""
    data: dict = {}
    for name in _METRICS:
        data[name] = None
        data[f"{name}_status"] = status
        data[f"{name}_precision"] = None
    return data


def _base(**overrides) -> dict:
    """Literal key columns + blank metric triples, then test overrides (in order)."""
    data = {"canonical_player_id": "P00001", "nation_code": "ENG"}
    data.update(_blank())
    data.update(overrides)
    return data


def _row(**overrides) -> InternationalCareer:
    """A valid fully valueless row, with the test overrides applied."""
    return InternationalCareer.model_validate(_base(**overrides))


# ---------------------------------------------------------------------------
# Field names and declaration order (dictionary column order)
# ---------------------------------------------------------------------------

def test_field_order():
    expected = ("canonical_player_id", "nation_code") + tuple(
        col for name in _METRICS for col in (name, f"{name}_status", f"{name}_precision")
    )
    assert tuple(InternationalCareer.model_fields) == expected


# ---------------------------------------------------------------------------
# Value states and normalization (Part 1 §2; D-03/D-05; P-3-5)
# ---------------------------------------------------------------------------

def test_valueless_row_stores_null_and_unknown():
    row = _row()
    for name in ("caps", "tournament_appearances", "total_red_cards"):
        assert getattr(row, name) is None
        assert getattr(row, f"{name}_status") is ValueStatus.UNKNOWN
        assert getattr(row, f"{name}_precision") is None


def test_observed_value_missing_precision_normalizes_to_exact():
    row = _row(caps=12, caps_status="observed")
    assert (row.caps, row.caps_status, row.caps_precision) == (
        12,
        ValueStatus.OBSERVED,
        Precision.EXACT,
    )


def test_zero_state_stores_exactly_zero():
    row = _row(caps=0, caps_status="zero")
    assert (row.caps, row.caps_status, row.caps_precision) == (
        0,
        ValueStatus.ZERO,
        Precision.EXACT,
    )


@pytest.mark.parametrize("value", [5, -3])
def test_non_zero_value_rejected_under_zero_state(value):
    with pytest.raises(ValidationError):
        _row(caps=value, caps_status="zero")


def test_bare_zero_rejected_under_observed():
    # A bare 0 is the 'zero' state, never an observed value (Part 1 §2).
    with pytest.raises(ValidationError):
        _row(caps=0, caps_status="observed")


@pytest.mark.parametrize("status", ["unknown", "not_tracked", "not_applicable"])
def test_valueless_states_store_null_only(status):
    # Unknown never becomes zero: a present value is rejected outright.
    with pytest.raises(ValidationError):
        _row(caps=7, caps_status=status)


@pytest.mark.parametrize("raw", [True, 12.5])
def test_non_integer_metric_values_rejected(raw):
    with pytest.raises(ValidationError):
        _row(caps=raw, caps_status="observed")


def test_disputed_without_value_stores_null():
    row = _row(caps_status="disputed")
    assert (row.caps, row.caps_status, row.caps_precision) == (None, ValueStatus.DISPUTED, None)


def test_disputed_with_value_keeps_documented_number():
    row = _row(caps=97, caps_status="disputed")
    assert (row.caps, row.caps_status, row.caps_precision) == (
        97,
        ValueStatus.DISPUTED,
        Precision.EXACT,
    )


# ---------------------------------------------------------------------------
# Row-level rules: required statuses, key validation, no extra fields
# ---------------------------------------------------------------------------

def test_missing_metric_statuses_are_required():
    data = _base()
    del data["caps_status"]
    del data["total_red_cards_status"]
    with pytest.raises(ValidationError) as excinfo:
        InternationalCareer.model_validate(data)
    assert "caps_status is required on every row" in str(excinfo.value)
    assert "total_red_cards_status is required on every row" in str(excinfo.value)


@pytest.mark.parametrize("player_id", ["X00001", "P123", "P1234", 12345])
def test_invalid_player_id_rejected(player_id):
    with pytest.raises(ValidationError):
        _row(canonical_player_id=player_id)


@pytest.mark.parametrize("nation_code", ["ENG LAND", "", None])
def test_invalid_nation_code_rejected(nation_code):
    data = _base()
    if nation_code is None:
        del data["nation_code"]
    else:
        data["nation_code"] = nation_code
    with pytest.raises(ValidationError):
        InternationalCareer.model_validate(data)


@pytest.mark.parametrize("extra", ["appearances", "chances_created", "key_passes", "own_goals"])
def test_fields_outside_dataset_7_rejected_as_extras(extra):
    # P-3-4: the 20 §2.4 metrics plus the five playing-time metrics only; there is
    # no field named 'appearances', and extra="forbid" keeps the row closed.
    with pytest.raises(ValidationError):
        _row(**{extra: None, f"{extra}_status": "unknown"})


# ---------------------------------------------------------------------------
# P-3-17 / P-2a-27 hard rule: a stored calculated total_red_cards
# (validation errors at row validation)
# ---------------------------------------------------------------------------

def test_p3_17_correct_sum_accepted():
    # Exact, non-disputed inputs summing to the stored calculated total pass.
    row = _row(
        second_yellow_dismissals=1, second_yellow_dismissals_status="observed",
        straight_red_cards=2, straight_red_cards_status="observed",
        total_red_cards=3, total_red_cards_status="calculated",
    )
    assert (row.total_red_cards, row.total_red_cards_status) == (3, ValueStatus.CALCULATED)


def test_p3_17_zero_plus_observed_accepted():
    # A zero input in the 'zero' state is exact and countable: 0 + n = n.
    row = _row(
        second_yellow_dismissals=0, second_yellow_dismissals_status="zero",
        straight_red_cards=2, straight_red_cards_status="observed",
        total_red_cards=2, total_red_cards_status="calculated",
    )
    assert (row.total_red_cards, row.total_red_cards_status) == (2, ValueStatus.CALCULATED)


def test_p3_17_zero_plus_zero_accepted():
    # Calculated zero stays valid when both supporting inputs are exact zeros.
    row = _row(
        second_yellow_dismissals=0, second_yellow_dismissals_status="zero",
        straight_red_cards=0, straight_red_cards_status="zero",
        total_red_cards=0, total_red_cards_status="calculated",
    )
    assert (row.total_red_cards, row.total_red_cards_status) == (0, ValueStatus.CALCULATED)


@pytest.mark.parametrize("bad_input", ["second_yellow_dismissals", "straight_red_cards"])
@pytest.mark.parametrize("status", ["unknown", "not_tracked", "not_applicable"])
def test_p3_17_rejected_when_input_valueless(bad_input, status):
    # Missing / unknown / not_tracked / not_applicable inputs cannot support a
    # calculated total (P-2a-27; P-3-17).
    data = _base(
        second_yellow_dismissals=1, second_yellow_dismissals_status="observed",
        straight_red_cards=2, straight_red_cards_status="observed",
        total_red_cards=3, total_red_cards_status="calculated",
    )
    data[bad_input] = None
    data[f"{bad_input}_status"] = status
    with pytest.raises(ValidationError, match="requires exact, non-disputed"):
        InternationalCareer.model_validate(data)


@pytest.mark.parametrize("bad_input", ["second_yellow_dismissals", "straight_red_cards"])
@pytest.mark.parametrize("precision", ["at_least", "partial"])
def test_p3_17_rejected_when_input_not_exact(bad_input, precision):
    # Non-exact inputs cannot support a calculated total (P-2a-27; P-3-17).
    data = _base(
        second_yellow_dismissals=1, second_yellow_dismissals_status="observed",
        straight_red_cards=2, straight_red_cards_status="observed",
        total_red_cards=3, total_red_cards_status="calculated",
    )
    data[f"{bad_input}_precision"] = precision
    with pytest.raises(ValidationError, match="requires exact, non-disputed"):
        InternationalCareer.model_validate(data)


@pytest.mark.parametrize("bad_input", ["second_yellow_dismissals", "straight_red_cards"])
def test_p3_17_rejected_when_input_disputed(bad_input):
    # Disputed inputs make any derived figure non-authoritative (P-2a-27; P-3-17).
    # The documented value is kept, but the calculated total is still rejected.
    data = _base(
        second_yellow_dismissals=1, second_yellow_dismissals_status="observed",
        straight_red_cards=2, straight_red_cards_status="observed",
        total_red_cards=3, total_red_cards_status="calculated",
    )
    data[f"{bad_input}_status"] = "disputed"
    with pytest.raises(ValidationError, match="requires exact, non-disputed"):
        InternationalCareer.model_validate(data)


def test_p3_17_wrong_sum_rejected():
    # Exact, non-disputed inputs whose sum differs from the stored total.
    data = _base(
        second_yellow_dismissals=1, second_yellow_dismissals_status="observed",
        straight_red_cards=2, straight_red_cards_status="observed",
        total_red_cards=4, total_red_cards_status="calculated",
    )
    with pytest.raises(
        ValidationError, match=r"must equal second_yellow_dismissals \+ straight_red_cards"
    ):
        InternationalCareer.model_validate(data)


def test_p3_17_calculated_zero_rejected_when_inputs_unknown():
    # Replaces the old U-25 allowance: a calculated zero without exact, non-disputed
    # inputs is rejected (P-3-17), never silently accepted.
    data = _base(total_red_cards=0, total_red_cards_status="calculated")
    with pytest.raises(ValidationError, match="requires exact, non-disputed"):
        InternationalCareer.model_validate(data)


def test_p3_17_no_values_are_auto_corrected():
    # A wrong calculated sum is a validation error; no input or stored value is
    # ever rewritten to make the row pass (P-3-17).
    data = _base(
        second_yellow_dismissals=1, second_yellow_dismissals_status="observed",
        straight_red_cards=2, straight_red_cards_status="observed",
        total_red_cards=4, total_red_cards_status="calculated",
    )
    with pytest.raises(ValidationError):
        InternationalCareer.model_validate(data)


# ---------------------------------------------------------------------------
# Consistency flags (P-2b-5 applied to dataset 7; P-3-3) — flags only
# ---------------------------------------------------------------------------

def test_valueless_row_has_no_flags():
    assert _row().consistency_flags() == []


def test_flag_starts_plus_substitutes_equals_caps():
    row = _row(caps=50, caps_status="observed",
               starts=30, starts_status="observed",
               substitute_appearances=21, substitute_appearances_status="observed")
    assert (
        "starts + substitute_appearances = caps: 30 + 21 != 50"
        in row.consistency_flags()
    )


def test_starts_plus_substitutes_consistent_has_no_flag():
    row = _row(caps=50, caps_status="observed",
               starts=30, starts_status="observed",
               substitute_appearances=20, substitute_appearances_status="observed")
    assert row.consistency_flags() == []


def test_flag_shots_on_target_at_most_shots():
    row = _row(shots_on_target=8, shots_on_target_status="observed",
               shots=7, shots_status="observed")
    assert "shots_on_target <= shots: 8 > 7" in row.consistency_flags()


def test_penalties_sum_at_most_taken():
    violating = _row(
        penalties_scored=3, penalties_scored_status="observed",
        penalties_missed=4, penalties_missed_status="observed",
        penalties_taken=6, penalties_taken_status="observed",
    )
    assert (
        "penalties_scored + penalties_missed <= penalties_taken: 3 + 4 > 6"
        in violating.consistency_flags()
    )
    ok = _row(
        penalties_scored=3, penalties_scored_status="observed",
        penalties_missed=2, penalties_missed_status="observed",
        penalties_taken=5, penalties_taken_status="observed",
    )
    assert ok.consistency_flags() == []


def test_flag_goals_at_least_penalties_scored():
    row = _row(goals=2, goals_status="observed",
               penalties_scored=3, penalties_scored_status="observed")
    assert "goals >= penalties_scored: 2 < 3" in row.consistency_flags()


def test_total_red_sum_is_a_check_not_an_error():
    # Non-calculated totals keep flag-only treatment on dataset 7; only a stored
    # 'calculated' total escalates to the P-3-17 / P-2a-27 validation error.
    row = _row(
        second_yellow_dismissals=1, second_yellow_dismissals_status="observed",
        straight_red_cards=2, straight_red_cards_status="observed",
        total_red_cards=4, total_red_cards_status="observed",
    )
    assert (
        "second_yellow_dismissals + straight_red_cards = total_red_cards: 1 + 2 != 4"
        in row.consistency_flags()
    )


def test_total_red_sum_consistent_has_no_flag():
    row = _row(
        second_yellow_dismissals=1, second_yellow_dismissals_status="observed",
        straight_red_cards=2, straight_red_cards_status="observed",
        total_red_cards=3, total_red_cards_status="observed",
    )
    assert row.consistency_flags() == []


def test_flag_tournament_appearances_at_most_caps():
    row = _row(tournament_appearances=51, tournament_appearances_status="observed",
               caps=50, caps_status="observed")
    assert "tournament_appearances <= caps: 51 > 50" in row.consistency_flags()


def test_tournament_appearances_equal_caps_has_no_flag():
    row = _row(tournament_appearances=50, tournament_appearances_status="observed",
               caps=50, caps_status="observed")
    assert row.consistency_flags() == []


@pytest.mark.parametrize("caps_overrides", [
    {"caps": None, "caps_status": "unknown"},                      # unknown input: skipped, never zero
    {"caps": 51, "caps_status": "observed", "caps_precision": "at_least"},  # non-exact: skipped
])
def test_flags_skipped_when_inputs_not_countable_and_exact(caps_overrides):
    row = _row(starts=30, starts_status="observed",
               substitute_appearances=21, substitute_appearances_status="observed",
               **caps_overrides)
    assert row.consistency_flags() == []


def test_flag_skipped_when_input_is_disputed():
    # Disputed inputs make any derived figure non-authoritative: the relation is
    # skipped rather than flagged or corrected.
    row = _row(
        second_yellow_dismissals=1, second_yellow_dismissals_status="disputed",
        straight_red_cards=2, straight_red_cards_status="observed",
        total_red_cards=3, total_red_cards_status="observed",
    )
    assert row.consistency_flags() == []


def test_red_card_sum_flag_skipped_when_inputs_not_exact():
    # Non-exact inputs suppress the ordinary sum flag (existing P-2b-5 behavior);
    # only a stored 'calculated' total escalates to the P-3-17 validation error.
    row = _row(
        second_yellow_dismissals=1, second_yellow_dismissals_status="observed",
        second_yellow_dismissals_precision="at_least",
        straight_red_cards=2, straight_red_cards_status="observed",
        total_red_cards=4, total_red_cards_status="observed",
    )
    assert row.consistency_flags() == []
