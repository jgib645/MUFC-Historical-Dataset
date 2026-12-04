"""Tests for ``src/schema/titles.py`` — the typed row models for the finals and
honors datasets.

Authority: ``docs/DATA_DICTIONARY.md`` Part 2c (dataset 4, P-2c-6 to P-2c-9;
dataset 5, P-2c-1 to P-2c-5), all OWNER-APPROVED 2026-10-29. Field names and
declaration order follow the dictionary tables exactly (Part 2c-1 for
``mufc_honors.csv``, Part 2c-2 for ``mufc_finals.csv``). Value-state pairs use
the uniform pair rule via ``common.validate_value_state``; the
``goals_in_final`` / ``assists_in_final`` triples normalize through
``common.validate_metric`` (§2, D-05). The ``final_match_marker`` vocabulary is
the fixed single-match/leg markers plus ordinal ``replay_N`` (positive N, no
leading zeros) — the dictionary fixes only "ordinal", so the exact token shape
is an implementation choice recorded here. Cross-dataset rules (FK checks,
season validity range P-2a-4, key uniqueness P-2c-2/P-2c-7, and the P-2c-9
honors↔finals consistency rule) are out of scope for a single-row model and
are not tested here. All fixtures are synthetic — no real player or
competition data is used.
"""

import pytest
from pydantic import ValidationError

from src.schema.common import Precision, ValueStatus
from src.schema.titles import (
    FinalsRecord,
    HonorsRecord,
    TitleInvolvement,
)


# ---------------------------------------------------------------------------
# Base rows: fully valueless valid rows; tests override fields as needed.
# ---------------------------------------------------------------------------

def _honors_base(**overrides):
    """A fully valueless honors row (both status siblings present = unknown)."""
    data = {
        "canonical_player_id": "P00001",
        "competition_code": "FIXTURE_CUP",
        "season_id": "2022-23",
        "title_involvement": None,
        "title_involvement_status": ValueStatus.UNKNOWN,
        "other_contribution_note": None,
        "title_date": None,
        "title_date_status": ValueStatus.UNKNOWN,
        "title_date_approximate": None,
        "needs_review": False,
    }
    data.update(overrides)
    return data


def _finals_base(**overrides):
    """A fully valueless finals row (all three status siblings present)."""
    data = {
        "canonical_player_id": "P00001",
        "competition_code": "FIXTURE_CUP",
        "season_id": "2022-23",
        "final_match_marker": "single_match",
        "final_match_date": None,
        "final_match_date_status": ValueStatus.UNKNOWN,
        "final_match_date_approximate": None,
        "goals_in_final": None,
        "goals_in_final_status": ValueStatus.UNKNOWN,
        "goals_in_final_precision": None,
        "assists_in_final": None,
        "assists_in_final_status": ValueStatus.UNKNOWN,
        "assists_in_final_precision": None,
    }
    data.update(overrides)
    return data


# ---------------------------------------------------------------------------
# Field names and declaration order (dictionary column order, Part 2c-1/2c-2)
# ---------------------------------------------------------------------------

def test_honors_field_order():
    expected = (
        "canonical_player_id", "competition_code", "season_id",
        "title_involvement", "title_involvement_status",
        "other_contribution_note",
        "title_date", "title_date_status", "title_date_approximate",
        "needs_review",
    )
    assert tuple(HonorsRecord.model_fields) == expected


def test_finals_field_order():
    expected = (
        "canonical_player_id", "competition_code", "season_id",
        "final_match_marker",
        "final_match_date", "final_match_date_status", "final_match_date_approximate",
        "goals_in_final", "goals_in_final_status", "goals_in_final_precision",
        "assists_in_final", "assists_in_final_status", "assists_in_final_precision",
    )
    assert tuple(FinalsRecord.model_fields) == expected


# ---------------------------------------------------------------------------
# Valid rows: fully valueless (all four valueless states) and concrete examples
# ---------------------------------------------------------------------------

def test_blank_honors_row_valid():
    row = HonorsRecord(**_honors_base())
    assert row.title_involvement is None
    assert row.title_involvement_status is ValueStatus.UNKNOWN
    assert row.other_contribution_note is None
    assert row.title_date is None
    assert row.title_date_status is ValueStatus.UNKNOWN
    assert row.title_date_approximate is None
    assert row.needs_review is False


def test_blank_finals_row_valid():
    row = FinalsRecord(**_finals_base())
    assert row.final_match_date is None
    assert row.final_match_date_status is ValueStatus.UNKNOWN
    assert row.goals_in_final is None and row.goals_in_final_status is ValueStatus.UNKNOWN
    assert row.assists_in_final is None and row.assists_in_final_status is ValueStatus.UNKNOWN


@pytest.mark.parametrize("state", ["unknown", "not_tracked", "not_applicable", "disputed"])
def test_fully_valueless_honors_rows(state):
    row = HonorsRecord(**_honors_base(
        title_involvement_status=state, title_date_status=state))
    assert row.title_involvement_status.value == state
    assert row.title_date_status.value == state


@pytest.mark.parametrize("state", ["unknown", "not_tracked", "not_applicable", "disputed"])
def test_fully_valueless_finals_rows(state):
    row = FinalsRecord(**_finals_base(
        final_match_date_status=state, goals_in_final_status=state,
        assists_in_final_status=state))
    assert row.final_match_date_status.value == state
    assert row.goals_in_final_status.value == state
    assert row.assists_in_final_status.value == state


def test_honors_concrete_example():
    row = HonorsRecord(**_honors_base(
        title_involvement="final_appearance", title_involvement_status="observed",
        other_contribution_note="named in the winning squad list",
        title_date=" 1908-03 ", title_date_status="observed",
        title_date_approximate="true", needs_review=False,
    ))
    assert row.title_involvement is TitleInvolvement.FINAL_APPEARANCE
    assert row.other_contribution_note == "named in the winning squad list"
    assert row.title_date == "1908-03"
    assert row.title_date_status is ValueStatus.OBSERVED
    assert row.title_date_approximate is True


def test_finals_concrete_example():
    row = FinalsRecord(**_finals_base(
        final_match_marker="second_leg",
        final_match_date="1908-05-24", final_match_date_status="observed",
        final_match_date_approximate=False,
        goals_in_final=0, goals_in_final_status="zero",
        assists_in_final=None, assists_in_final_status="disputed",
    ))
    assert row.final_match_marker == "second_leg"
    assert row.final_match_date == "1908-05-24"
    assert (row.goals_in_final, row.goals_in_final_status, row.goals_in_final_precision) == (
        0, ValueStatus.ZERO, Precision.EXACT,
    )
    assert row.assists_in_final is None and row.assists_in_final_status is ValueStatus.DISPUTED


# ---------------------------------------------------------------------------
# Omission of every required field (Part 2c-1/2c-2 "Required" columns)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("field", [
    "canonical_player_id", "competition_code", "season_id",
    "title_involvement_status", "title_date_status", "needs_review",
])
def test_honors_missing_required_field_rejected(field):
    data = _honors_base()
    del data[field]
    with pytest.raises(ValidationError):
        HonorsRecord(**data)


@pytest.mark.parametrize("field", [
    "canonical_player_id", "competition_code", "season_id", "final_match_marker",
])
def test_finals_missing_key_field_rejected(field):
    data = _finals_base()
    del data[field]
    with pytest.raises(ValidationError):
        FinalsRecord(**data)


@pytest.mark.parametrize("field", [
    "final_match_date_status", "goals_in_final_status", "assists_in_final_status",
])
def test_finals_missing_required_status_rejected(field):
    # Required columns: the status must be present even when the value is None.
    data = _finals_base()
    del data[field]
    with pytest.raises(ValidationError, match=f"{field} is required on every row"):
        FinalsRecord(**data)


# ---------------------------------------------------------------------------
# Identifiers (Part 1 §1), enums, and the final_match_marker vocabulary
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("model", [HonorsRecord, FinalsRecord])
@pytest.mark.parametrize("bad_id", ["X00001", "P123456", "p00001"])
def test_bad_player_id_rejected(model, bad_id):
    base = _honors_base if model is HonorsRecord else _finals_base
    with pytest.raises(ValidationError, match="invalid canonical_player_id"):
        model(**base(canonical_player_id=bad_id))


@pytest.mark.parametrize("model", [HonorsRecord, FinalsRecord])
@pytest.mark.parametrize("bad_season", ["2022-24", "22-23", "2022"])
def test_bad_season_rejected(model, bad_season):
    base = _honors_base if model is HonorsRecord else _finals_base
    with pytest.raises(ValidationError, match="invalid season_id"):
        model(**base(season_id=bad_season))


@pytest.mark.parametrize("model", [HonorsRecord, FinalsRecord])
@pytest.mark.parametrize("bad_code", ["lowercase", "1ABC", "A!B"])
def test_bad_competition_code_rejected(model, bad_code):
    base = _honors_base if model is HonorsRecord else _finals_base
    with pytest.raises(ValidationError, match="invalid competition_code"):
        model(**base(competition_code=bad_code))


@pytest.mark.parametrize("bad", ["captain", "SQUAD_MEMBER", "", "final appearance"])
def test_bad_title_involvement_rejected(bad):
    with pytest.raises(ValidationError):
        HonorsRecord(**_honors_base(title_involvement=bad, title_involvement_status="observed"))


@pytest.mark.parametrize("state_field", [
    "title_involvement_status", "title_date_status",
])
def test_bad_title_involvement_or_date_status_rejected(state_field):
    with pytest.raises(ValidationError):
        HonorsRecord(**_honors_base(**{state_field: "vague"}))


@pytest.mark.parametrize("bad_state", ["vague", "observed "])
def test_bad_finals_status_tokens_rejected(bad_state):
    with pytest.raises(ValidationError):
        FinalsRecord(**_finals_base(final_match_date_status=bad_state))
    with pytest.raises(ValidationError):
        FinalsRecord(**_finals_base(goals_in_final_status=bad_state))


@pytest.mark.parametrize("marker", ["single_match", "first_leg", "second_leg"])
def test_fixed_markers_accepted(marker):
    row = FinalsRecord(**_finals_base(final_match_marker=marker))
    assert row.final_match_marker == marker


@pytest.mark.parametrize("marker", ["replay_1", "replay_2", "replay_10"])
def test_replay_markers_accepted(marker):
    row = FinalsRecord(**_finals_base(final_match_marker=marker))
    assert row.final_match_marker == marker


@pytest.mark.parametrize(
    "bad", ["replay_0", "replay_01", "replay_", "replay 1", "REPLAY_1", "", 5])
def test_bad_final_match_marker_rejected(bad):
    with pytest.raises(ValidationError, match="final_match_marker"):
        FinalsRecord(**_finals_base(final_match_marker=bad))


# ---------------------------------------------------------------------------
# Date normalization (P-1b-1 reduced-precision ISO dates) and the uniform
# value-state pair rule on title_date / final_match_date
# ---------------------------------------------------------------------------

def test_honors_title_date_normalization():
    row = HonorsRecord(**_honors_base(
        title_date=" 1908 ", title_date_status="observed"))
    assert row.title_date == "1908"


@pytest.mark.parametrize("model, field", [
    (HonorsRecord, "title_date"), (FinalsRecord, "final_match_date"),
])
@pytest.mark.parametrize(
    "bad", ["1938-4", "1908-13", "1900-02-29", "abc"])
def test_invalid_partial_dates_rejected(model, field, bad):
    base = _honors_base if model is HonorsRecord else _finals_base
    with pytest.raises(ValidationError):
        model(**base(**{field: bad, f"{field}_status": "observed"}))


@pytest.mark.parametrize("model, field", [
    (HonorsRecord, "title_date"), (FinalsRecord, "final_match_date"),
])
def test_blank_date_with_unknown_accepted(model, field):
    base = _honors_base if model is HonorsRecord else _finals_base
    row = model(**base(**{field: "", f"{field}_status": "unknown"}))
    assert getattr(row, field) is None


@pytest.mark.parametrize("model, value_field", [
    (HonorsRecord, "title_date"), (FinalsRecord, "final_match_date"),
])
def test_present_date_without_status_rejected(model, value_field):
    base = _honors_base if model is HonorsRecord else _finals_base
    with pytest.raises(ValidationError):
        model(**base(**{value_field: "1908-03", f"{value_field}_status": None}))


# ---------------------------------------------------------------------------
# Uniform pair rule on title_involvement (required status even when value is NULL)
# ---------------------------------------------------------------------------

def test_title_involvement_none_with_unknown_accepted():
    row = HonorsRecord(**_honors_base(
        title_involvement=None, title_involvement_status="unknown"))
    assert row.title_involvement is None


@pytest.mark.parametrize("state", ["not_tracked", "not_applicable", "disputed"])
def test_title_involvement_none_with_valueless_states_accepted(state):
    row = HonorsRecord(**_honors_base(
        title_involvement=None, title_involvement_status=state))
    assert row.title_involvement is None


@pytest.mark.parametrize("level", TitleInvolvement)
def test_title_involvement_values_with_observed_accepted(level):
    row = HonorsRecord(**_honors_base(
        title_involvement=level.value, title_involvement_status="observed"))
    assert row.title_involvement is level


def test_present_title_involvement_without_status_rejected():
    with pytest.raises(ValidationError):
        HonorsRecord(**_honors_base(title_involvement="squad_member",
                                    title_involvement_status=None))


@pytest.mark.parametrize("field", ["title_involvement", "title_date"])
def test_observed_with_null_value_rejected(field):
    # validate_value_state layer: observed requires a present value.
    with pytest.raises(ValidationError, match="requires a present value"):
        HonorsRecord(**_honors_base(**{field: None, f"{field}_status": "observed"}))


@pytest.mark.parametrize("state", ["unknown", "not_tracked", "not_applicable"])
def test_valueless_state_with_present_title_date_rejected(state):
    with pytest.raises(ValidationError, match="stores NULL only"):
        HonorsRecord(**_honors_base(title_date="1908-03", title_date_status=state))


def test_blank_other_contribution_note_normalized_to_none():
    row = HonorsRecord(**_honors_base(other_contribution_note="   "))
    assert row.other_contribution_note is None


# ---------------------------------------------------------------------------
# Strict booleans (needs_review, *_approximate flags)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("raw, expected", [
    ("true", True), ("false", False), (True, True), (False, False)])
def test_needs_review_accepted_values(raw, expected):
    assert HonorsRecord(**_honors_base(needs_review=raw)).needs_review is expected


@pytest.mark.parametrize("bad", [1, 0, "yes"])
def test_needs_review_rejects_ints_and_other_strings(bad):
    with pytest.raises(ValidationError):
        HonorsRecord(**_honors_base(needs_review=bad))


@pytest.mark.parametrize("model, field", [
    (HonorsRecord, "title_date_approximate"),
    (FinalsRecord, "final_match_date_approximate"),
])
@pytest.mark.parametrize("bad", [1, 0, "maybe"])
def test_strict_bool_rejects_ints_and_other_strings(model, field, bad):
    base = _honors_base if model is HonorsRecord else _finals_base
    with pytest.raises(ValidationError):
        model(**base(**{field: bad}))


def test_approximate_flags_accept_string_booleans():
    assert HonorsRecord(**_honors_base(title_date_approximate="true")).title_date_approximate is True
    assert FinalsRecord(**_finals_base(final_match_date_approximate="false")).final_match_date_approximate is False


# ---------------------------------------------------------------------------
# goals_in_final / assists_in_final metric triples (§2 rules via validate_metric)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("name", ["goals_in_final", "assists_in_final"])
def test_missing_metric_status_rejected(name):
    data = _finals_base()
    del data[f"{name}_status"]
    with pytest.raises(ValidationError, match=f"{name}_status is required on every row"):
        FinalsRecord(**data)


@pytest.mark.parametrize("name", ["goals_in_final", "assists_in_final"])
@pytest.mark.parametrize("value, match", [
    (True, "metric values must be integers; got boolean"),
    (5.0, "requires an integer value"),
    (-3, "observed values must be positive"),
])
def test_observed_value_rules(name, value, match):
    with pytest.raises(ValidationError, match=match):
        FinalsRecord(**_finals_base(**{name: value, f"{name}_status": "observed"}))


@pytest.mark.parametrize("name", ["goals_in_final", "assists_in_final"])
def test_zero_requires_exact_integer_zero(name):
    with pytest.raises(ValidationError, match="stores exactly the integer 0"):
        FinalsRecord(**_finals_base(**{name: 1, f"{name}_status": "zero"}))


@pytest.mark.parametrize("name", ["goals_in_final", "assists_in_final"])
def test_zero_rejects_nonexact_precision(name):
    with pytest.raises(ValidationError, match="requires precision exact or absent"):
        FinalsRecord(**_finals_base(**{name: 0, f"{name}_status": "zero",
                                       f"{name}_precision": "at_least"}))


@pytest.mark.parametrize("name", ["goals_in_final", "assists_in_final"])
def test_zero_normalizes_to_exact(name):
    row = FinalsRecord(**_finals_base(**{name: 0, f"{name}_status": "zero"}))
    assert (getattr(row, name), getattr(row, f"{name}_status"),
            getattr(row, f"{name}_precision")) == (0, ValueStatus.ZERO, Precision.EXACT)


@pytest.mark.parametrize("name", ["goals_in_final", "assists_in_final"])
@pytest.mark.parametrize("state", ["unknown", "not_tracked", "not_applicable"])
def test_valueless_states_reject_values(name, state):
    with pytest.raises(ValidationError, match="stores NULL; got value 3"):
        FinalsRecord(**_finals_base(**{name: 3, f"{name}_status": state}))


@pytest.mark.parametrize("name", ["goals_in_final", "assists_in_final"])
@pytest.mark.parametrize("state", ["unknown", "not_tracked", "not_applicable"])
def test_valueless_states_reject_precision(name, state):
    with pytest.raises(ValidationError, match="carries no precision"):
        FinalsRecord(**_finals_base(**{f"{name}_status": state,
                                       f"{name}_precision": "at_least"}))


@pytest.mark.parametrize("name", ["goals_in_final", "assists_in_final"])
def test_disputed_without_value_rejects_precision(name):
    with pytest.raises(ValidationError, match="a disputed metric without a value carries no precision"):
        FinalsRecord(**_finals_base(**{f"{name}_status": "disputed", f"{name}_precision": "exact"}))


@pytest.mark.parametrize("name", ["goals_in_final", "assists_in_final"])
def test_calculated_rejects_negative_value(name):
    with pytest.raises(ValidationError, match="values must be non-negative when present"):
        FinalsRecord(**_finals_base(**{name: -1, f"{name}_status": "calculated"}))


@pytest.mark.parametrize("name", ["goals_in_final", "assists_in_final"])
def test_calculated_zero_accepted(name):
    # U-25: a calculated value may be 0 when all inputs were zero.
    row = FinalsRecord(**_finals_base(**{name: 0, f"{name}_status": "calculated"}))
    assert getattr(row, name) == 0


@pytest.mark.parametrize("name", ["goals_in_final", "assists_in_final"])
def test_observed_string_status_and_missing_precision_normalized(name):
    row = FinalsRecord(**_finals_base(**{name: 5, f"{name}_status": "observed"}))
    assert getattr(row, name) == 5
    assert getattr(row, f"{name}_status") is ValueStatus.OBSERVED
    assert getattr(row, f"{name}_precision") is Precision.EXACT


@pytest.mark.parametrize("name", ["goals_in_final", "assists_in_final"])
def test_disputed_with_value_and_precision_accepted(name):
    row = FinalsRecord(**_finals_base(
        **{name: 3, f"{name}_status": "disputed", f"{name}_precision": "at_least"}))
    assert (getattr(row, name), getattr(row, f"{name}_status"),
            getattr(row, f"{name}_precision")) == (3, ValueStatus.DISPUTED, Precision.AT_LEAST)


@pytest.mark.parametrize("name", ["goals_in_final", "assists_in_final"])
def test_disputed_without_value_accepted(name):
    row = FinalsRecord(**_finals_base(**{f"{name}_status": "disputed"}))
    assert getattr(row, name) is None
    assert getattr(row, f"{name}_status") is ValueStatus.DISPUTED
    assert getattr(row, f"{name}_precision") is None


# ---------------------------------------------------------------------------
# extra="forbid" (frozen row models; no invented columns)
# ---------------------------------------------------------------------------

def test_honors_extra_column_rejected():
    with pytest.raises(ValidationError):
        HonorsRecord(**_honors_base(title_category="league"))


def test_finals_extra_column_rejected():
    with pytest.raises(ValidationError):
        FinalsRecord(**_finals_base(match_result="win"))
