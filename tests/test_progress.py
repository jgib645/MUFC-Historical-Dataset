"""Tests for ``src/schema/progress.py`` — the typed row model for the club
competition progress dataset.

Authority: ``docs/DATA_DICTIONARY.md`` Part 5 (dataset 14, P-5-1 to P-5-8), all
OWNER-APPROVED 2026-11-13; extends SPEC §2.3 and §4.1. Field names and declaration
order follow the §5-1 table exactly. Value-state pairs use the uniform pair rule via
``common.validate_value_state`` (§2); ``progress_outcome_status`` and
``stage_reached_status`` are required on every row — even when their values are null.
Per §2, a ``not_applicable`` or ``unknown`` stage/outcome is stored as NULL plus its
status token; those states are not enum members of ``stage_reached`` /
``progress_outcome`` (tested explicitly).

Interpretive choices recorded here (implementation decisions where the dictionary is
silent): §5-2 rule 3 consistency checks fire on the stored value whatever its status
(a 'disputed' champion is still checked); "final_position above 1" means ≥ 2; a league
row's ``stage_reached`` must be exactly (None, not_applicable), so an 'unknown' stage
status on a league row is rejected; ``final_position_status`` /
``league_participants_status`` are optional per row — only the two status columns named
required in §5-1 plus the prompt ruling are required.

Cross-dataset rules (§5-2 rule 1 key uniqueness + FK to dataset 11, rule 4 honors
agreement, rule 5 single-match trophy fixed values, rule 7 no inference from players,
rule 9 current-season ``in_progress``, rule 10 source traceability) are out of scope
for a single-row model and are not tested here. All fixtures are synthetic — no real
competition data is used.
"""

import pytest
from pydantic import ValidationError

from src.schema.common import ValueStatus
from src.schema.progress import (
    CompetitionFormat,
    CompetitionProgress,
    ProgressOutcome,
    StageReached,
)


# ---------------------------------------------------------------------------
# Base rows: fully valueless valid rows; tests override fields as needed.
# ---------------------------------------------------------------------------

def _progress_base(**overrides):
    """A fully valueless valid LEAGUE row (stage NA per §5-1/§5-2 rule 2)."""
    data = {
        "season_id": "2022-23",
        "competition_code": "FIXTURE_CUP",
        "competition_format": CompetitionFormat.LEAGUE,
        "progress_outcome": None,
        "progress_outcome_status": ValueStatus.UNKNOWN,
        "stage_reached": None,
        "stage_reached_status": ValueStatus.NOT_APPLICABLE,
        "raw_stage_name": None,
        "final_position": None,
        "final_position_status": ValueStatus.UNKNOWN,
        "league_participants": None,
        "league_participants_status": None,
        "progress_note": None,
        "needs_review": False,
    }
    data.update(overrides)
    return data


def _knockout_base(**overrides):
    """A fully valueless valid KNOCKOUT row (stage unknown, position NA).

    ``needs_review`` is True because §5-2 rule 6 requires it on a knockout or
    group_and_knockout row whose stage is unknown.
    """
    data = _progress_base(
        competition_format=CompetitionFormat.KNOCKOUT,
        stage_reached_status=ValueStatus.UNKNOWN,
        final_position_status=ValueStatus.NOT_APPLICABLE,
        needs_review=True,
    )
    data.update(overrides)
    return data


# ---------------------------------------------------------------------------
# Field names and declaration order (dictionary column order, §5-1)
# ---------------------------------------------------------------------------

def test_progress_field_order():
    expected = (
        "season_id", "competition_code", "competition_format",
        "progress_outcome", "progress_outcome_status",
        "stage_reached", "stage_reached_status", "raw_stage_name",
        "final_position", "final_position_status",
        "league_participants", "league_participants_status",
        "progress_note", "needs_review",
    )
    assert tuple(CompetitionProgress.model_fields) == expected


# ---------------------------------------------------------------------------
# Valid rows: fully valueless (both formats) and concrete §5-1 examples
# ---------------------------------------------------------------------------

def test_blank_league_row_valid():
    row = CompetitionProgress(**_progress_base())
    assert row.progress_outcome is None and row.progress_outcome_status is ValueStatus.UNKNOWN
    assert row.stage_reached is None and row.stage_reached_status is ValueStatus.NOT_APPLICABLE
    assert row.raw_stage_name is None
    assert row.final_position is None and row.final_position_status is ValueStatus.UNKNOWN
    assert row.league_participants is None and row.league_participants_status is None
    assert row.progress_note is None
    assert row.needs_review is False


def test_blank_knockout_row_valid():
    row = CompetitionProgress(**_knockout_base())
    assert row.competition_format is CompetitionFormat.KNOCKOUT
    assert row.stage_reached is None and row.stage_reached_status is ValueStatus.UNKNOWN
    assert row.final_position is None and row.final_position_status is ValueStatus.NOT_APPLICABLE


def test_knockout_champion_example():
    # §5-1 illustrative mapping: "Won the final / champion" -> (final, champion).
    row = CompetitionProgress(**_knockout_base(
        progress_outcome="champion", progress_outcome_status="observed",
        stage_reached="final", stage_reached_status="observed"))
    assert row.progress_outcome is ProgressOutcome.CHAMPION
    assert row.stage_reached is StageReached.FINAL


def test_league_second_place_example():
    # §5-1 illustrative mapping: "League season, 2nd place" -> (NA stage, completed).
    row = CompetitionProgress(**_progress_base(
        progress_outcome="completed", progress_outcome_status="observed",
        final_position=2, final_position_status="observed",
        league_participants=22, league_participants_status="observed"))
    assert row.stage_reached is None and row.stage_reached_status is ValueStatus.NOT_APPLICABLE
    assert row.final_position == 2 and row.league_participants == 22


def test_knockout_semi_final_elimination_example():
    # §5-1 illustrative mapping: "Lost in the semi-finals" -> (semi_final, eliminated).
    row = CompetitionProgress(**_knockout_base(
        progress_outcome="eliminated", progress_outcome_status="observed",
        stage_reached="semi_final", stage_reached_status="observed",
        raw_stage_name="Semi-final, second leg"))
    assert row.stage_reached is StageReached.SEMI_FINAL
    assert row.progress_outcome is ProgressOutcome.ELIMINATED


# ---------------------------------------------------------------------------
# Every documented enum token accepted (P-5-2 formats; P-5-3 stages; §5-1 outcomes)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("token", [f.value for f in CompetitionFormat])
def test_all_documented_format_tokens_accepted(token):
    # League context keeps the stage/position constraints satisfied.
    if token == "league":
        row = CompetitionProgress(**_progress_base())
    else:
        row = CompetitionProgress(
            **_knockout_base(competition_format=token))
    assert row.competition_format is CompetitionFormat(token)


@pytest.mark.parametrize("token", [s.value for s in StageReached])
def test_all_documented_stage_tokens_accepted(token):
    row = CompetitionProgress(**_knockout_base(
        stage_reached=token, stage_reached_status="observed"))
    assert row.stage_reached is StageReached(token)


@pytest.mark.parametrize("token, base, overrides", [
    ("champion", _knockout_base, dict(stage_reached="final", stage_reached_status="observed")),
    ("runner_up", _knockout_base, dict(stage_reached="final", stage_reached_status="observed")),
    ("completed", _progress_base, dict(final_position=2, final_position_status="observed")),
    ("eliminated", _knockout_base, {}),
    ("withdrawn", _knockout_base, {}),
    ("abandoned_or_void", _progress_base, {}),
    ("in_progress", _progress_base, {}),
    ("not_entered", _progress_base, {}),
])
def test_all_documented_outcome_tokens_accepted(token, base, overrides):
    row = CompetitionProgress(**base(
        progress_outcome=token, progress_outcome_status="observed", **overrides))
    assert row.progress_outcome is ProgressOutcome(token)


# ---------------------------------------------------------------------------
# Omission of every required field (§5-1 "Required" columns + prompt ruling)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("field", ["season_id", "competition_code", "competition_format"])
def test_progress_missing_key_field_rejected(field):
    data = _progress_base()
    del data[field]
    with pytest.raises(ValidationError):
        CompetitionProgress(**data)


@pytest.mark.parametrize("field", ["progress_outcome_status", "stage_reached_status"])
def test_progress_missing_required_status_rejected(field):
    # Required columns: the status must be present even when the value is None.
    data = _progress_base()
    del data[field]
    with pytest.raises(ValidationError, match=f"{field} is required on every row"):
        CompetitionProgress(**data)


def test_progress_missing_needs_review_rejected():
    data = _progress_base()
    del data["needs_review"]
    with pytest.raises(ValidationError):
        CompetitionProgress(**data)


# ---------------------------------------------------------------------------
# Identifiers (Part 1 §1), enums, and status tokens
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("bad_season", ["2022-24", "22-23", "2022"])
def test_bad_season_rejected(bad_season):
    with pytest.raises(ValidationError, match="invalid season_id"):
        CompetitionProgress(**_progress_base(season_id=bad_season))


@pytest.mark.parametrize("bad_code", ["lowercase", "1ABC", "A!B"])
def test_bad_competition_code_rejected(bad_code):
    with pytest.raises(ValidationError, match="invalid competition_code"):
        CompetitionProgress(**_progress_base(competition_code=bad_code))


@pytest.mark.parametrize("bad", ["cup", "LEAGUE", "", "league phase"])
def test_bad_competition_format_rejected(bad):
    with pytest.raises(ValidationError):
        CompetitionProgress(**_progress_base(competition_format=bad))


@pytest.mark.parametrize("bad", ["captain", "CHAMPION", "", "reached the final"])
def test_bad_progress_outcome_rejected(bad):
    with pytest.raises(ValidationError):
        CompetitionProgress(**_progress_base(
            progress_outcome=bad, progress_outcome_status="observed"))


@pytest.mark.parametrize("bad", ["semifinal", "FINAL", "round of 16", "not_applicable", "unknown"])
def test_bad_stage_reached_rejected(bad):
    # not_applicable / unknown are value states (§2) stored as NULL + status —
    # they are not members of the stage enum.
    with pytest.raises(ValidationError):
        CompetitionProgress(**_knockout_base(stage_reached=bad, stage_reached_status="observed"))


@pytest.mark.parametrize("field", [
    "progress_outcome_status", "stage_reached_status",
    "final_position_status", "league_participants_status",
])
def test_bad_status_tokens_rejected(field):
    with pytest.raises(ValidationError):
        CompetitionProgress(**_progress_base(**{field: "vague"}))


# ---------------------------------------------------------------------------
# Required status columns and the uniform value-state pair rule (§2)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("state", ["unknown", "not_tracked", "not_applicable", "disputed"])
def test_progress_outcome_none_with_valueless_states_accepted(state):
    row = CompetitionProgress(**_progress_base(progress_outcome_status=state))
    assert row.progress_outcome is None and row.progress_outcome_status.value == state


@pytest.mark.parametrize("state", ["unknown", "not_tracked", "not_applicable", "disputed"])
def test_stage_reached_none_with_valueless_states_accepted(state):
    row = CompetitionProgress(**_knockout_base(stage_reached_status=state))
    assert row.stage_reached is None and row.stage_reached_status.value == state


@pytest.mark.parametrize("field, base", [
    ("progress_outcome", _progress_base),
    ("stage_reached", _knockout_base),
])
def test_observed_status_with_null_value_rejected(field, base):
    # validate_value_state layer: observed requires a present value.
    with pytest.raises(ValidationError, match="requires a present value"):
        CompetitionProgress(**base(**{field: None, f"{field}_status": "observed"}))


@pytest.mark.parametrize("field", ["progress_outcome", "stage_reached"])
def test_present_value_without_status_rejected(field):
    if field == "progress_outcome":
        data = _knockout_base(progress_outcome="eliminated", progress_outcome_status=None)
    else:
        data = _knockout_base(stage_reached="semi_final", stage_reached_status=None)
    with pytest.raises(ValidationError, match=f"{field}_status is required when {field} is present"):
        CompetitionProgress(**data)


@pytest.mark.parametrize("state", ["unknown", "not_tracked", "not_applicable"])
def test_valueless_state_with_present_outcome_rejected(state):
    with pytest.raises(ValidationError, match="stores NULL only"):
        CompetitionProgress(**_knockout_base(
            progress_outcome="champion", progress_outcome_status=state))


@pytest.mark.parametrize("state", ["unknown", "not_tracked", "not_applicable"])
def test_valueless_state_with_present_stage_rejected(state):
    with pytest.raises(ValidationError, match="stores NULL only"):
        CompetitionProgress(**_knockout_base(
            stage_reached="final", stage_reached_status=state))


# ---------------------------------------------------------------------------
# final_position / league_participants: positive integers (§5-1)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("field", ["final_position", "league_participants"])
@pytest.mark.parametrize("value, status", [
    (1, "observed"), (5, "observed"), (20, "calculated"), (3, "disputed"),
])
def test_positive_integer_values_accepted(field, value, status):
    row = CompetitionProgress(**_progress_base(**{field: value, f"{field}_status": status}))
    assert getattr(row, field) == value


@pytest.mark.parametrize("field", ["final_position", "league_participants"])
@pytest.mark.parametrize("bad", [True, 2.5, -3, 0])
def test_non_positive_or_non_integer_values_rejected(field, bad):
    with pytest.raises(ValidationError, match=f"{field} must be a positive integer"):
        CompetitionProgress(**_progress_base(**{field: bad, f"{field}_status": "observed"}))


@pytest.mark.parametrize("field", ["final_position", "league_participants"])
def test_present_metric_without_status_rejected(field):
    with pytest.raises(ValidationError, match=f"{field}_status is required when {field} is present"):
        CompetitionProgress(**_progress_base(**{field: 3, f"{field}_status": None}))


@pytest.mark.parametrize("field", ["final_position", "league_participants"])
@pytest.mark.parametrize("state", ["unknown", "not_tracked", "not_applicable"])
def test_valueless_state_with_present_metric_rejected(field, state):
    with pytest.raises(ValidationError, match="stores NULL only"):
        CompetitionProgress(**_progress_base(**{field: 3, f"{field}_status": state}))


@pytest.mark.parametrize("field", ["final_position", "league_participants"])
def test_zero_status_still_rejected_for_positions(field):
    # §5-1: both are positive integers — a 'zero' status storing 0 is not valid here.
    with pytest.raises(ValidationError, match=f"{field} must be a positive integer"):
        CompetitionProgress(**_progress_base(**{field: 0, f"{field}_status": "zero"}))


# ---------------------------------------------------------------------------
# §5-2 rule 2 — format consistency (conditional on stored values)
# ---------------------------------------------------------------------------

def test_league_row_with_stage_value_rejected():
    with pytest.raises(ValidationError, match="league rows leave stage_reached as not_applicable"):
        CompetitionProgress(**_progress_base(
            stage_reached="round_of_16", stage_reached_status="observed"))


@pytest.mark.parametrize("state", ["unknown", "not_tracked", "disputed"])
def test_league_row_stage_must_be_not_applicable(state):
    with pytest.raises(ValidationError, match="league rows leave stage_reached as not_applicable"):
        CompetitionProgress(**_progress_base(stage_reached_status=state))


@pytest.mark.parametrize("status", [ValueStatus.UNKNOWN, None])
def test_non_league_row_without_position_requires_na(status):
    with pytest.raises(ValidationError,
                       match="non-league rows without a reported table position leave final_position as not_applicable"):
        CompetitionProgress(**_knockout_base(final_position_status=status))


def test_group_and_knockout_row_with_table_position_accepted():
    # §5-2 rule 2: non-league rows may carry a position when the source reports one.
    row = CompetitionProgress(**_progress_base(
        competition_format=CompetitionFormat.GROUP_AND_KNOCKOUT,
        stage_reached="league_phase", stage_reached_status="observed",
        final_position=3, final_position_status="observed",
        league_participants=10, league_participants_status="observed"))
    assert row.stage_reached is StageReached.LEAGUE_PHASE
    assert row.final_position == 3 and row.league_participants == 10


# ---------------------------------------------------------------------------
# §5-2 rule 3 — outcome consistency (passing and failing cases)
# ---------------------------------------------------------------------------

def test_champion_league_position_one_accepted():
    row = CompetitionProgress(**_progress_base(
        progress_outcome="champion", progress_outcome_status="observed",
        final_position=1, final_position_status="observed"))
    assert row.progress_outcome is ProgressOutcome.CHAMPION


@pytest.mark.parametrize("position", [None, 2])
def test_champion_league_wrong_position_rejected(position):
    data = _progress_base(progress_outcome="champion", progress_outcome_status="observed")
    if position is not None:
        data.update(final_position=position, final_position_status="observed")
    with pytest.raises(ValidationError, match="a league champion row requires final_position = 1"):
        CompetitionProgress(**data)


def test_champion_non_league_without_final_rejected():
    with pytest.raises(ValidationError, match="a non-league champion row requires stage_reached = final"):
        CompetitionProgress(**_knockout_base(
            progress_outcome="champion", progress_outcome_status="observed"))


def test_champion_rule_fires_regardless_of_status():
    # The consistency check fires on the stored value; a 'disputed' champion is still checked.
    with pytest.raises(ValidationError, match="a non-league champion row requires stage_reached = final"):
        CompetitionProgress(**_knockout_base(
            progress_outcome="champion", progress_outcome_status="disputed"))


def test_runner_up_with_final_accepted():
    row = CompetitionProgress(**_knockout_base(
        progress_outcome="runner_up", progress_outcome_status="observed",
        stage_reached="final", stage_reached_status="observed"))
    assert row.progress_outcome is ProgressOutcome.RUNNER_UP


@pytest.mark.parametrize("stage", [None, "semi_final"])
def test_runner_up_without_final_rejected(stage):
    data = _knockout_base(progress_outcome="runner_up", progress_outcome_status="observed")
    if stage is not None:
        data.update(stage_reached=stage, stage_reached_status="observed")
    with pytest.raises(ValidationError, match="runner_up rows require stage_reached = final"):
        CompetitionProgress(**data)


def test_eliminated_not_allowed_with_final():
    with pytest.raises(ValidationError, match="eliminated rows are not allowed with stage_reached = final"):
        CompetitionProgress(**_knockout_base(
            progress_outcome="eliminated", progress_outcome_status="observed",
            stage_reached="final", stage_reached_status="observed"))


def test_completed_non_league_rejected():
    with pytest.raises(ValidationError, match="'completed' is allowed only on league rows"):
        CompetitionProgress(**_knockout_base(
            progress_outcome="completed", progress_outcome_status="observed"))


@pytest.mark.parametrize("position", [None, 1])
def test_completed_league_requires_position_above_one(position):
    data = _progress_base(progress_outcome="completed", progress_outcome_status="observed")
    if position is not None:
        data.update(final_position=position, final_position_status="observed")
    with pytest.raises(ValidationError, match="a 'completed' league row requires final_position above 1"):
        CompetitionProgress(**data)


def test_not_entered_with_stage_na_accepted():
    # The league base already carries stage (None, not_applicable).
    row = CompetitionProgress(**_progress_base(
        progress_outcome="not_entered", progress_outcome_status="observed"))
    assert row.progress_outcome is ProgressOutcome.NOT_ENTERED


def test_not_entered_with_stage_rejected():
    with pytest.raises(ValidationError, match="'not_entered' rows require stage_reached as not_applicable"):
        CompetitionProgress(**_knockout_base(
            progress_outcome="not_entered", progress_outcome_status="observed"))


# ---------------------------------------------------------------------------
# §5-2 rule 6 — an unknown stage on a knockout or group_and_knockout row
# requires needs_review = true (league rows are excluded: rule 2 already
# forbids any stage other than not_applicable there)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("fmt", [CompetitionFormat.KNOCKOUT, CompetitionFormat.GROUP_AND_KNOCKOUT])
def test_unknown_stage_with_needs_review_true_accepted(fmt):
    row = CompetitionProgress(**_knockout_base(competition_format=fmt))
    assert row.stage_reached is None and row.stage_reached_status is ValueStatus.UNKNOWN
    assert row.needs_review is True


@pytest.mark.parametrize("fmt", [CompetitionFormat.KNOCKOUT, CompetitionFormat.GROUP_AND_KNOCKOUT])
def test_unknown_stage_with_needs_review_false_rejected(fmt):
    with pytest.raises(ValidationError, match="requires needs_review = true"):
        CompetitionProgress(**_knockout_base(competition_format=fmt, needs_review=False))


@pytest.mark.parametrize("state", ["not_tracked", "disputed"])
def test_other_valueless_stage_states_do_not_require_review(state):
    # Rule 6 fires only on 'unknown'; the other valueless states keep prior behavior.
    row = CompetitionProgress(**_knockout_base(stage_reached_status=state, needs_review=False))
    assert row.stage_reached is None and row.needs_review is False


def test_known_stage_does_not_require_review():
    # A known stage means the number of rounds can be established; no flag needed.
    row = CompetitionProgress(**_knockout_base(
        stage_reached="semi_final", stage_reached_status="observed", needs_review=False))
    assert row.stage_reached is StageReached.SEMI_FINAL and row.needs_review is False


def test_league_row_with_unknown_stage_still_rejected_by_rule_two():
    # The league exclusion of rule 6: an unknown stage on a league row is rejected
    # by rule 2, not accepted under rule 6.
    with pytest.raises(ValidationError, match="league rows leave stage_reached as not_applicable"):
        CompetitionProgress(**_progress_base(stage_reached_status=ValueStatus.UNKNOWN))


# ---------------------------------------------------------------------------
# §5-1 final_position rule: at most league_participants when both exist
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("position, participants", [(2, 2), (5, 22)])
def test_position_within_participants_accepted(position, participants):
    row = CompetitionProgress(**_progress_base(
        final_position=position, final_position_status="observed",
        league_participants=participants, league_participants_status="observed"))
    assert row.final_position == position and row.league_participants == participants


def test_position_above_participants_rejected():
    with pytest.raises(ValidationError, match="final_position must be at most league_participants"):
        CompetitionProgress(**_progress_base(
            final_position=3, final_position_status="observed",
            league_participants=2, league_participants_status="observed"))


# ---------------------------------------------------------------------------
# Free-text normalization (raw_stage_name, progress_note) and strict booleans
# ---------------------------------------------------------------------------

def test_blank_raw_stage_name_normalized_to_none():
    assert CompetitionProgress(**_progress_base(raw_stage_name="   ")).raw_stage_name is None


def test_blank_progress_note_normalized_to_none():
    assert CompetitionProgress(**_progress_base(progress_note="  \n ")).progress_note is None


def test_nonblank_free_text_kept():
    row = CompetitionProgress(**_progress_base(
        raw_stage_name="Quarter-final, first leg", progress_note="third-place play-off"))
    assert row.raw_stage_name == "Quarter-final, first leg"
    assert row.progress_note == "third-place play-off"


@pytest.mark.parametrize("raw, expected", [
    ("true", True), ("false", False), (True, True), (False, False)])
def test_needs_review_accepted_values(raw, expected):
    assert CompetitionProgress(**_progress_base(needs_review=raw)).needs_review is expected


@pytest.mark.parametrize("bad", [1, 0, "yes", None])
def test_needs_review_rejects_other_values(bad):
    with pytest.raises(ValidationError):
        CompetitionProgress(**_progress_base(needs_review=bad))


# ---------------------------------------------------------------------------
# extra="forbid" (frozen row model; no invented columns)
# ---------------------------------------------------------------------------

def test_extra_column_rejected():
    with pytest.raises(ValidationError):
        CompetitionProgress(**_progress_base(points_scored=58))
