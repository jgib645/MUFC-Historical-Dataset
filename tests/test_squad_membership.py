"""Tests for ``src/schema/squad_membership.py`` — the typed row model for the club
squad membership dataset (dataset 15).

Authority: ``docs/DATA_DICTIONARY.md`` Part 6 (§6-1/§6-2, P-6-1 to P-6-7), all
OWNER-APPROVED 2026-11-13; extends SPEC §2.1 and §4.1. Field names and declaration
order follow the §6-1 table exactly (nine columns). The inclusions triple is
normalized by ``common.validate_metric`` when its status is present (D-05); a
missing status is reported as required on every row. A stored inclusions of 0
requires status 'zero' and a present squad_note (§6-2 rule 3 / P-6-4). The
registration pair uses the uniform pair rule via ``common.validate_value_state``;
the column is optional (P-6-5).

Interpretive choices recorded here: both-null registration is allowed — the
dictionary does not require absence to be encoded as 'unknown' + NULL; a stored 0
is rejected for every status other than 'zero', so ('calculated', 0) and
('disputed', 0) fail at row level even though ``validate_metric`` alone would
accept them (U-25 zero-calculated inputs); unknown never becomes zero.

Cross-dataset rules (§6-2 rules 1, 4, 5, 6, 7: key uniqueness + FK to dataset 1,
appearances check, coverage warning, honors agreement, sources.csv traceability)
are out of scope for a single-row model and are not tested here. All fixtures are
synthetic — no real player data is used.
"""

import pytest
from pydantic import ValidationError

from src.schema.common import Precision, ValueStatus
from src.schema.squad_membership import SquadMembership, SquadRegistration


# ---------------------------------------------------------------------------
# Base rows: fully valueless valid rows; tests override fields as needed.
# ---------------------------------------------------------------------------

def _sm_base(**overrides):
    """A fully valueless valid row: unknown inclusions, registration undocumented."""
    data = {
        "canonical_player_id": "P00042",
        "season_id": "1993-94",
        "matchday_squad_inclusions": None,
        "matchday_squad_inclusions_status": ValueStatus.UNKNOWN,
        "matchday_squad_inclusions_precision": None,
        "squad_registration": None,
        "squad_registration_status": None,
        "squad_note": None,
        "needs_review": False,
    }
    data.update(overrides)
    return data


# ---------------------------------------------------------------------------
# Field names and declaration order (dictionary column order, §6-1)
# ---------------------------------------------------------------------------

def test_squad_membership_field_order():
    expected = (
        "canonical_player_id",
        "season_id",
        "matchday_squad_inclusions",
        "matchday_squad_inclusions_status",
        "matchday_squad_inclusions_precision",
        "squad_registration",
        "squad_registration_status",
        "squad_note",
        "needs_review",
    )
    assert tuple(SquadMembership.model_fields) == expected


# ---------------------------------------------------------------------------
# Valid rows: fully valueless, representative, and every status token
# ---------------------------------------------------------------------------

def test_valid_valueless_row():
    row = SquadMembership(**_sm_base())
    assert row.canonical_player_id == "P00042"
    assert row.season_id == "1993-94"
    # Unknown inclusions: NULL value, no precision (Part 1 §2).
    assert row.matchday_squad_inclusions is None
    assert row.matchday_squad_inclusions_status is ValueStatus.UNKNOWN
    assert row.matchday_squad_inclusions_precision is None
    # Registration undocumented: both columns NULL. The dictionary does not require
    # absence to be encoded as 'unknown' + NULL (AMBIGUOUS — documented choice).
    assert row.squad_registration is None
    assert row.squad_registration_status is None
    assert row.squad_note is None
    assert row.needs_review is False


def test_representative_observed_row():
    row = SquadMembership(**_sm_base(
        matchday_squad_inclusions=38,
        matchday_squad_inclusions_status="observed",
        squad_registration="registered",
        squad_registration_status="observed",
        squad_note="Full season; no absences recorded.",
    ))
    assert row.matchday_squad_inclusions == 38
    assert row.matchday_squad_inclusions_status is ValueStatus.OBSERVED
    assert row.matchday_squad_inclusions_precision is Precision.EXACT
    assert row.squad_registration is SquadRegistration.REGISTERED
    assert row.squad_registration_status is ValueStatus.OBSERVED
    assert row.squad_note == "Full season; no absences recorded."


def test_zero_with_note_valid():
    # P-6-4: a listed member never named in a matchday squad — verified zero.
    row = SquadMembership(**_sm_base(
        matchday_squad_inclusions=0,
        matchday_squad_inclusions_status="zero",
        squad_note="Listed all season; long injury absence.",
    ))
    assert row.matchday_squad_inclusions == 0
    assert row.matchday_squad_inclusions_status is ValueStatus.ZERO
    # Missing precision on a present value normalizes to exact (D-05).
    assert row.matchday_squad_inclusions_precision is Precision.EXACT


def test_disputed_valueless_row_valid():
    row = SquadMembership(**_sm_base(matchday_squad_inclusions_status="disputed"))
    assert row.matchday_squad_inclusions is None
    assert row.matchday_squad_inclusions_status is ValueStatus.DISPUTED
    assert row.matchday_squad_inclusions_precision is None


def test_every_value_status_token_as_inclusions_status():
    # All seven §2 states are usable as matchday_squad_inclusions_status.
    cases = {
        "observed": {"matchday_squad_inclusions": 12},
        "zero": {"matchday_squad_inclusions": 0, "squad_note": "never named"},
        "unknown": {},
        "not_tracked": {},
        "not_applicable": {},
        "calculated": {"matchday_squad_inclusions": 42},
        "disputed": {"matchday_squad_inclusions": 37},
    }
    for token, extra in cases.items():
        row = SquadMembership(**_sm_base(matchday_squad_inclusions_status=token, **extra))
        assert row.matchday_squad_inclusions_status is ValueStatus(token)


# ---------------------------------------------------------------------------
# Required fields and omissions
# ---------------------------------------------------------------------------

def test_missing_canonical_player_id_rejected():
    data = _sm_base()
    del data["canonical_player_id"]
    with pytest.raises(ValidationError) as exc_info:
        SquadMembership(**data)
    assert "canonical_player_id" in str(exc_info.value)


def test_missing_season_id_rejected():
    data = _sm_base()
    del data["season_id"]
    with pytest.raises(ValidationError) as exc_info:
        SquadMembership(**data)
    assert "season_id" in str(exc_info.value)


def test_missing_needs_review_rejected():
    data = _sm_base()
    del data["needs_review"]
    with pytest.raises(ValidationError) as exc_info:
        SquadMembership(**data)
    assert "needs_review" in str(exc_info.value)


def test_missing_inclusions_status_rejected_on_every_row():
    # §6-1 "Required column": the status must be present even when the value is null.
    with pytest.raises(ValidationError) as exc_info:
        SquadMembership(**_sm_base(matchday_squad_inclusions_status=None))
    assert "matchday_squad_inclusions_status is required on every row" in str(exc_info.value)


def test_multiple_row_errors_are_joined():
    data = _sm_base(matchday_squad_inclusions_status=None, squad_registration="registered")
    with pytest.raises(ValidationError) as exc_info:
        SquadMembership(**data)
    message = str(exc_info.value)
    assert "matchday_squad_inclusions_status is required on every row" in message
    assert "squad_registration_status is required when squad_registration is present" in message


# ---------------------------------------------------------------------------
# Identifiers (Part 1 §1 via common validators)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("bad_id", ["P1234", "p00001", "Q00001", "P000001"])
def test_invalid_player_id_rejected(bad_id):
    with pytest.raises(ValidationError) as exc_info:
        SquadMembership(**_sm_base(canonical_player_id=bad_id))
    assert "invalid canonical_player_id" in str(exc_info.value)


def test_non_string_player_id_rejected():
    with pytest.raises(ValidationError) as exc_info:
        SquadMembership(**_sm_base(canonical_player_id=5))
    assert "canonical_player_id" in str(exc_info.value)


@pytest.mark.parametrize("bad_season, fragment", [
    ("1907-8", "invalid season_id"),
    ("1908-08", "end year must be two digits of start+1"),
])
def test_invalid_season_id_rejected(bad_season, fragment):
    with pytest.raises(ValidationError) as exc_info:
        SquadMembership(**_sm_base(season_id=bad_season))
    assert fragment in str(exc_info.value)


# ---------------------------------------------------------------------------
# Inclusions triple normalization (common.validate_metric, D-05)
# ---------------------------------------------------------------------------

def test_observed_requires_integer_value():
    with pytest.raises(ValidationError) as exc_info:
        SquadMembership(**_sm_base(matchday_squad_inclusions_status="observed"))
    assert "status 'observed' requires an integer value; got None" in str(exc_info.value)


@pytest.mark.parametrize("value", [True, False])
def test_boolean_value_rejected(value):
    with pytest.raises(ValidationError) as exc_info:
        SquadMembership(**_sm_base(matchday_squad_inclusions=value, matchday_squad_inclusions_status="observed"))
    assert f"metric values must be integers; got boolean {value!r}" in str(exc_info.value)


def test_float_value_rejected():
    with pytest.raises(ValidationError) as exc_info:
        SquadMembership(**_sm_base(matchday_squad_inclusions=3.5, matchday_squad_inclusions_status="observed"))
    assert "status 'observed' requires an integer value; got 3.5" in str(exc_info.value)


def test_string_value_rejected():
    with pytest.raises(ValidationError) as exc_info:
        SquadMembership(**_sm_base(matchday_squad_inclusions="12", matchday_squad_inclusions_status="observed"))
    assert "status 'observed' requires an integer value; got '12'" in str(exc_info.value)


def test_observed_zero_rejected():
    with pytest.raises(ValidationError) as exc_info:
        SquadMembership(**_sm_base(matchday_squad_inclusions=0, matchday_squad_inclusions_status="observed"))
    assert "observed values must be positive; a bare zero uses status 'zero'" in str(exc_info.value)


def test_zero_stores_exactly_the_integer_zero():
    with pytest.raises(ValidationError) as exc_info:
        SquadMembership(**_sm_base(matchday_squad_inclusions=5, matchday_squad_inclusions_status="zero"))
    assert "status 'zero' stores exactly the integer 0" in str(exc_info.value)


@pytest.mark.parametrize("bad_precision", ["at_least", "partial"])
def test_zero_requires_precision_exact_or_absent(bad_precision):
    data = _sm_base(
        matchday_squad_inclusions=0,
        matchday_squad_inclusions_status="zero",
        matchday_squad_inclusions_precision=bad_precision,
        squad_note="never named",
    )
    with pytest.raises(ValidationError) as exc_info:
        SquadMembership(**data)
    assert "status 'zero' requires precision exact or absent" in str(exc_info.value)


@pytest.mark.parametrize("state", ["unknown", "not_tracked", "not_applicable"])
def test_valueless_states_store_null_without_precision(state):
    data = _sm_base(matchday_squad_inclusions=7, matchday_squad_inclusions_status=state)
    with pytest.raises(ValidationError) as exc_info:
        SquadMembership(**data)
    assert f"status '{state}' stores NULL; got value 7" in str(exc_info.value)

    data = _sm_base(matchday_squad_inclusions_status=state, matchday_squad_inclusions_precision="exact")
    with pytest.raises(ValidationError) as exc_info:
        SquadMembership(**data)
    assert f"status '{state}' carries no precision" in str(exc_info.value)


def test_disputed_without_value_carries_no_precision():
    data = _sm_base(matchday_squad_inclusions_status="disputed", matchday_squad_inclusions_precision="exact")
    with pytest.raises(ValidationError) as exc_info:
        SquadMembership(**data)
    assert "a disputed metric without a value carries no precision" in str(exc_info.value)


@pytest.mark.parametrize("state", ["calculated", "disputed"])
def test_negative_values_rejected(state):
    data = _sm_base(matchday_squad_inclusions=-1, matchday_squad_inclusions_status=state)
    with pytest.raises(ValidationError) as exc_info:
        SquadMembership(**data)
    assert f"'{state}' values must be non-negative when present" in str(exc_info.value)


def test_invalid_status_token_rejected():
    data = _sm_base(matchday_squad_inclusions_status="verified")
    with pytest.raises(ValidationError) as exc_info:
        SquadMembership(**data)
    assert (
        "unknown value status 'verified'; expected one of observed, zero, unknown, "
        "not_tracked, not_applicable, calculated, disputed" in str(exc_info.value)
    )


def test_invalid_precision_token_rejected():
    data = _sm_base(
        matchday_squad_inclusions=5,
        matchday_squad_inclusions_status="observed",
        matchday_squad_inclusions_precision="approximate",
    )
    with pytest.raises(ValidationError) as exc_info:
        SquadMembership(**data)
    assert "unknown precision 'approximate'; expected one of exact, at_least, partial" in str(exc_info.value)


def test_missing_precision_defaults_to_exact():
    # D-05: a present value without an explicit precision stores exact.
    row = SquadMembership(**_sm_base(matchday_squad_inclusions=12, matchday_squad_inclusions_status="observed"))
    assert row.matchday_squad_inclusions_precision is Precision.EXACT


def test_explicit_precision_preserved():
    for token in ("exact", "at_least", "partial"):
        row = SquadMembership(**_sm_base(
            matchday_squad_inclusions=12,
            matchday_squad_inclusions_status="observed",
            matchday_squad_inclusions_precision=token,
        ))
        assert row.matchday_squad_inclusions_precision is Precision(token)


# ---------------------------------------------------------------------------
# §6-2 rule 3 / P-6-4 — the stored-zero rule (row-level, strict)
# ---------------------------------------------------------------------------

def test_zero_without_note_rejected():
    with pytest.raises(ValidationError) as exc_info:
        SquadMembership(**_sm_base(matchday_squad_inclusions=0, matchday_squad_inclusions_status="zero"))
    assert "squad_note is required when matchday_squad_inclusions is zero (§6-2 rule 3 / P-6-4)" in str(exc_info.value)


def test_zero_calculated_rejected_even_with_note():
    # validate_metric alone accepts a calculated 0 (U-25); the §6-2 rule 3 row rule does not.
    data = _sm_base(
        matchday_squad_inclusions=0,
        matchday_squad_inclusions_status="calculated",
        squad_note="derived from squad lists",
    )
    with pytest.raises(ValidationError) as exc_info:
        SquadMembership(**data)
    assert "matchday_squad_inclusions of 0 requires status 'zero' (§6-2 rule 3)" in str(exc_info.value)


def test_zero_disputed_rejected_even_with_note():
    data = _sm_base(
        matchday_squad_inclusions=0,
        matchday_squad_inclusions_status="disputed",
        squad_note="sources disagree",
    )
    with pytest.raises(ValidationError) as exc_info:
        SquadMembership(**data)
    assert "matchday_squad_inclusions of 0 requires status 'zero' (§6-2 rule 3)" in str(exc_info.value)


def test_whitespace_note_on_zero_row_triggers_required_note():
    # A blank note normalizes to None, so the zero row still fails.
    data = _sm_base(
        matchday_squad_inclusions=0,
        matchday_squad_inclusions_status="zero",
        squad_note="   ",
    )
    with pytest.raises(ValidationError) as exc_info:
        SquadMembership(**data)
    assert "squad_note is required when matchday_squad_inclusions is zero (§6-2 rule 3 / P-6-4)" in str(exc_info.value)


# ---------------------------------------------------------------------------
# Registration pair (P-6-5; Part 1 §2 uniform pair rule via validate_value_state)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("token, label", [
    ("registered", SquadRegistration.REGISTERED),
    ("not_registered", SquadRegistration.NOT_REGISTERED),
])
def test_every_registration_enum_token(token, label):
    row = SquadMembership(**_sm_base(squad_registration=token, squad_registration_status="observed"))
    assert row.squad_registration is label
    assert row.squad_registration_status is ValueStatus.OBSERVED


def test_registration_value_without_status_rejected():
    with pytest.raises(ValidationError) as exc_info:
        SquadMembership(**_sm_base(squad_registration="registered"))
    assert "squad_registration_status is required when squad_registration is present" in str(exc_info.value)


def test_invalid_registration_token_rejected():
    with pytest.raises(ValidationError) as exc_info:
        SquadMembership(**_sm_base(squad_registration="unlisted", squad_registration_status="observed"))
    assert "not_registered" in str(exc_info.value)


def test_registration_observed_requires_value():
    data = _sm_base(squad_registration=None, squad_registration_status="observed")
    with pytest.raises(ValidationError) as exc_info:
        SquadMembership(**data)
    assert "state 'observed' requires a present value; got NULL" in str(exc_info.value)


def test_registration_zero_state_rejected():
    data = _sm_base(squad_registration="registered", squad_registration_status="zero")
    with pytest.raises(ValidationError) as exc_info:
        SquadMembership(**data)
    assert "state 'zero' stores exactly the numeric zero" in str(exc_info.value)


def test_registration_valueless_state_requires_null():
    data = _sm_base(squad_registration="not_registered", squad_registration_status="unknown")
    with pytest.raises(ValidationError) as exc_info:
        SquadMembership(**data)
    assert "state 'unknown' stores NULL only" in str(exc_info.value)


def test_registration_unknown_with_null_value_allowed():
    # §2 encoding of absence-as-state; distinct from both-null (see docstring).
    row = SquadMembership(**_sm_base(squad_registration_status="unknown"))
    assert row.squad_registration is None
    assert row.squad_registration_status is ValueStatus.UNKNOWN


@pytest.mark.parametrize("token", ["registered", "not_registered"])
def test_registration_disputed_with_value_allowed(token):
    row = SquadMembership(**_sm_base(squad_registration=token, squad_registration_status="disputed"))
    assert row.squad_registration_status is ValueStatus.DISPUTED


# ---------------------------------------------------------------------------
# Free text and boolean fields
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("raw", ["", "   ", "\t"])
def test_blank_note_becomes_none(raw):
    row = SquadMembership(**_sm_base(squad_note=raw))
    assert row.squad_note is None


def test_nonzero_row_with_note_valid():
    row = SquadMembership(**_sm_base(
        matchday_squad_inclusions=3,
        matchday_squad_inclusions_status="observed",
        squad_note="Mid-season arrival.",
    ))
    assert row.squad_note == "Mid-season arrival."


@pytest.mark.parametrize("raw", [True, False, "true", "FALSE", " true ", " false"])
def test_strict_bool_accepted(raw):
    row = SquadMembership(**_sm_base(needs_review=raw))
    assert row.needs_review is (raw if isinstance(raw, bool) else raw.strip().lower() == "true")


@pytest.mark.parametrize("bad", ["yes", "no", 1, 0])
def test_strict_bool_rejected(bad):
    with pytest.raises(ValidationError) as exc_info:
        SquadMembership(**_sm_base(needs_review=bad))
    assert "needs_review: expected a boolean or 'true'/'false'" in str(exc_info.value)


# ---------------------------------------------------------------------------
# Model configuration
# ---------------------------------------------------------------------------

def test_extra_fields_rejected():
    with pytest.raises(ValidationError) as exc_info:
        SquadMembership(**_sm_base(squad_size=25))
    assert "Extra inputs are not permitted" in str(exc_info.value)
