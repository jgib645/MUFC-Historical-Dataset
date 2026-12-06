"""Typed row model for external player-season statistics (DATA_DICTIONARY Part 10, dataset 32).

``ExternalSeasonStats`` — ``external_player_season_stats.csv``: one row per player, season,
competition group and source, holding the figures exactly as an outside source reports them
(first source: Wikipedia season and player pages). It is a cross-check table: the headline
statistics tables are not overwritten from it. Key
``(source, source_player_ref or source_player_name, season_id, competition_group)``.
Owner-requested 2026-12-05.

Each metric is a value + status + precision triple (Part 1 §2, D-05). ``canonical_player_id``
is filled only when the row was matched to exactly one dataset-1 player (``match_status``).
"""

from __future__ import annotations

from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, field_validator, model_validator

from src.schema.common import (
    Precision,
    ValueStatus,
    validate_metric,
    validate_player_id,
    validate_season_id,
)

_METRICS = ("appearances", "starts", "substitute_appearances", "goals", "yellow_cards", "red_cards")


class CompetitionGroup(str, Enum):
    """Competition groupings used by season statistics tables."""

    LEAGUE = "league"
    FA_CUP = "fa_cup"
    LEAGUE_CUP = "league_cup"
    EUROPE = "europe"
    OTHER = "other"
    NON_LEAGUE = "non_league"
    TOTAL = "total"


class MatchStatus(str, Enum):
    """Outcome of matching the source's player to dataset 1."""

    MATCHED = "matched"
    UNMATCHED = "unmatched"
    AMBIGUOUS = "ambiguous"


class SourcePageType(str, Enum):
    SEASON_PAGE = "season_page"
    PLAYER_PAGE = "player_page"


def _blank(value: Any) -> Any:
    if isinstance(value, str) and not value.strip():
        return None
    return value


class ExternalSeasonStats(BaseModel):
    """One source's statistics for one player, season and competition group."""

    model_config = ConfigDict(extra="forbid")

    canonical_player_id: Optional[str] = None
    match_status: MatchStatus
    source: str
    source_page_type: SourcePageType
    source_url: str
    source_player_ref: Optional[str] = None
    source_player_name: Optional[str] = None
    season_id: str
    competition_group: CompetitionGroup
    raw_competition_label: str
    appearances: Any = None
    appearances_status: ValueStatus
    appearances_precision: Optional[Precision] = None
    starts: Any = None
    starts_status: ValueStatus
    starts_precision: Optional[Precision] = None
    substitute_appearances: Any = None
    substitute_appearances_status: ValueStatus
    substitute_appearances_precision: Optional[Precision] = None
    goals: Any = None
    goals_status: ValueStatus
    goals_precision: Optional[Precision] = None
    yellow_cards: Any = None
    yellow_cards_status: ValueStatus
    yellow_cards_precision: Optional[Precision] = None
    red_cards: Any = None
    red_cards_status: ValueStatus
    red_cards_precision: Optional[Precision] = None
    needs_review: bool

    @field_validator("canonical_player_id", mode="before")
    @classmethod
    def _player(cls, value):
        value = _blank(value)
        return None if value is None else validate_player_id(value)

    @field_validator("season_id", mode="before")
    @classmethod
    def _season(cls, value):
        return validate_season_id(value)

    @field_validator("source", "source_url", "raw_competition_label", mode="before")
    @classmethod
    def _required_text(cls, value):
        value = _blank(value)
        if not isinstance(value, str):
            raise ValueError("required text field is missing")
        return value.strip()

    @field_validator("source_player_ref", "source_player_name", mode="before")
    @classmethod
    def _optional_text(cls, value):
        value = _blank(value)
        return None if value is None else str(value).strip()

    @model_validator(mode="after")
    def _check_row(self) -> "ExternalSeasonStats":
        if not self.source_url.startswith("https://"):
            raise ValueError("source_url must be an https URL")
        if self.source_player_ref is None and self.source_player_name is None:
            raise ValueError("source_player_ref or source_player_name is required")
        if (self.match_status is MatchStatus.MATCHED) != (self.canonical_player_id is not None):
            raise ValueError("canonical_player_id is present exactly when match_status is 'matched'")
        for name in _METRICS:
            value = _blank(getattr(self, name))
            if isinstance(value, str) and value.isdigit():
                value = int(value)
            v, _, p = validate_metric(value, getattr(self, f"{name}_status"), getattr(self, f"{name}_precision"))
            object.__setattr__(self, name, v)
            object.__setattr__(self, f"{name}_precision", p)
        a, s, sub = self.appearances, self.starts, self.substitute_appearances
        if a is not None and s is not None and sub is not None and a != s + sub:
            raise ValueError("appearances must equal starts + substitute_appearances when all three are present")
        return self
