"""Typed row model for dataset 8, ``international_honors.csv`` (DATA_DICTIONARY Part 3 §3-2).

One row = one player's association with one national-team honor: either the nation's final placement in an edition of a national-team tournament or an individual award given to the player (§3-2; P-3-6). Key ``(canonical_player_id, nation_code, competition_code, edition_year, honor_code)`` (P-3-6); ``honor_code`` is exactly ``"team_placement"`` on team-placement rows and a non-blank award identifier on individual-award rows. The set of award identifiers is not defined yet (U-39), so no token vocabulary is enforced here — nothing is invented.

Title-winning status is derived, never stored: it equals a ``team_placement`` row with ``placement = winner``; an individual award never implies a title (P-3-7). Field names and declaration order follow the dictionary table exactly (§3-2 lines 651–662). Value-state pairs use :func:`src.schema.common.validate_value_state` under the uniform pair rule: a present value requires its status; a present status is checked against the stored value. ``placement_status`` and ``participation_level_status`` are required on every row — even when the value is absent (e.g. None with 'unknown'). Individual-award rows leave ``placement`` NULL with ``placement_status = not_applicable`` (§3-2 table); team-placement rows carry no further kind-specific restriction.

Implementation notes:
- ``edition_year`` reads "integer (YYYY)" literally: an explicit integer in 1000–9999; booleans, floats and strings are rejected by a before-validator.
- ``_blank_to_none`` / ``_strict_bool`` are local copies (the shared ``common`` module intentionally does not provide them; see ``titles.py``).
- Cross-dataset rules — FK to dataset 1 for ``canonical_player_id``, ``nation_code`` matching the player's rows in ``international_careers.csv`` where one exists, ``competition_code`` referencing a ``competitions.csv`` row with ``participant_type = national_team`` (P-3-9), and key uniqueness per P-3-6 — are out of scope for this single-row model.
"""

from __future__ import annotations

from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, field_validator, model_validator

from src.schema.common import (
    ValueStatus,
    validate_competition_code,
    validate_nation_code,
    validate_player_id,
    validate_value_state,
)


# ---------------------------------------------------------------------------
# Field-level normalization helpers (local copies; see titles.py precedent)
# ---------------------------------------------------------------------------

def _blank_to_none(value: Any) -> Optional[str]:
    """Normalize ``None`` or blank/whitespace-only text to ``None``."""
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _strict_bool(value: Any, label: str) -> Optional[bool]:
    """Strict boolean: a real ``bool`` or case-insensitive ``'true'``/``'false'`` only."""
    if value is None:
        return None
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered == "true":
            return True
        if lowered == "false":
            return False
    raise ValueError(f"{label}: expected a boolean or 'true'/'false', got {value!r}")


class HonorKind(str, Enum):
    """§3-2 ``honor_kind``: the nation's final placement vs an award given to the player."""

    TEAM_PLACEMENT = "team_placement"
    INDIVIDUAL_AWARD = "individual_award"


class Placement(str, Enum):
    """§3-2 ``placement`` tokens; ``winner`` is a title win (P-3-7)."""

    WINNER = "winner"
    RUNNER_UP = "runner_up"
    THIRD_PLACE = "third_place"
    OTHER = "other"


class ParticipationLevel(str, Enum):
    """§3-2 ``participation_level`` ordered levels (P-3-8; mirrors P-2c-3).

    The highest documented level; each level implies those below it. Never set from a tournament title alone (§2.4 rule 8).
    """

    SQUAD_MEMBER = "squad_member"
    TOURNAMENT_APPEARANCE = "tournament_appearance"
    FINAL_APPEARANCE = "final_appearance"
    FINAL_CONTRIBUTION = "final_contribution"


class InternationalHonor(BaseModel):
    """One row of ``international_honors.csv`` (dataset 8; Part 3 §3-2).

    Key ``(canonical_player_id, nation_code, competition_code, edition_year, honor_code)``
    (P-3-6). ``placement_status`` and ``participation_level_status`` are required on
    every row — even when the value is absent. Cross-dataset rules (FK to dataset 1,
    ``nation_code`` matching against ``international_careers.csv``, national-team
    competition per P-3-9, key uniqueness) are out of scope for this single-row model.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    canonical_player_id: str
    nation_code: str
    competition_code: str
    edition_year: int
    honor_kind: HonorKind
    honor_code: str
    placement: Optional[Placement] = None
    placement_status: Optional[ValueStatus] = None
    placement_note: Optional[str] = None
    participation_level: Optional[ParticipationLevel] = None
    participation_level_status: Optional[ValueStatus] = None
    needs_review: bool

    # --- field validators -----------------------------------------------------

    @field_validator("canonical_player_id")
    @classmethod
    def _check_canonical_player_id(cls, value):
        return validate_player_id(value)

    @field_validator("nation_code")
    @classmethod
    def _check_nation_code(cls, value):
        return validate_nation_code(value)

    @field_validator("competition_code")
    @classmethod
    def _check_competition_code(cls, value):
        return validate_competition_code(value)

    @field_validator("edition_year", mode="before")
    @classmethod
    def _strict_edition_year(cls, value):
        """``integer (YYYY)``: explicit four-digit integer 1000–9999; booleans/floats/strings rejected."""
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError(f"edition_year must be a four-digit integer YYYY; got {value!r}")
        if not 1000 <= value <= 9999:
            raise ValueError(f"edition_year must be between 1000 and 9999 (YYYY); got {value!r}")
        return value

    @field_validator("honor_code", mode="before")
    @classmethod
    def _check_honor_code(cls, value):
        """Key component: non-blank string; kind-specific rule is checked row-level."""
        if not isinstance(value, str) or value.strip() == "":
            raise ValueError(f"honor_code must be a non-blank string; got {value!r}")
        return value

    @field_validator("placement_note", mode="before")
    @classmethod
    def _blank_placement_note(cls, value):
        return _blank_to_none(value)

    @field_validator("needs_review", mode="before")
    @classmethod
    def _strict_needs_review(cls, value, info):
        return _strict_bool(value, info.field_name)

    # --- row-level rules ---------------------------------------------------------

    @model_validator(mode="after")
    def _check_row_rules(self) -> "InternationalHonor":
        errors: list[str] = []
        # 1. Honor-code rule (§3-2): team-placement rows carry honor_code exactly
        #    "team_placement"; individual awards keep their (non-blank) identifier —
        #    the vocabulary itself is deferred to U-39, so no token set is enforced.
        if self.honor_kind is HonorKind.TEAM_PLACEMENT and self.honor_code != "team_placement":
            errors.append("honor_code must be 'team_placement' when honor_kind = team_placement")
        # 2. Individual-award rows (§3-2 table; P-3-6/P-3-7): placement NULL with
        #    status exactly not_applicable. Team-placement rows are unrestricted here.
        if self.honor_kind is HonorKind.INDIVIDUAL_AWARD:
            if self.placement is not None:
                errors.append("individual_award rows leave placement NULL")
            if self.placement_status is not ValueStatus.NOT_APPLICABLE:
                errors.append("individual_award rows require placement_status = 'not_applicable'")
        # 3. Value-state pairs (§2 uniform pair rule + validate_value_state).
        for value_field, status_field in (
            ("placement", "placement_status"),
            ("participation_level", "participation_level_status"),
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
        # 4. Required columns (dictionary): both status siblings must be present on
        #    every row — even when the value is absent (e.g. None with 'unknown').
        for status_field in ("placement_status", "participation_level_status"):
            if getattr(self, status_field) is None:
                errors.append(f"{status_field} is required on every row")
        if errors:
            raise ValueError("; ".join(errors))
        return self
