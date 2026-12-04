"""Typed model for ``competitions.csv`` (Part 2a of the dictionary).

Field names equal the backticked column names in ``docs/DATA_DICTIONARY.md``
rows 238–247, in that order. A row without a known start season is not yet
creatable (row 246): ``valid_from`` is required and carries no status sibling;
``valid_to`` is optional and must not start before ``valid_from`` by start year.

Scope cross-rules: league → domestic only; cup/other → any scope;
preseason_trophy → domestic or european; category absent → permissive (the row
is accepted as-is). P-2a-4 edition overlap is a cross-row check and is not
enforced here (note-only, reported in the completion report). The U-9 family
key has no defined column and is not modeled. ``raw_competition_name`` accepts
either a pipe-separated string or a list; items are stripped, must be
non-empty, and exact duplicates within one row are rejected (case sensitivity
of duplicate comparison is unspecified — exact match used).
"""

from __future__ import annotations

import re
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, field_validator, model_validator

from src.schema.common import (
    ValueStatus,
    validate_competition_code,
    validate_season_id,
    validate_value_state,
)


class CompetitionCategory(str, Enum):
    LEAGUE = "league"
    CUP = "cup"
    PRESEASON_TROPHY = "preseason_trophy"
    OTHER = "other"


class CompetitionScope(str, Enum):
    DOMESTIC = "domestic"
    EUROPEAN = "european"
    INTERNATIONAL = "international"


class ParticipantType(str, Enum):
    CLUB = "club"
    NATIONAL_TEAM = "national_team"


_SEASON_RE = re.compile(r"^([0-9]{4})-([0-9]{2})$")


def _blank_to_none(value: Any) -> Optional[str]:
    """Normalize ``None`` or blank/whitespace-only text to ``None``."""
    if value is None:
        return None
    text = str(value).strip()
    return text or None


class Competition(BaseModel):
    """One row of ``competitions.csv`` (dictionary rows 238–247)."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    competition_code: str
    raw_competition_name: list[str]
    normalized_competition_name: str
    competition_category: Optional[CompetitionCategory] = None
    competition_category_status: Optional[ValueStatus] = None
    competition_scope: CompetitionScope
    participant_type: ParticipantType
    edition_title: Optional[str] = None
    edition_title_status: Optional[ValueStatus] = None
    governing_body: Optional[str] = None
    governing_body_status: Optional[ValueStatus] = None
    valid_from: str
    valid_to: Optional[str] = None

    # --- field-level validation ---------------------------------------------

    @field_validator("competition_code")
    @classmethod
    def _check_competition_code(cls, value):
        return validate_competition_code(value)

    @field_validator("raw_competition_name", mode="before")
    @classmethod
    def _split_raw_names(cls, value):
        if value is None:
            raise ValueError("raw_competition_name: required (>=1 item)")
        if isinstance(value, str):
            parts = [part.strip() for part in value.split("|")]
        elif isinstance(value, list):
            parts = [str(part).strip() for part in value]
        else:
            raise ValueError(
                "raw_competition_name: expected a pipe-separated string or a "
                f"list; got {type(value).__name__}"
            )
        if not parts or any(part == "" for part in parts):
            raise ValueError("raw_competition_name: every item must be non-empty")
        seen = set()
        for part in parts:
            if part in seen:
                raise ValueError(
                    f"raw_competition_name: duplicate item within one row {part!r}"
                )
            seen.add(part)
        return parts

    @field_validator("normalized_competition_name", mode="before")
    @classmethod
    def _check_normalized_name(cls, value):
        text = _blank_to_none(value)
        if text is None:
            raise ValueError(
                "normalized_competition_name: required and must be non-empty"
            )
        return text

    @field_validator("competition_category", mode="before")
    @classmethod
    def _blank_category_to_none(cls, value):
        # Blank/None category is accepted (absent); the pair rule then requires
        # no status either.
        if isinstance(value, str) and value.strip() == "":
            return None
        return value

    @field_validator("edition_title", "governing_body", mode="before")
    @classmethod
    def _blank_pairs_to_none(cls, value):
        return _blank_to_none(value)

    @field_validator("valid_from", mode="before")
    @classmethod
    def _check_valid_from(cls, value):
        text = _blank_to_none(value)
        if text is None:
            raise ValueError(
                "valid_from: required (a row without a known start season "
                "is not yet creatable)"
            )
        return validate_season_id(text)

    @field_validator("valid_to", mode="before")
    @classmethod
    def _check_valid_to(cls, value):
        text = _blank_to_none(value)
        if text is None:
            return None
        return validate_season_id(text)

    # --- row-level rules -----------------------------------------------------

    @model_validator(mode="after")
    def _check_row_rules(self) -> "Competition":
        # Uniform value-state pair rule (same policy as the player model).
        for value, status, label in (
            (self.competition_category, self.competition_category_status, "competition_category"),
            (self.edition_title, self.edition_title_status, "edition_title"),
            (self.governing_body, self.governing_body_status, "governing_body"),
        ):
            if value is not None and status is None:
                raise ValueError(f"{label}: a present value requires {label}_status")
            if value is not None or status is not None:
                validate_value_state(value, status)

        # Scope cross-rule (league/cup/preseason_trophy/other; absent category
        # is permissive).
        if self.competition_category is CompetitionCategory.LEAGUE:
            if self.competition_scope is not CompetitionScope.DOMESTIC:
                raise ValueError(
                    "league competitions must have scope 'domestic' "
                    f"(got {self.competition_scope.value!r})"
                )
        elif (
            self.competition_category is CompetitionCategory.PRESEASON_TROPHY
            and self.competition_scope not in (CompetitionScope.DOMESTIC, CompetitionScope.EUROPEAN)
        ):
            raise ValueError(
                "preseason_trophy competitions must have scope 'domestic' or "
                f"'european' (got {self.competition_scope.value!r})"
            )

        # valid_to may not start before valid_from, compared by start year.
        if self.valid_to is not None:
            from_year = int(_SEASON_RE.match(self.valid_from).group(1))
            to_year = int(_SEASON_RE.match(self.valid_to).group(1))
            if to_year < from_year:
                raise ValueError(
                    f"valid_to {self.valid_to!r} starts before valid_from "
                    f"{self.valid_from!r}"
                )

        return self
