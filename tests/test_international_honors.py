"""Tests for ``src/schema/international_honors.py`` — the typed row model for dataset 8.

Authority: ``docs/DATA_DICTIONARY.md`` Part 3 §3-2 (dataset 8, table lines 651–662;
decisions P-3-6 to P-3-9), all OWNER-APPROVED 2026-11-13. Field names and declaration
order follow the dictionary table exactly. Value-state pairs use the uniform pair rule
via ``common.validate_value_state``; both status siblings are required on every row even
when the value is absent. Individual-award rows leave ``placement`` NULL with
``placement_status = not_applicable`` (§3-2 table). The award-identifier vocabulary for
``honor_code`` is deferred to U-39, so no token set is enforced — only the approved rules:
exactly ``"team_placement"`` on team-placement rows, non-blank identifier otherwise.
Cross-dataset rules (FK to dataset 1, nation match against ``international_careers.csv``,
national-team competition per P-3-9, key uniqueness) are out of scope for a single-row
model and are not tested here. All fixtures are synthetic — no real player or
competition data is used.
"""

import pytest
from pydantic import ValidationError

from src.schema.common import ValueStatus
from src.schema.international_honors import (
    HonorKind,
    InternationalHonor,
    ParticipationLevel,
    Placement,
)


# ---------------------------------------------------------------------------
# Base row: fully valueless valid team-placement row; tests override fields.
# ---------------------------------------------------------------------------

def _base(**overrides):
    """A fully valueless honors row (both status siblings present = unknown)."""
    data = {
        "canonical_player_id": "P00001",
        "nation_code": "ENG",
        "competition_code": "FIXTURE_CUP",
        "edition_year": 2022,
        "honor_kind": "team_placement",
        "honor_code": "team_placement",
        "placement": None,
        "placement_status": ValueStatus.UNKNOWN,
        "placement_note": None,
        "participation_level": None,
        "participation_level_status": ValueStatus.UNKNOWN,
        "needs_review": False,
    }
    data.update(overrides)
    return data


# ---------------------------------------------------------------------------
# Field names and declaration order (dictionary column order, Part 3 §3-2)
# ---------------------------------------------------------------------------

def test_field_order():
    expected = (
        "canonical_player_id", "nation_code", "competition_code", "edition_year",
        "honor_kind", "honor_code",
        "placement", "placement_status", "placement_note",
        "participation_level", "participation_level_status",
        "needs_review",
    )
    assert tuple(InternationalHonor.model_fields) == expected


# ---------------------------------------------------------------------------
# Valid rows: fully valueless (all four valueless states) and concrete examples
# ---------------------------------------------------------------------------

def test_blank_row_valid():
    row = InternationalHonor(**_base())
    assert row.canonical_player_id == "P00001"
    assert row.nation_code == "ENG"
    assert row.competition_code == "FIXTURE_CUP"
    assert row.edition_year == 2022
    assert row.honor_kind is HonorKind.TEAM_PLACEMENT
    assert row.honor_code == "team_placement"
    assert row.placement is None
    assert row.placement_status is ValueStatus.UNKNOWN
    assert row.placement_note is None
    assert row.participation_level is None
    assert row.participation_level_status is ValueStatus.UNKNOWN
    assert row.needs_review is False


@pytest.mark.parametrize("state", ["unknown", "not_tracked", "not_applicable", "disputed"])
def test_fully_valueless_rows(state):
    row = InternationalHonor(**_base(placement_status=state, participation_level_status=state))
    assert row.placement_status.value == state
    assert row.participation_level_status.value == state


@pytest.mark.parametrize("value", ["winner", "runner_up", "third_place", "other"])
def test_team_placement_values_with_observed_accepted(value):
    row = InternationalHonor(**_base(placement=value, placement_status="observed"))
    assert row.placement is Placement(value)
    assert row.placement_status is ValueStatus.OBSERVED


@pytest.mark.parametrize("level", ParticipationLevel)
def test_participation_levels_with_observed_accepted(level):
    row = InternationalHonor(**_base(participation_level=level.value,
                                     participation_level_status="observed"))
    assert row.participation_level is level
    assert row.participation_level_status is ValueStatus.OBSERVED


def test_concrete_team_placement_row():
    row = InternationalHonor(**_base(
        placement="winner", placement_status="observed",
        placement_note="captain in the final",
        participation_level="final_contribution", participation_level_status="observed",
        needs_review=False,
    ))
    assert row.honor_kind is HonorKind.TEAM_PLACEMENT
    assert row.placement is Placement.WINNER
    assert row.placement_note == "captain in the final"
    assert row.participation_level is ParticipationLevel.FINAL_CONTRIBUTION


def test_concrete_individual_award_row():
    row = InternationalHonor(**_base(
        honor_kind="individual_award", honor_code="top_scorer",
        placement=None, placement_status="not_applicable",
        participation_level="tournament_appearance", participation_level_status="observed",
        needs_review=False,
    ))
    assert row.honor_kind is HonorKind.INDIVIDUAL_AWARD
    assert row.honor_code == "top_scorer"
    assert row.placement is None
    assert row.placement_status is ValueStatus.NOT_APPLICABLE
    assert row.participation_level is ParticipationLevel.TOURNAMENT_APPEARANCE


# ---------------------------------------------------------------------------
# Omission of every required field (Part 3 §3-2 "Required" columns)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("field", [
    "canonical_player_id", "nation_code", "competition_code", "edition_year",
    "honor_kind", "honor_code", "needs_review",
])
def test_missing_required_field_rejected(field):
    data = _base()
    del data[field]
    with pytest.raises(ValidationError):
        InternationalHonor(**data)


@pytest.mark.parametrize("field", ["placement_status", "participation_level_status"])
def test_missing_required_status_rejected(field):
    # Required columns: the status must be present even when the value is None.
    data = _base()
    del data[field]
    with pytest.raises(ValidationError, match=f"{field} is required on every row"):
        InternationalHonor(**data)


# ---------------------------------------------------------------------------
# Identifiers (Part 1 §1, P-2a-1) and enums
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("bad_id", ["X00001", "P123456", "p00001"])
def test_bad_player_id_rejected(bad_id):
    with pytest.raises(ValidationError, match="invalid canonical_player_id"):
        InternationalHonor(**_base(canonical_player_id=bad_id))


@pytest.mark.parametrize("bad_nation", ["", "ENG LAND"])
def test_bad_nation_code_rejected(bad_nation):
    with pytest.raises(ValidationError, match="invalid nation_code"):
        InternationalHonor(**_base(nation_code=bad_nation))


@pytest.mark.parametrize("bad_code", ["lowercase", "1ABC", "A!B"])
def test_bad_competition_code_rejected(bad_code):
    with pytest.raises(ValidationError, match="invalid competition_code"):
        InternationalHonor(**_base(competition_code=bad_code))


@pytest.mark.parametrize("bad_kind", ["TEAM_PLACEMENT", "team placement", "award", ""])
def test_bad_honor_kind_rejected(bad_kind):
    with pytest.raises(ValidationError):
        InternationalHonor(**_base(honor_kind=bad_kind))


@pytest.mark.parametrize("bad_placement", ["champion", "third place", "", 5])
def test_bad_placement_token_rejected(bad_placement):
    with pytest.raises(ValidationError):
        InternationalHonor(**_base(placement=bad_placement, placement_status="observed"))


@pytest.mark.parametrize("bad_level", ["squad member", "SQUAD_MEMBER", "title_winner", 3])
def test_bad_participation_level_token_rejected(bad_level):
    with pytest.raises(ValidationError):
        InternationalHonor(**_base(participation_level=bad_level,
                                   participation_level_status="observed"))


@pytest.mark.parametrize("state_field", ["placement_status", "participation_level_status"])
@pytest.mark.parametrize("bad_state", ["vague", "observed "])
def test_bad_status_tokens_rejected(state_field, bad_state):
    with pytest.raises(ValidationError):
        InternationalHonor(**_base(**{state_field: bad_state}))


# ---------------------------------------------------------------------------
# edition_year (integer YYYY; implementation note: strict four-digit int)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("year", [1000, 1930, 2022, 9999])
def test_edition_year_accepted(year):
    row = InternationalHonor(**_base(edition_year=year))
    assert row.edition_year == year


@pytest.mark.parametrize("bad", [True, False, 2022.0, "2022", "", None])
def test_edition_year_rejects_bool_float_and_string(bad):
    with pytest.raises(ValidationError, match="edition_year must be a four-digit integer YYYY"):
        InternationalHonor(**_base(edition_year=bad))


@pytest.mark.parametrize("bad", [999, 10000, 0])
def test_edition_year_out_of_range_rejected(bad):
    with pytest.raises(ValidationError, match="edition_year must be between 1000 and 9999"):
        InternationalHonor(**_base(edition_year=bad))


# ---------------------------------------------------------------------------
# honor_code rule (§3-2; U-39: award vocabulary deferred — no token set enforced)
# ---------------------------------------------------------------------------

def test_team_placement_honor_code_fixed():
    row = InternationalHonor(**_base(honor_code="team_placement"))
    assert row.honor_code == "team_placement"


@pytest.mark.parametrize("code", ["individual_award", "top_scorer", "winner"])
def test_team_placement_rejects_other_honor_codes(code):
    with pytest.raises(ValidationError, match="honor_code must be 'team_placement' when honor_kind = team_placement"):
        InternationalHonor(**_base(honor_code=code))


@pytest.mark.parametrize("code", ["top_scorer", "best_player", "golden_glove", "award_1"])
def test_individual_award_honor_codes_accepted(code):
    row = InternationalHonor(**_base(
        honor_kind="individual_award", honor_code=code,
        placement_status="not_applicable"))
    assert row.honor_code == code


@pytest.mark.parametrize("kind", ["team_placement", "individual_award"])
def test_blank_honor_code_rejected(kind):
    with pytest.raises(ValidationError, match="honor_code must be a non-blank string"):
        InternationalHonor(**_base(honor_kind=kind, honor_code="   "))


# ---------------------------------------------------------------------------
# Individual-award placement hard rule (§3-2 table; P-3-6/P-3-7)
# ---------------------------------------------------------------------------

def test_individual_award_null_placement_with_not_applicable_accepted():
    row = InternationalHonor(**_base(
        honor_kind="individual_award", honor_code="best_player",
        placement=None, placement_status="not_applicable"))
    assert row.placement is None
    assert row.placement_status is ValueStatus.NOT_APPLICABLE


@pytest.mark.parametrize("value", Placement)
def test_individual_award_rejects_present_placement(value):
    with pytest.raises(ValidationError, match="individual_award rows leave placement NULL"):
        InternationalHonor(**_base(honor_kind="individual_award", honor_code="top_scorer",
                                   placement=value.value, placement_status="observed"))


@pytest.mark.parametrize("state", ["unknown", "not_tracked", "disputed"])
def test_individual_award_rejects_other_placement_states(state):
    with pytest.raises(ValidationError, match="individual_award rows require placement_status = 'not_applicable'"):
        InternationalHonor(**_base(honor_kind="individual_award", honor_code="top_scorer",
                                   placement=None, placement_status=state))


def test_team_placement_rows_not_restricted_to_null_placement():
    # The hard rule applies only to individual awards; a team-placement row may hold
    # any documented placement (or stay valueless as in the base row).
    row = InternationalHonor(**_base(placement="runner_up", placement_status="observed"))
    assert row.placement is Placement.RUNNER_UP


# ---------------------------------------------------------------------------
# Uniform pair rule on placement / participation_level (§2 + validate_value_state)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("value_field, value", [
    ("placement", "winner"),
    ("participation_level", "squad_member"),
])
def test_present_value_without_status_rejected(value_field, value):
    with pytest.raises(ValidationError, match=f"{value_field}_status is required when {value_field} is present"):
        InternationalHonor(**_base(**{value_field: value, f"{value_field}_status": None}))


@pytest.mark.parametrize("value_field", ["placement", "participation_level"])
def test_observed_with_null_value_rejected(value_field):
    # validate_value_state layer: observed requires a present value.
    with pytest.raises(ValidationError, match="requires a present value"):
        InternationalHonor(**_base(**{value_field: None, f"{value_field}_status": "observed"}))


@pytest.mark.parametrize("state", ["unknown", "not_tracked", "not_applicable"])
def test_valueless_state_with_present_placement_rejected(state):
    with pytest.raises(ValidationError, match="stores NULL only"):
        InternationalHonor(**_base(placement="winner", placement_status=state))


@pytest.mark.parametrize("state", ["unknown", "not_tracked", "not_applicable"])
def test_valueless_state_with_present_participation_level_rejected(state):
    with pytest.raises(ValidationError, match="stores NULL only"):
        InternationalHonor(**_base(participation_level="squad_member", participation_level_status=state))


@pytest.mark.parametrize("value_field, value", [
    ("placement", "runner_up"),
    ("participation_level", "final_appearance"),
])
def test_disputed_with_value_accepted(value_field, value):
    row = InternationalHonor(**_base(**{value_field: value, f"{value_field}_status": "disputed"}))
    assert getattr(row, value_field) is not None
    assert getattr(row, f"{value_field}_status") is ValueStatus.DISPUTED


# ---------------------------------------------------------------------------
# placement_note (free text; no status column — §3-2 table) and strict boolean
# ---------------------------------------------------------------------------

def test_blank_placement_note_normalized_to_none():
    row = InternationalHonor(**_base(placement_note="   "))
    assert row.placement_note is None


@pytest.mark.parametrize("raw, expected", [
    (True, True), (False, False), ("true", True), ("false", False)])
def test_needs_review_accepted_values(raw, expected):
    assert InternationalHonor(**_base(needs_review=raw)).needs_review is expected


@pytest.mark.parametrize("bad", [1, 0, "yes"])
def test_needs_review_rejects_ints_and_other_strings(bad):
    with pytest.raises(ValidationError):
        InternationalHonor(**_base(needs_review=bad))


# ---------------------------------------------------------------------------
# extra="forbid" (frozen row model; no invented columns)
# ---------------------------------------------------------------------------

def test_extra_column_rejected():
    # P-3-7: title status is derived, never stored — an invented column must fail.
    with pytest.raises(ValidationError):
        InternationalHonor(**_base(title_won=True))
