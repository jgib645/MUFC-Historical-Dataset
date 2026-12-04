"""Typed row model for the club squad membership dataset (DATA_DICTIONARY Part 6, extends SPEC §2.1 and §4.1).

``SquadMembership`` — dataset 15, ``mufc_squad_membership.csv`` (§6-1): one row per player-season documenting first-team squad membership; key ``(canonical_player_id, season_id)`` with an FK to dataset 1 (P-6-1). A row exists where a source documents the player as part of the first-team squad for the season — such a listing alone is enough. Membership never implies an appearance, a start or minutes (§2.1 requirements 1–3; P-6-2), and it creates no statistics row (P-2a-6); a missing row is not evidence that the player was not a member.

Field names and declaration order follow the §6-1 table exactly: six field entries, with the inclusions metric materialized as value + status + precision (D-05) and registration as value + status, giving nine columns. ``matchday_squad_inclusions_status`` is required on every row — even when its value is null (e.g. None with 'unknown'). A stored inclusions of 0 requires status ``zero`` and a present ``squad_note`` stating the circumstances (§6-2 rule 3 / P-6-4); missing evidence stays ``unknown``, never ``0`` (Part 1 §2). ``squad_registration`` is optional, held only where documented (P-6-5): under the uniform pair rule a present value requires its status and a present status is checked against the stored value via :func:`src.schema.common.validate_value_state`.

Cross-dataset rules are out of scope for a single-row model: §6-2 rule 1 (key uniqueness + FK to dataset 1, player record ``confirmed``/``candidate``, merged records redirect), rule 4 (inclusions ≥ exact seasonal appearances in ``mufc_seasonal_stats.csv`` — flags only, never auto-corrected), rule 5 (appearance without membership → coverage warning), rule 6 (``squad_member`` honors ↔ membership row), rule 7 (sources.csv traceability). §6-2 rule 2 is a no-inference policy rather than an enforceable row check.

UNDEFINED/AMBIGUOUS, documented here and in the test suite:
- Both ``squad_registration`` and its status may be NULL ("value NULL unless documented"); the dictionary does not require absence to be encoded as ``unknown`` + NULL — both encodings are accepted.
- The §6-1 Notes column states that provenance fields per Part 1 §3 apply to every row, but the table materializes no provenance columns for this dataset; none are added here (flagged for a later pass).

U-42 ("matches available for selection") and U-43 (competition-level inclusions / registration lists): no decision now — the model stays season-level with no catch-all fields.
"""

from __future__ import annotations

from enum import Enum
from typing import Any, Mapping, Optional

from pydantic import BaseModel, ConfigDict, field_validator, model_validator

from src.schema.common import (
    Precision,
    ValueStatus,
    validate_metric,
    validate_player_id,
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


class SquadRegistration(str, Enum):
    """§6-1 tokens for ``squad_registration``; held only where documented (P-6-5)."""

    REGISTERED = "registered"
    NOT_REGISTERED = "not_registered"


class SquadMembership(BaseModel):
    """One row of ``mufc_squad_membership.csv`` (dataset 15; Part 6 §6-1).

    Key ``(canonical_player_id, season_id)`` (§6-1); a missing row is not evidence that the player was not a member. ``matchday_squad_inclusions_status`` is required on every row even when its value is null. A stored inclusions of 0 requires status 'zero' and a present ``squad_note`` (§6-2 rule 3 / P-6-4). ``squad_registration`` is optional (P-6-5) under the uniform pair rule: a present value requires its status; a present status is checked against the stored value.

    Cross-dataset rules (§6-2 rules 1, 4, 5, 6, 7: key uniqueness + FK to dataset 1, appearances check, coverage warning, honors agreement, sources.csv traceability) are out of scope for a single-row model.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    canonical_player_id: str
    season_id: str

    # --- inclusions metric triple (D-05) ----------------------------------------

    # Typed Any on purpose so raw bool/float inputs reach the row rules and are
    # rejected there with a clear message instead of being silently coerced.
    matchday_squad_inclusions: Any = None
    matchday_squad_inclusions_status: Optional[ValueStatus] = None
    matchday_squad_inclusions_precision: Optional[Precision] = None

    # --- registration pair (P-6-5) ----------------------------------------------

    squad_registration: Optional[SquadRegistration] = None
    squad_registration_status: Optional[ValueStatus] = None

    squad_note: Optional[str] = None
    needs_review: bool

    # --- field validators --------------------------------------------------------

    @field_validator("canonical_player_id")
    @classmethod
    def _check_canonical_player_id(cls, value):
        return validate_player_id(value)

    @field_validator("season_id")
    @classmethod
    def _check_season_id(cls, value):
        return validate_season_id(value)

    @field_validator("squad_note", mode="before")
    @classmethod
    def _blank_squad_note(cls, value):
        return _blank_to_none(value)

    @field_validator("needs_review", mode="before")
    @classmethod
    def _strict_needs_review(cls, value, info):
        return _strict_bool(value, info.field_name)

    # --- row-level rules -----------------------------------------------------------

    @model_validator(mode="before")
    @classmethod
    def _normalize_inclusions(cls, data: Any) -> Any:
        """Normalize the inclusions triple when its status is present (D-05).

        Triples whose ``matchday_squad_inclusions_status`` is missing are left
        untouched; the row rules report them as required. Nothing is invented:
        unknown never becomes zero (§2).
        """
        if isinstance(data, Mapping) and data.get("matchday_squad_inclusions_status") is not None:
            value, status, precision = validate_metric(
                data.get("matchday_squad_inclusions"),
                data["matchday_squad_inclusions_status"],
                data.get("matchday_squad_inclusions_precision"),
            )
            result = dict(data)
            result["matchday_squad_inclusions"] = value
            result["matchday_squad_inclusions_status"] = status
            result["matchday_squad_inclusions_precision"] = precision
            return result
        return data

    @model_validator(mode="after")
    def _check_row_rules(self) -> "SquadMembership":
        errors: list[str] = []

        # 1. Inclusions status required on every row (§6-1), even when the value is null.
        if self.matchday_squad_inclusions_status is None:
            errors.append("matchday_squad_inclusions_status is required on every row")

        # 2. §6-2 rule 3 / P-6-4: a stored inclusions of 0 requires status 'zero'
        #    and a present squad_note stating the circumstances.
        if self.matchday_squad_inclusions == 0:
            if self.matchday_squad_inclusions_status is not ValueStatus.ZERO:
                errors.append("matchday_squad_inclusions of 0 requires status 'zero' (§6-2 rule 3)")
            if self.squad_note is None:
                errors.append(
                    "squad_note is required when matchday_squad_inclusions is zero (§6-2 rule 3 / P-6-4)"
                )

        # 3. Registration pair (§6-1 optional column + Part 1 §2 uniform pair rule).
        registration = self.squad_registration
        reg_status = self.squad_registration_status
        if registration is not None and reg_status is None:
            errors.append("squad_registration_status is required when squad_registration is present")
        elif reg_status is not None:
            try:
                validate_value_state(registration, reg_status)
            except ValueError as exc:
                errors.append(str(exc))

        if errors:
            raise ValueError("; ".join(errors))
        return self
