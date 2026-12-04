"""Typed row model for player match appearances (DATA_DICTIONARY Part 9, dataset 31).

``MatchAppearance`` — ``mufc_match_appearances.csv``: one row per player per competitive
first-team match in which the player took part (started, or came on as a substitute).
Key ``(match_id, canonical_player_id)``; FKs to ``mufc_matches.csv`` (Part 7) and
dataset 1. Owner-approved 2026-12-04.

Rules checked on a single row:
- ``role`` is ``starter`` or ``substitute``; ``sub_on_minute`` only for substitutes.
- ``goals`` is a non-negative integer (own goals excluded, P-2a-13).
- ``minutes`` follows Part 1 value states: a value needs ``calculated`` or ``observed``;
  ``unknown`` stores NULL. Precision ``at_least`` marks a match whose length may have
  been longer than assumed (possible extra time).
Cross-dataset rules (key uniqueness, FKs, sums matching dataset 2) are checked by the build.
"""

from __future__ import annotations

import re
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, field_validator, model_validator

from src.schema.common import (
    Precision,
    ValueStatus,
    validate_competition_code,
    validate_metric,
    validate_player_id,
    validate_season_id,
)

_MATCH_ID_RE = re.compile(r"^M[0-9]{5,}$")


class MatchRole(str, Enum):
    """How the player took part in the match."""

    STARTER = "starter"
    SUBSTITUTE = "substitute"


def _blank_to_none(value: Any) -> Any:
    if isinstance(value, str) and not value.strip():
        return None
    return value


def _non_negative_int(value: Any, name: str, allow_none: bool) -> Optional[int]:
    value = _blank_to_none(value)
    if value is None:
        if allow_none:
            return None
        raise ValueError(f"{name} is required")
    if isinstance(value, bool) or not isinstance(value, int):
        if isinstance(value, str) and re.fullmatch(r"[0-9]+", value):
            return int(value)
        raise ValueError(f"{name} must be a non-negative integer; got {value!r}")
    if value < 0:
        raise ValueError(f"{name} must be non-negative")
    return value


class MatchAppearance(BaseModel):
    """One player's participation in one match (dataset 31)."""

    model_config = ConfigDict(extra="forbid", use_enum_values=False)

    match_id: str
    canonical_player_id: str
    season_id: str
    competition_code: str
    role: MatchRole
    shirt_number: Optional[str] = None
    goals: Any
    sent_off: bool
    substitution_detail: Optional[str] = None
    sub_on_minute: Any = None
    minutes: Any = None
    minutes_status: ValueStatus
    minutes_precision: Optional[Precision] = None

    @field_validator("match_id", mode="before")
    @classmethod
    def _check_match_id(cls, value):
        if not isinstance(value, str) or not _MATCH_ID_RE.match(value):
            raise ValueError(f"match_id must look like M00001; got {value!r}")
        return value

    @field_validator("canonical_player_id", mode="before")
    @classmethod
    def _check_player(cls, value):
        return validate_player_id(value)

    @field_validator("season_id", mode="before")
    @classmethod
    def _check_season(cls, value):
        return validate_season_id(value)

    @field_validator("competition_code", mode="before")
    @classmethod
    def _check_comp(cls, value):
        return validate_competition_code(value)

    @field_validator("shirt_number", "substitution_detail", mode="before")
    @classmethod
    def _blank_text(cls, value):
        value = _blank_to_none(value)
        return None if value is None else str(value).strip()

    @field_validator("goals", mode="before")
    @classmethod
    def _check_goals(cls, value):
        return _non_negative_int(value, "goals", allow_none=False)

    @field_validator("sub_on_minute", mode="before")
    @classmethod
    def _check_sub_minute(cls, value):
        return _non_negative_int(value, "sub_on_minute", allow_none=True)

    @model_validator(mode="after")
    def _check_row(self) -> "MatchAppearance":
        if self.sub_on_minute is not None and self.role is not MatchRole.SUBSTITUTE:
            raise ValueError("sub_on_minute applies only to substitutes")
        if self.minutes_status not in (ValueStatus.CALCULATED, ValueStatus.OBSERVED,
                                       ValueStatus.UNKNOWN, ValueStatus.ZERO, ValueStatus.DISPUTED):
            raise ValueError(f"minutes_status {self.minutes_status.value!r} is not allowed for a played match")
        minutes = _blank_to_none(self.minutes)
        if isinstance(minutes, str) and re.fullmatch(r"[0-9]+", minutes):
            minutes = int(minutes)
        value, _, precision = validate_metric(minutes, self.minutes_status, self.minutes_precision)
        object.__setattr__(self, "minutes", value)
        object.__setattr__(self, "minutes_precision", precision)
        if value is not None and value > 130:
            raise ValueError("minutes above 130 are not plausible for one match")
        return self
