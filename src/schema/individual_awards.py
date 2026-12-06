"""Typed row models for the individual awards datasets (DATA_DICTIONARY Part 11).

Authority: ``docs/DATA_DICTIONARY.md`` Part 11 (proposed 2026-12-05, awaiting owner
approval). Models, one per published file:

- ``AwardType``          — dataset 33, ``mufc_award_types.csv`` (§11-1)
- ``AwardRecord``        — dataset 34, ``mufc_individual_awards.csv`` (§11-2)
- ``PlayerOfTheMatch``   — dataset 35, ``mufc_player_of_the_match.csv`` (§11-3)
- ``AwardCoverage``      — dataset 36, ``mufc_award_coverage.csv`` (§11-4)

Cross-row and cross-dataset rules (§11-5: key uniqueness, foreign keys to players,
staff, matches and award types) are checked by the build, not by these models.
"""

from __future__ import annotations

import re
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, field_validator, model_validator

from src.schema.common import validate_player_id, validate_season_id

_AWARD_ID_RE = re.compile(r"^AW[0-9]{3}$")
_RECORD_ID_RE = re.compile(r"^AR[0-9]{5,}$")
_POTM_ID_RE = re.compile(r"^PM[0-9]{5,}$")
_MATCH_ID_RE = re.compile(r"^M[0-9]{5,}$")
_STAFF_ID_RE = re.compile(r"^S[0-9]{5,}$")
_TEAM_CODE_RE = re.compile(r"^[a-z][a-z0-9_]{1,39}$")
_DATE_RE = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")
_MONTH_RE = re.compile(r"^[0-9]{4}-(0[1-9]|1[0-2])$")
_YEAR_RE = re.compile(r"^[0-9]{4}$")
_FIRST_LAST_RE = re.compile(r"^([0-9]{4}(-[0-9]{2})?)?$")


def _blank(v: Any) -> Optional[str]:
    if v is None:
        return None
    s = str(v).strip()
    return s or None


def _strict_bool(v: Any, label: str) -> bool:
    if isinstance(v, bool):
        return v
    if isinstance(v, str) and v in ("true", "false"):
        return v == "true"
    raise ValueError(f"{label} must be true or false, got {v!r}")


def _pattern(v: Any, regex: re.Pattern, label: str) -> Optional[str]:
    v = _blank(v)
    if v is not None and not regex.match(v):
        raise ValueError(f"{label} has an invalid format: {v!r}")
    return v


class AwardLevel(str, Enum):
    CLUB = "club"
    DOMESTIC = "domestic"
    EUROPEAN = "european"
    INTERNATIONAL = "international"


class AwardCategory(str, Enum):
    PLAYER_OF_SEASON = "player_of_season"
    PLAYER_OF_MONTH = "player_of_month"
    PLAYER_OF_WEEK = "player_of_week"
    YOUNG_PLAYER = "young_player"
    TEAM_SELECTION = "team_selection"
    TOP_SCORER = "top_scorer"
    TOP_ASSISTS = "top_assists"
    GOALKEEPER = "goalkeeper"
    GOAL_AWARD = "goal_award"
    SAVE_AWARD = "save_award"
    MANAGER_AWARD = "manager_award"
    MATCH_AWARD = "match_award"
    TOURNAMENT_AWARD = "tournament_award"
    HALL_OF_FAME = "hall_of_fame"
    LIFETIME_ACHIEVEMENT = "lifetime_achievement"
    SPECIAL = "special"


class AwardPeriod(str, Enum):
    SEASON = "season"
    CALENDAR_YEAR = "calendar_year"
    MONTH = "month"
    WEEK = "week"
    MATCH = "match"
    TOURNAMENT = "tournament"


class CollectionStatus(str, Enum):
    COLLECTED = "collected"
    PARTIAL = "partial"
    NOT_COLLECTED = "not_collected"


class RecipientType(str, Enum):
    PLAYER = "player"
    MANAGER = "manager"
    GROUP = "group"
    ANY = "any"


class AwardResult(str, Enum):
    WINNER = "winner"
    SECOND = "second"
    THIRD = "third"
    RANKED = "ranked"
    TEAM_SELECTION = "team_selection"
    INDUCTEE = "inductee"
    SPECIAL_AWARD = "special_award"


class TriState(str, Enum):
    TRUE = "true"
    FALSE = "false"
    UNKNOWN = "unknown"


class AwardType(BaseModel):
    """Dataset 33 — one row per award (§11-1)."""

    model_config = ConfigDict(extra="forbid")

    award_id: str
    award_name: str
    former_names: Optional[str] = None
    awarding_body: str
    award_level: AwardLevel
    award_category: AwardCategory
    recipient_type: RecipientType
    team_scope: str
    award_period: AwardPeriod
    first_awarded: Optional[str] = None
    last_awarded: Optional[str] = None
    records_placings: bool
    primary_source: Optional[str] = None
    source_pages: Optional[str] = None
    collection_status: CollectionStatus
    coverage_note: Optional[str] = None

    @field_validator("award_id", mode="before")
    @classmethod
    def _id(cls, v):
        return _pattern(v, _AWARD_ID_RE, "award_id")

    @field_validator("team_scope", mode="before")
    @classmethod
    def _team(cls, v):
        return _pattern(v, _TEAM_CODE_RE, "team_scope")

    @field_validator("first_awarded", "last_awarded", mode="before")
    @classmethod
    def _first_last(cls, v):
        return _pattern(v, re.compile(r"^[0-9]{4}(-[0-9]{2})?$"), "first/last_awarded")

    @field_validator("former_names", "primary_source", "source_pages", "coverage_note", mode="before")
    @classmethod
    def _free(cls, v):
        return _blank(v)

    @field_validator("records_placings", mode="before")
    @classmethod
    def _bool(cls, v):
        return _strict_bool(v, "records_placings")

    @model_validator(mode="after")
    def _rules(self):
        if self.collection_status != CollectionStatus.NOT_COLLECTED and not self.source_pages:
            raise ValueError("collected or partial awards must name their source pages")
        if self.collection_status != CollectionStatus.COLLECTED and not self.coverage_note:
            raise ValueError("partial or not_collected awards must explain the gap in coverage_note")
        return self


class AwardRecord(BaseModel):
    """Dataset 34 — one row per award won, placing or selection by a United player or staff member (§11-2)."""

    model_config = ConfigDict(extra="forbid")

    award_record_id: str
    award_id: str
    award_variant: Optional[str] = None
    season_id: str
    season_id_status: str
    award_year: Optional[str] = None
    award_month: Optional[str] = None
    award_date: Optional[str] = None
    match_id: Optional[str] = None
    team_code: str
    recipient_type: RecipientType
    canonical_player_id: Optional[str] = None
    staff_id: Optional[str] = None
    recipient_name: str
    recipient_link_method: Optional[str] = None
    while_at_club: TriState
    result: AwardResult
    placing_rank: Optional[int] = None
    position_in_award: Optional[str] = None
    stat_value: Optional[float] = None
    stat_unit: Optional[str] = None
    stat_value_status: str
    club_text: Optional[str] = None
    source: str
    source_url: str
    secondary_source: Optional[str] = None
    secondary_source_url: Optional[str] = None
    data_origin: str
    verification_status: str
    needs_review: bool
    review_reason: Optional[str] = None
    notes: Optional[str] = None

    @field_validator("award_record_id", mode="before")
    @classmethod
    def _rid(cls, v):
        return _pattern(v, _RECORD_ID_RE, "award_record_id")

    @field_validator("award_id", mode="before")
    @classmethod
    def _aid(cls, v):
        return _pattern(v, _AWARD_ID_RE, "award_id")

    @field_validator("season_id", mode="before")
    @classmethod
    def _season(cls, v):
        return validate_season_id(v)

    @field_validator("season_id_status", mode="before")
    @classmethod
    def _sstatus(cls, v):
        if v not in ("observed", "calculated"):
            raise ValueError("season_id_status must be observed or calculated")
        return v

    @field_validator("award_year", mode="before")
    @classmethod
    def _year(cls, v):
        return _pattern(v, _YEAR_RE, "award_year")

    @field_validator("award_month", mode="before")
    @classmethod
    def _month(cls, v):
        return _pattern(v, _MONTH_RE, "award_month")

    @field_validator("award_date", mode="before")
    @classmethod
    def _date(cls, v):
        return _pattern(v, _DATE_RE, "award_date")

    @field_validator("match_id", mode="before")
    @classmethod
    def _match(cls, v):
        return _pattern(v, _MATCH_ID_RE, "match_id")

    @field_validator("team_code", mode="before")
    @classmethod
    def _team(cls, v):
        return _pattern(v, _TEAM_CODE_RE, "team_code")

    @field_validator("canonical_player_id", mode="before")
    @classmethod
    def _pid(cls, v):
        v = _blank(v)
        return validate_player_id(v) if v else None

    @field_validator("staff_id", mode="before")
    @classmethod
    def _sid(cls, v):
        return _pattern(v, _STAFF_ID_RE, "staff_id")

    @field_validator("placing_rank", "stat_value", mode="before")
    @classmethod
    def _num(cls, v):
        return _blank(v)

    @field_validator("stat_value_status", mode="before")
    @classmethod
    def _stat_value_status(cls, v):
        if v not in ("observed", "not_applicable"):
            raise ValueError("stat_value_status must be observed or not_applicable")
        return v

    @field_validator("award_variant", "recipient_link_method", "position_in_award", "stat_unit", "club_text",
                     "secondary_source", "secondary_source_url", "review_reason", "notes", mode="before")
    @classmethod
    def _free(cls, v):
        return _blank(v)

    @field_validator("needs_review", mode="before")
    @classmethod
    def _bool(cls, v):
        return _strict_bool(v, "needs_review")

    @model_validator(mode="after")
    def _rules(self):
        if self.stat_value_status == "observed" and (self.stat_value is None or not self.stat_unit):
            raise ValueError("an observed stat needs stat_value and stat_unit")
        if self.stat_value_status == "not_applicable" and self.stat_value is not None:
            raise ValueError("stat_value present but stat_value_status is not_applicable")
        if self.canonical_player_id and self.staff_id:
            raise ValueError("a record links a player or a staff member, not both")
        if self.recipient_type == RecipientType.PLAYER and self.team_code == "first_team" and not self.canonical_player_id and not self.needs_review:
            raise ValueError("a first-team player award without a player id must be flagged needs_review")
        if self.award_month and self.season_id_status != "calculated":
            raise ValueError("a month award's season is calculated from the month")
        if self.needs_review and not self.review_reason:
            raise ValueError("needs_review rows must give review_reason")
        if self.result == AwardResult.RANKED and self.placing_rank is None:
            raise ValueError("a ranked placing needs placing_rank")
        return self


class PlayerOfTheMatch(BaseModel):
    """Dataset 35 — one row per player-of-the-match award found for a United match (§11-3)."""

    model_config = ConfigDict(extra="forbid")

    potm_record_id: str
    match_id: str
    match_date: str
    season_id: str
    competition_code: str
    award_label: str
    awarded_by: str
    recipient_name: Optional[str] = None
    recipient_club: Optional[str] = None
    is_mufc_player: TriState
    canonical_player_id: Optional[str] = None
    source: str
    source_url: str
    verification_status: str
    needs_review: bool
    review_reason: Optional[str] = None

    @field_validator("potm_record_id", mode="before")
    @classmethod
    def _rid(cls, v):
        return _pattern(v, _POTM_ID_RE, "potm_record_id")

    @field_validator("match_id", mode="before")
    @classmethod
    def _mid(cls, v):
        return _pattern(v, _MATCH_ID_RE, "match_id")

    @field_validator("match_date", mode="before")
    @classmethod
    def _date(cls, v):
        return _pattern(v, _DATE_RE, "match_date")

    @field_validator("season_id", mode="before")
    @classmethod
    def _season(cls, v):
        return validate_season_id(v)

    @field_validator("canonical_player_id", mode="before")
    @classmethod
    def _pid(cls, v):
        v = _blank(v)
        return validate_player_id(v) if v else None

    @field_validator("recipient_name", "recipient_club", "review_reason", mode="before")
    @classmethod
    def _free(cls, v):
        return _blank(v)

    @field_validator("needs_review", mode="before")
    @classmethod
    def _bool(cls, v):
        return _strict_bool(v, "needs_review")

    @model_validator(mode="after")
    def _rules(self):
        if self.canonical_player_id and self.is_mufc_player != TriState.TRUE:
            raise ValueError("a linked player must be a United player")
        if self.is_mufc_player == TriState.TRUE and not self.canonical_player_id and not self.needs_review:
            raise ValueError("an unlinked United recipient must be flagged needs_review")
        if self.needs_review and not self.review_reason:
            raise ValueError("needs_review rows must give review_reason")
        return self


class CoverageStatus(str, Enum):
    MUFC_RECIPIENT = "mufc_recipient"
    NO_MUFC_RECIPIENT = "no_mufc_recipient"
    PARTIAL = "partial"
    NOT_COLLECTED = "not_collected"


class AwardCoverage(BaseModel):
    """Dataset 36 — one row per award and season in which the award existed (§11-4)."""

    model_config = ConfigDict(extra="forbid")

    award_id: str
    season_id: str
    coverage_status: CoverageStatus
    mufc_records: int
    note: Optional[str] = None

    @field_validator("award_id", mode="before")
    @classmethod
    def _aid(cls, v):
        return _pattern(v, _AWARD_ID_RE, "award_id")

    @field_validator("season_id", mode="before")
    @classmethod
    def _season(cls, v):
        return validate_season_id(v)

    @field_validator("note", mode="before")
    @classmethod
    def _free(cls, v):
        return _blank(v)

    @model_validator(mode="after")
    def _rules(self):
        if self.coverage_status == CoverageStatus.MUFC_RECIPIENT and self.mufc_records < 1:
            raise ValueError("mufc_recipient needs at least one record")
        if self.coverage_status == CoverageStatus.NO_MUFC_RECIPIENT and self.mufc_records != 0:
            raise ValueError("no_mufc_recipient must have zero records")
        return self
