"""Tests for ``src/schema/captaincy.py`` — the typed row model for the club
season-level captaincy dataset.

Authority: ``docs/DATA_DICTIONARY.md`` Part 4 (dataset 6, §4-1 field table and
§4-2 rules; P-4-1 to P-4-7, all OWNER-APPROVED 2026-11-13). Field names and
declaration order follow the dictionary table exactly. The three role fields
use ``SeasonalRole`` — capitalized ``Yes``/``No``/``Unknown``, a classification
vocabulary distinct from the lowercase seven-state metric vocabulary, with no
status column (P-4-2). The ``matches_as_acting_captain`` triple normalizes
through ``common.validate_metric`` (§2, D-05); dates are reduced-precision ISO
8601 (P-1b-1) with no status columns (P-4-4; U-38 deferred to the pilot).

Implementation choices recorded here: a present count at precision ``exact`` or
``partial`` — including the zero state, which normalizes to ``exact``, and a
disputed consensus number whose missing precision normalizes to ``exact`` per
D-05 — is a hard error without a scope note in ``captaincy_notes`` (§4-2 rules
4, 7 and 10). The "two roles Yes" item of rule 10 surfaces as the consistency
flag of §4-2 rule 3 ("review flags, not corrections"), not as a hard error.

Cross-dataset rules (FK checks, key uniqueness, rule 5 count ceilings / U-36,
rule 8 source traceability, rule 9 conflicts) are out of scope for a single-row
model and are not tested here. All fixtures are synthetic — no real player or
competition data is used.
"""

import pytest
from pydantic import ValidationError

from src.schema.common import Precision, ValueStatus
from src.schema.captaincy import SeasonalCaptaincy, SeasonalRole


SCOPE_NOTE = "count covers all documented first-team matches of the season"


# ---------------------------------------------------------------------------
# Base row: fully valueless valid row; tests override fields as needed.
# ---------------------------------------------------------------------------

def _base(**overrides):
    """A fully valueless captaincy row (all roles Unknown; count unknown)."""
    data = {
        "canonical_player_id": "P00001",
        "season_id": "2022-23",
        "seasonal_captain": "Unknown",
        "seasonal_co_captain": "Unknown",
        "seasonal_vice_captain": "Unknown",
        "captaincy_start_date": None,
        "captaincy_end_date": None,
        "matches_as_acting_captain": None,
        "matches_as_acting_captain_status": "unknown",
        "matches_as_acting_captain_precision": None,
        "captaincy_notes": None,
    }
    data.update(overrides)
    return data


# ---------------------------------------------------------------------------
# Field names and declaration order (dictionary column order, §4-1)
# ---------------------------------------------------------------------------

def test_field_order():
    expected = (
        "canonical_player_id", "season_id",
        "seasonal_captain", "seasonal_co_captain", "seasonal_vice_captain",
        "captaincy_start_date", "captaincy_end_date",
        "matches_as_acting_captain", "matches_as_acting_captain_status",
        "matches_as_acting_captain_precision", "captaincy_notes",
    )
    assert tuple(SeasonalCaptaincy.model_fields) == expected


# ---------------------------------------------------------------------------
# Valid rows: fully valueless and concrete examples
# ---------------------------------------------------------------------------

def test_blank_row_valid():
    row = SeasonalCaptaincy(**_base())
    assert row.seasonal_captain is SeasonalRole.UNKNOWN
    assert row.seasonal_co_captain is SeasonalRole.UNKNOWN
    assert row.seasonal_vice_captain is SeasonalRole.UNKNOWN
    assert row.captaincy_start_date is None
    assert row.captaincy_end_date is None
    assert row.matches_as_acting_captain is None
    assert row.matches_as_acting_captain_status is ValueStatus.UNKNOWN
    assert row.matches_as_acting_captain_precision is None
    assert row.captaincy_notes is None


@pytest.mark.parametrize("state", ["unknown", "not_tracked", "not_applicable", "disputed"])
def test_valueless_count_states_accepted(state):
    row = SeasonalCaptaincy(**_base(matches_as_acting_captain_status=state))
    assert row.matches_as_acting_captain is None
    assert row.matches_as_acting_captain_status.value == state
    assert row.matches_as_acting_captain_precision is None


def test_concrete_example():
    row = SeasonalCaptaincy(**_base(
        seasonal_captain=SeasonalRole.YES,
        captaincy_start_date=" 1908-03 ",
        captaincy_end_date="1908-05",
        matches_as_acting_captain=4,
        matches_as_acting_captain_status=ValueStatus.OBSERVED,
        captaincy_notes=(
            "captained the first team from March 1908; acting-captain count "
            + SCOPE_NOTE
        ),
    ))
    assert row.seasonal_captain is SeasonalRole.YES
    assert row.captaincy_start_date == "1908-03"
    assert row.captaincy_end_date == "1908-05"
    assert (row.matches_as_acting_captain, row.matches_as_acting_captain_status,
            row.matches_as_acting_captain_precision) == (4, ValueStatus.OBSERVED, Precision.EXACT)


def test_count_independent_of_roles():
    # §4-1 note: the count is independent of the role fields — a count above zero is
    # compatible with seasonal_captain = No.
    row = SeasonalCaptaincy(**_base(
        seasonal_captain="No",
        matches_as_acting_captain=5,
        matches_as_acting_captain_status="observed",
        captaincy_notes=SCOPE_NOTE,
    ))
    assert row.matches_as_acting_captain == 5


# ---------------------------------------------------------------------------
# Omission of every required field (§4-1 "Req/Opt" column)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("field", [
    "canonical_player_id", "season_id",
    "seasonal_captain", "seasonal_co_captain", "seasonal_vice_captain",
])
def test_missing_required_field_rejected(field):
    data = _base()
    del data[field]
    with pytest.raises(ValidationError):
        SeasonalCaptaincy(**data)


@pytest.mark.parametrize("count_value", [None, 5])
def test_missing_count_status_rejected(count_value):
    # Required column: the status is present on every row, even when the count is null.
    data = _base()
    del data["matches_as_acting_captain_status"]
    data["matches_as_acting_captain"] = count_value
    with pytest.raises(ValidationError, match="matches_as_acting_captain_status is required on every row"):
        SeasonalCaptaincy(**data)


# ---------------------------------------------------------------------------
# Identifiers (Part 1 §1), the role vocabulary (P-4-2), and status/precision tokens
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("bad_id", ["X00001", "P123456", "p00001"])
def test_bad_player_id_rejected(bad_id):
    with pytest.raises(ValidationError, match="invalid canonical_player_id"):
        SeasonalCaptaincy(**_base(canonical_player_id=bad_id))


@pytest.mark.parametrize("bad_season", ["2022-24", "22-23", "2022"])
def test_bad_season_rejected(bad_season):
    with pytest.raises(ValidationError, match="invalid season_id"):
        SeasonalCaptaincy(**_base(season_id=bad_season))


@pytest.mark.parametrize("season", ["1907-08", "1999-00"])
def test_valid_seasons_accepted(season):
    row = SeasonalCaptaincy(**_base(season_id=season))
    assert row.season_id == season


ROLE_FIELDS = ("seasonal_captain", "seasonal_co_captain", "seasonal_vice_captain")


@pytest.mark.parametrize("field", ROLE_FIELDS)
@pytest.mark.parametrize("token, expected", [
    ("Yes", SeasonalRole.YES), ("No", SeasonalRole.NO), ("Unknown", SeasonalRole.UNKNOWN),
])
def test_role_tokens_accepted(field, token, expected):
    row = SeasonalCaptaincy(**_base(**{field: token}))
    assert getattr(row, field) is expected


@pytest.mark.parametrize("field", ROLE_FIELDS)
@pytest.mark.parametrize("bad", ["yes", "unknown", "Captain", ""])
def test_bad_role_tokens_rejected(field, bad):
    # P-4-2: the capitalized classification vocabulary is distinct from the lowercase
    # metric tokens — case matters.
    with pytest.raises(ValidationError):
        SeasonalCaptaincy(**_base(**{field: bad}))


@pytest.mark.parametrize("bad_state", ["vague", "observed "])
def test_bad_status_tokens_rejected(bad_state):
    with pytest.raises(ValidationError):
        SeasonalCaptaincy(**_base(matches_as_acting_captain=5,
                                   matches_as_acting_captain_status=bad_state))


@pytest.mark.parametrize("bad_precision", ["approximate", "exact "])
def test_bad_precision_tokens_rejected(bad_precision):
    with pytest.raises(ValidationError):
        SeasonalCaptaincy(**_base(matches_as_acting_captain=5,
                                   matches_as_acting_captain_status="observed",
                                   matches_as_acting_captain_precision=bad_precision))


# ---------------------------------------------------------------------------
# Date normalization (P-1b-1 reduced-precision ISO dates) and the date rules
# of §4-1 / §4-2
# ---------------------------------------------------------------------------

DATE_FIELDS = ("captaincy_start_date", "captaincy_end_date")


@pytest.mark.parametrize("field", DATE_FIELDS)
@pytest.mark.parametrize("raw, stored", [
    (" 1908 ", "1908"),
    ("1908-03", "1908-03"),
    ("1908-05-24", "1908-05-24"),
])
def test_date_normalization(field, raw, stored):
    row = SeasonalCaptaincy(**_base(seasonal_captain="Yes", **{field: raw}))
    assert getattr(row, field) == stored


@pytest.mark.parametrize("field", DATE_FIELDS)
@pytest.mark.parametrize("blank", ["", "   "])
def test_blank_dates_normalized_to_none(field, blank):
    row = SeasonalCaptaincy(**_base(**{field: blank}))
    assert getattr(row, field) is None


@pytest.mark.parametrize("field", DATE_FIELDS)
@pytest.mark.parametrize("bad", ["1938-4", "1908-13", "1900-02-29", "abc"])
def test_invalid_partial_dates_rejected(field, bad):
    with pytest.raises(ValidationError):
        SeasonalCaptaincy(**_base(seasonal_captain="Yes", **{field: bad}))


@pytest.mark.parametrize("field", DATE_FIELDS)
def test_date_without_any_yes_role_rejected(field):
    # A non-null date requires at least one of the three role fields to be Yes.
    with pytest.raises(ValidationError, match="at least one of"):
        SeasonalCaptaincy(**_base(**{field: "1908-03"}))


@pytest.mark.parametrize("role_field", ROLE_FIELDS)
def test_single_yes_role_satisfies_date_rule(role_field):
    row = SeasonalCaptaincy(**_base(captaincy_start_date="1908-03", **{role_field: "Yes"}))
    assert row.captaincy_start_date == "1908-03"


def test_dates_in_order_accepted():
    row = SeasonalCaptaincy(**_base(
        seasonal_captain="Yes", captaincy_start_date="1908-03",
        captaincy_end_date="1908-05-24"))
    assert (row.captaincy_start_date, row.captaincy_end_date) == ("1908-03", "1908-05-24")


def test_equal_dates_accepted():
    row = SeasonalCaptaincy(**_base(
        seasonal_captain="Yes", captaincy_start_date="1908-03",
        captaincy_end_date="1908-03"))
    assert (row.captaincy_start_date, row.captaincy_end_date) == ("1908-03", "1908-03")


@pytest.mark.parametrize("start, end", [
    ("1908-03-15", "1908-03"),  # equal at shared precision (month) — passes
    ("1908-03", "1908"),        # equal at shared precision (year) — passes
])
def test_reduced_precision_dates_accepted(start, end):
    row = SeasonalCaptaincy(**_base(seasonal_captain="Yes",
                                    captaincy_start_date=start,
                                    captaincy_end_date=end))
    assert (row.captaincy_start_date, row.captaincy_end_date) == (start, end)


@pytest.mark.parametrize("start, end", [
    ("1908-05", "1908-03"),            # later month in the shared year
    ("1909", "1908"),                  # later year
    ("1908-05-24", "1908-05-22"),      # later day in a shared month
])
def test_start_after_end_rejected(start, end):
    with pytest.raises(ValidationError, match="must be on or before"):
        SeasonalCaptaincy(**_base(seasonal_captain="Yes",
                                  captaincy_start_date=start,
                                  captaincy_end_date=end))


# ---------------------------------------------------------------------------
# Notes (blank → None; preserved otherwise)
# ---------------------------------------------------------------------------

def test_blank_notes_normalized_to_none():
    row = SeasonalCaptaincy(**_base(captaincy_notes="   "))
    assert row.captaincy_notes is None


def test_notes_preserved():
    row = SeasonalCaptaincy(**_base(captaincy_notes=SCOPE_NOTE))
    assert row.captaincy_notes == SCOPE_NOTE


# ---------------------------------------------------------------------------
# matches_as_acting_captain metric triple (§2 rules via validate_metric)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("value, match", [
    (True, "metric values must be integers; got boolean"),
    (5.0, "requires an integer value"),
    (-3, "observed values must be positive"),
])
def test_observed_value_rules(value, match):
    with pytest.raises(ValidationError, match=match):
        SeasonalCaptaincy(**_base(matches_as_acting_captain=value,
                                   matches_as_acting_captain_status="observed",
                                   captaincy_notes=SCOPE_NOTE))


def test_zero_requires_exact_integer_zero():
    with pytest.raises(ValidationError, match="stores exactly the integer 0"):
        SeasonalCaptaincy(**_base(matches_as_acting_captain=1,
                                   matches_as_acting_captain_status="zero",
                                   captaincy_notes=SCOPE_NOTE))


def test_zero_rejects_nonexact_precision():
    with pytest.raises(ValidationError, match="requires precision exact or absent"):
        SeasonalCaptaincy(**_base(matches_as_acting_captain=0,
                                   matches_as_acting_captain_status="zero",
                                   matches_as_acting_captain_precision="at_least"))


def test_zero_normalizes_to_exact_and_requires_scope_note():
    # §4-2 rule 7: a count of 0 is allowed only with status zero, precision exact
    # and the scope documented.
    row = SeasonalCaptaincy(**_base(matches_as_acting_captain=0,
                                     matches_as_acting_captain_status="zero",
                                     captaincy_notes=SCOPE_NOTE))
    assert (row.matches_as_acting_captain, row.matches_as_acting_captain_status,
            row.matches_as_acting_captain_precision) == (0, ValueStatus.ZERO, Precision.EXACT)


def test_zero_count_without_scope_note_rejected():
    with pytest.raises(ValidationError, match="requires captaincy_notes stating the verified scope"):
        SeasonalCaptaincy(**_base(matches_as_acting_captain=0,
                                   matches_as_acting_captain_status="zero"))


@pytest.mark.parametrize("state", ["unknown", "not_tracked", "not_applicable"])
def test_valueless_states_reject_values(state):
    with pytest.raises(ValidationError, match="stores NULL; got value 3"):
        SeasonalCaptaincy(**_base(matches_as_acting_captain=3,
                                   matches_as_acting_captain_status=state))


@pytest.mark.parametrize("state", ["unknown", "not_tracked", "not_applicable"])
def test_valueless_states_reject_precision(state):
    with pytest.raises(ValidationError, match="carries no precision"):
        SeasonalCaptaincy(**_base(matches_as_acting_captain_status=state,
                                   matches_as_acting_captain_precision="at_least"))


def test_disputed_without_value_rejects_precision():
    with pytest.raises(ValidationError, match="a disputed metric without a value carries no precision"):
        SeasonalCaptaincy(**_base(matches_as_acting_captain_status="disputed",
                                   matches_as_acting_captain_precision="exact"))


def test_calculated_rejects_negative_value():
    with pytest.raises(ValidationError, match="values must be non-negative when present"):
        SeasonalCaptaincy(**_base(matches_as_acting_captain=-1,
                                   matches_as_acting_captain_status="calculated",
                                   captaincy_notes=SCOPE_NOTE))


def test_calculated_zero_accepted():
    # U-25: a calculated value may be 0 when all inputs were zero.
    row = SeasonalCaptaincy(**_base(matches_as_acting_captain=0,
                                     matches_as_acting_captain_status="calculated",
                                     captaincy_notes=SCOPE_NOTE))
    assert (row.matches_as_acting_captain, row.matches_as_acting_captain_status) == (
        0, ValueStatus.CALCULATED)


def test_observed_string_status_and_missing_precision_normalized():
    row = SeasonalCaptaincy(**_base(matches_as_acting_captain=5,
                                     matches_as_acting_captain_status="observed",
                                     captaincy_notes=SCOPE_NOTE))
    assert (row.matches_as_acting_captain, row.matches_as_acting_captain_status,
            row.matches_as_acting_captain_precision) == (5, ValueStatus.OBSERVED, Precision.EXACT)


def test_disputed_with_value_and_explicit_precision_accepted():
    # §4-1: a disputed count may hold the documented consensus number.
    row = SeasonalCaptaincy(**_base(matches_as_acting_captain=3,
                                     matches_as_acting_captain_status="disputed",
                                     matches_as_acting_captain_precision="at_least"))
    assert (row.matches_as_acting_captain, row.matches_as_acting_captain_status,
            row.matches_as_acting_captain_precision) == (3, ValueStatus.DISPUTED, Precision.AT_LEAST)


def test_disputed_without_value_accepted():
    # §4-1: a disputed count may also be null.
    row = SeasonalCaptaincy(**_base(matches_as_acting_captain_status="disputed"))
    assert row.matches_as_acting_captain is None
    assert row.matches_as_acting_captain_status is ValueStatus.DISPUTED
    assert row.matches_as_acting_captain_precision is None


# ---------------------------------------------------------------------------
# Scope-note rule: a present count at precision exact/partial requires the
# verified scope in captaincy_notes (§4-2 rules 4, 7 and 10)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("precision", ["exact", "partial"])
def test_present_count_requires_scope_note(precision):
    with pytest.raises(ValidationError, match="requires captaincy_notes stating the verified scope"):
        SeasonalCaptaincy(**_base(matches_as_acting_captain=5,
                                   matches_as_acting_captain_status="observed",
                                   matches_as_acting_captain_precision=precision))


def test_partial_count_with_note_accepted():
    row = SeasonalCaptaincy(**_base(
        matches_as_acting_captain=5, matches_as_acting_captain_status="observed",
        matches_as_acting_captain_precision="partial", captaincy_notes=SCOPE_NOTE))
    assert row.matches_as_acting_captain_precision is Precision.PARTIAL


def test_at_least_count_requires_no_scope_note():
    # Only exact/partial demand the scope note; at_least records a source-reported lower bound.
    row = SeasonalCaptaincy(**_base(
        matches_as_acting_captain=7, matches_as_acting_captain_status="observed",
        matches_as_acting_captain_precision="at_least"))
    assert (row.matches_as_acting_captain, row.matches_as_acting_captain_precision) == (
        7, Precision.AT_LEAST)


def test_disputed_count_normalizes_missing_precision_to_exact():
    # D-05: a missing precision on a present value normalizes to exact — so the
    # verified scope is required in captaincy_notes even for a disputed consensus number.
    row = SeasonalCaptaincy(**_base(matches_as_acting_captain=3,
                                     matches_as_acting_captain_status="disputed",
                                     captaincy_notes=SCOPE_NOTE))
    assert (row.matches_as_acting_captain, row.matches_as_acting_captain_status,
            row.matches_as_acting_captain_precision) == (3, ValueStatus.DISPUTED, Precision.EXACT)


def test_disputed_count_without_note_rejected():
    with pytest.raises(ValidationError, match="requires captaincy_notes stating the verified scope"):
        SeasonalCaptaincy(**_base(matches_as_acting_captain=3,
                                   matches_as_acting_captain_status="disputed"))


# ---------------------------------------------------------------------------
# Consistency flags (§4-2 rule 3 — review flags only, never auto-corrected)
# ---------------------------------------------------------------------------

FLAG_BOTH_YES = (
    "seasonal_captain and seasonal_co_captain are both 'Yes' but captaincy_notes carries no explanation"
)
FLAG_VICE_UNKNOWN = (
    "seasonal_vice_captain is 'Yes' while seasonal_captain and seasonal_co_captain are both 'Unknown'; "
    "confirm the appointment is documented in its own right"
)


def test_blank_row_has_no_flags():
    assert SeasonalCaptaincy(**_base()).consistency_flags() == []


def test_both_roles_yes_without_note_flagged():
    row = SeasonalCaptaincy(**_base(seasonal_captain="Yes", seasonal_co_captain="Yes"))
    assert row.consistency_flags() == [FLAG_BOTH_YES]


def test_both_roles_yes_with_note_not_flagged():
    row = SeasonalCaptaincy(**_base(
        seasonal_captain="Yes", seasonal_co_captain="Yes",
        captaincy_notes="co-captaincy was documented for the season"))
    assert row.consistency_flags() == []


def test_vice_yes_with_other_roles_unknown_flagged():
    row = SeasonalCaptaincy(**_base(seasonal_vice_captain="Yes"))
    assert row.consistency_flags() == [FLAG_VICE_UNKNOWN]


@pytest.mark.parametrize("other", ["No", "Yes"])
def test_vice_yes_with_known_other_role_not_flagged(other):
    row = SeasonalCaptaincy(**_base(seasonal_vice_captain="Yes", seasonal_captain=other))
    assert row.consistency_flags() == []


# ---------------------------------------------------------------------------
# extra="forbid" (frozen row models; no invented columns)
# ---------------------------------------------------------------------------

def test_extra_column_rejected():
    # P-4-5: source references live in sources.csv, not a column on this dataset.
    with pytest.raises(ValidationError):
        SeasonalCaptaincy(**_base(captain_source_ids="S001"))
