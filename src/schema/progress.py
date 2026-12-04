"""Typed row model for the club competition progress dataset (DATA_DICTIONARY Part 5, extends SPEC §2.3 and §4.1).

``CompetitionProgress`` — dataset 14, ``mufc_competition_progress.csv`` (§5-1): one
row per club result in one competition in one season; key ``(season_id,
competition_code)`` (P-5-1). There is no player foreign key: the row joins to
``mufc_competition_stats.csv`` through its key. ``competition_format`` is set per
row because a competition's format changes by era (P-5-2).

Field names and declaration order follow the §5-1 table exactly. Value-state pairs
use :func:`src.schema.common.validate_value_state` under the uniform pair rule: a
present value requires its status; a present status is checked against the stored
value. ``progress_outcome_status`` and ``stage_reached_status`` are required on every
row — even when their values are null (e.g. None with 'unknown'). Per §2, a
``not_applicable`` or ``unknown`` stage/outcome is stored as NULL plus its status
token; those states are not members of the ``stage_reached`` / ``progress_outcome``
enums.

Cross-dataset rules (§5-2 rule 1 key uniqueness + FK to dataset 11, rule 4
champion↔honors agreement, rule 5 single-match trophy fixed values, rule 7 no
inference from players, rule 9 current-season ``in_progress``, rule 10 sources.csv
traceability) are out of scope for a single-row model. U-40/U-41: qualifying-round
and early-era stage tokens and round-by-round coverage are deferred to Stage 2+ — no
decision now.
"""

from __future__ import annotations

from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, field_validator, model_validator

from src.schema.common import (
    ValueStatus,
    validate_competition_code,
    validate_season_id,
    validate_value_state,
)


# ---------------------------------------------------------------------------
# Field-level normalization helpers (implementation choices where the
# dictionary is silent are noted in the module docstring / test suite)
# ---------------------------------------------------------------------------

def _blank_to_none(value: Any) -> Optional[str]:
    """Normalize ``None`` or blank/whitespace-only text to ``None``."""
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _strict_bool(value: Any, label: str) -> bool:
    """Strict boolean: a real ``bool`` or case-insensitive ``'true'``/``'false'`` only."""
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered == "true":
            return True
        if lowered == "false":
            return False
    raise ValueError(f"{label}: expected a boolean or 'true'/'false', got {value!r}")


class CompetitionFormat(str, Enum):
    """P-5-2 per-row competition formats; set on the edition that was played."""

    LEAGUE = "league"
    KNOCKOUT = "knockout"
    GROUP_AND_KNOCKOUT = "group_and_knockout"


class StageReached(str, Enum):
    """P-5-3 normalized stage scale, counted back from the final (§5-1).

    ``not_applicable`` and ``unknown`` are value states (Part 1 §2) stored as NULL
    plus a status token; they are not members of this enum. U-40: the qualifying /
    early-era tokens will be refined once Stage 2+ source reconnaissance lands — no
    decision now.
    """

    FINAL = "final"
    SEMI_FINAL = "semi_final"
    QUARTER_FINAL = "quarter_final"
    ROUND_OF_16 = "round_of_16"
    ROUND_OF_32 = "round_of_32"
    ROUND_OF_64 = "round_of_64"
    EARLIER_ROUND = "earlier_round"
    QUALIFYING = "qualifying"
    GROUP_STAGE = "group_stage"
    SECOND_GROUP_STAGE = "second_group_stage"
    LEAGUE_PHASE = "league_phase"
    KNOCKOUT_PLAY_OFF = "knockout_play_off"


class ProgressOutcome(str, Enum):
    """P-5-4 how the run ended (§5-1); kept separate from ``stage_reached``."""

    CHAMPION = "champion"
    RUNNER_UP = "runner_up"
    COMPLETED = "completed"
    ELIMINATED = "eliminated"
    WITHDRAWN = "withdrawn"
    ABANDONED_OR_VOID = "abandoned_or_void"
    IN_PROGRESS = "in_progress"
    NOT_ENTERED = "not_entered"


class CompetitionProgress(BaseModel):
    """One row of ``mufc_competition_progress.csv`` (dataset 14; Part 5 §5-1).

    Key ``(season_id, competition_code)`` (§5-1); a missing row is not evidence that
    the club did not enter — ``not_entered`` is a documented value, not an absence.
    ``progress_outcome_status`` and ``stage_reached_status`` are required on every
    row, even when their values are null. Cross-dataset rules (§5-2 rule 1 key
    uniqueness + FK to dataset 11, rule 4 honors agreement, rule 5 single-match
    trophy fixed values, rule 7 no inference from players, rule 9 current-season
    ``in_progress``, rule 10 source traceability) are out of scope for a
    single-row model.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    season_id: str
    competition_code: str
    competition_format: CompetitionFormat

    progress_outcome: Optional[ProgressOutcome] = None
    progress_outcome_status: Optional[ValueStatus] = None
    stage_reached: Optional[StageReached] = None
    stage_reached_status: Optional[ValueStatus] = None
    raw_stage_name: Optional[str] = None

    # Typed Any on purpose so raw bool/float inputs reach the row rules and are
    # rejected there with a clear message instead of being silently coerced.
    final_position: Any = None
    final_position_status: Optional[ValueStatus] = None
    league_participants: Any = None
    league_participants_status: Optional[ValueStatus] = None

    progress_note: Optional[str] = None
    needs_review: bool

    # --- field validators -----------------------------------------------------

    @field_validator("season_id")
    @classmethod
    def _check_season_id(cls, value):
        return validate_season_id(value)

    @field_validator("competition_code")
    @classmethod
    def _check_competition_code(cls, value):
        return validate_competition_code(value)

    @field_validator("raw_stage_name", "progress_note", mode="before")
    @classmethod
    def _blank_free_text(cls, value):
        return _blank_to_none(value)

    @field_validator("needs_review", mode="before")
    @classmethod
    def _strict_needs_review(cls, value, info):
        return _strict_bool(value, info.field_name)

    # --- row-level rules ---------------------------------------------------------

    @model_validator(mode="after")
    def _check_row_rules(self) -> "CompetitionProgress":
        errors: list[str] = []
        # 1. Value-state pairs (§2 uniform pair rule + validate_value_state).
        for value_field, status_field in (
            ("progress_outcome", "progress_outcome_status"),
            ("stage_reached", "stage_reached_status"),
            ("final_position", "final_position_status"),
            ("league_participants", "league_participants_status"),
        ):
            value = getattr(self, value_field)
            status = getattr(self, status_field)
            if value is not None and status is None:
                errors.append(f"{status_field} is required when {value_field} is present")
                continue
            if status is not None:
                try:
                    validate_value_state(value, status)
                except ValueError as exc:
                    errors.append(str(exc))

        # 2. Required status columns (§5-1): both must be present on every row —
        #    even when the value is null (e.g. None with 'unknown').
        for status_field in ("progress_outcome_status", "stage_reached_status"):
            if getattr(self, status_field) is None:
                errors.append(f"{status_field} is required on every row")

        # 3. §5-1: final_position / league_participants are positive integers when
        #    present (bools, floats, and zero rejected).
        for field in ("final_position", "league_participants"):
            value = getattr(self, field)
            if value is None:
                continue
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                errors.append(f"{field} must be a positive integer when present; got {value!r}")

        # 4. §5-2 rule 2 — format consistency (conditional on stored values).
        if self.competition_format is CompetitionFormat.LEAGUE:
            if not (self.stage_reached is None
                    and self.stage_reached_status is ValueStatus.NOT_APPLICABLE):
                errors.append("league rows leave stage_reached as not_applicable")
        elif self.final_position is None and self.final_position_status is not ValueStatus.NOT_APPLICABLE:
            errors.append(
                "non-league rows without a reported table position leave "
                "final_position as not_applicable"
            )

        # 5. §5-2 rule 3 — outcome consistency (fires on the stored value, whatever
        #    its status).
        if self.progress_outcome is ProgressOutcome.CHAMPION:
            if self.competition_format is CompetitionFormat.LEAGUE:
                if self.final_position != 1:
                    errors.append(
                        f"a league champion row requires final_position = 1; got {self.final_position!r}"
                    )
            elif self.stage_reached is not StageReached.FINAL:
                errors.append(
                    f"a non-league champion row requires stage_reached = final; got {self.stage_reached!r}"
                )
        elif self.progress_outcome is ProgressOutcome.RUNNER_UP:
            if self.stage_reached is not StageReached.FINAL:
                errors.append(f"runner_up rows require stage_reached = final; got {self.stage_reached!r}")
        elif (
            self.progress_outcome is ProgressOutcome.ELIMINATED
            and self.stage_reached is StageReached.FINAL
        ):
            errors.append("eliminated rows are not allowed with stage_reached = final")
        elif self.progress_outcome is ProgressOutcome.COMPLETED:
            if self.competition_format is not CompetitionFormat.LEAGUE:
                errors.append("'completed' is allowed only on league rows")
            else:
                position = self.final_position
                if position is None or isinstance(position, bool) \
                        or not isinstance(position, int) or position < 2:
                    errors.append(
                        f"a 'completed' league row requires final_position above 1; got {position!r}"
                    )
        elif (
            self.progress_outcome is ProgressOutcome.NOT_ENTERED
            and not (self.stage_reached is None
                     and self.stage_reached_status is ValueStatus.NOT_APPLICABLE)
        ):
            errors.append("'not_entered' rows require stage_reached as not_applicable")

        # 6. §5-1 final_position rule: at most league_participants when both exist.
        position = self.final_position
        participants = self.league_participants
        if (
            isinstance(position, int) and not isinstance(position, bool)
            and isinstance(participants, int) and not isinstance(participants, bool)
            and position > participants
        ):
            errors.append(
                f"final_position must be at most league_participants; got {position} of {participants}"
            )

        # 7. §5-2 rule 6 — counting back from the final: on a knockout or
        #    group_and_knockout row, where the number of rounds cannot be established
        #    (stage_reached unknown), needs_review must be true. League rows are not
        #    affected: rule 2 already forbids any stage other than not_applicable there.
        if self.competition_format in (CompetitionFormat.KNOCKOUT, CompetitionFormat.GROUP_AND_KNOCKOUT):
            if (self.stage_reached is None
                    and self.stage_reached_status is ValueStatus.UNKNOWN
                    and not self.needs_review):
                errors.append(
                    "an unknown stage on a knockout or group_and_knockout row requires needs_review = true"
                )

        if errors:
            raise ValueError("; ".join(errors))
        return self
