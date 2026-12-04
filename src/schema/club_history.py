"""Typed row models for the club history datasets (DATA_DICTIONARY Part 8, PROPOSAL).

Authority: ``docs/proposals/part8_club_history.md`` (drafted 2026-12-04, P-8-1 to
P-8-12 awaiting owner decision). If the owner amends a proposal, this module and
``tests/test_club_history.py`` change with it.

Models, one per published file:

- ``ClubIdentity``      — dataset 26, ``mufc_club_identities.csv`` (§8-1)
- ``Ground``            — dataset 27, ``grounds.csv`` (§8-2)
- ``GroundName``        — child of 27, ``ground_names.csv`` (§8-2)
- ``GroundCapacity``    — child of 27, ``ground_capacities.csv`` (§8-2)
- ``HomeGround``        — dataset 28, ``mufc_home_grounds.csv`` (§8-3)
- ``ClubEvent``         — dataset 29, ``mufc_club_events.csv`` (§8-5)
- ``ClubEventPlayer``   — bridge of 29, ``mufc_club_event_players.csv`` (§8-6)
- ``Season``            — dataset 30, ``mufc_seasons.csv`` (§8-4)

Conventions follow the approved models: value-state pairs use
:func:`src.schema.common.validate_value_state` (a present value requires its
status; a present status is checked against the value); reduced-precision dates
use :func:`src.schema.common.parse_partial_date`; booleans are strict. Rules that
span rows or datasets (§8-7 rules 1-5 and 7: key uniqueness, FKs, overlap checks,
event/identity agreement) are out of scope for single-row models.
"""

from __future__ import annotations

import re
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, field_validator, model_validator

from src.schema.common import (
    ValueStatus,
    parse_partial_date,
    partial_date_leq,
    validate_competition_code,
    validate_note_id,
    validate_player_id,
    validate_season_id,
    validate_value_state,
)


# ---------------------------------------------------------------------------
# Identifier formats (§8-0: avoid P, N, O, M, S, T, OW, OS, FE)
# ---------------------------------------------------------------------------

_CODE_RE = re.compile(r"^[A-Z][A-Z0-9_]{2,39}$")
_EVENT_ID_RE = re.compile(r"^CE[0-9]{5,}$")
_MATCH_ID_RE = re.compile(r"^M[0-9]{5,}$")
_STAFF_ID_RE = re.compile(r"^S[0-9]{5,}$")
_TENURE_ID_RE = re.compile(r"^T[0-9]{5,}$")
_OWNER_ID_RE = re.compile(r"^OW[0-9]{5,}$")
_STAKE_ID_RE = re.compile(r"^OS[0-9]{5,}$")
_FINANCE_EVENT_ID_RE = re.compile(r"^FE[0-9]{5,}$")
_TEAM_CODE_RE = re.compile(r"^[a-z][a-z0-9_]{1,39}$")

# §8-7 rule 6: titles carry no statistics, scores or money. Four-digit years
# and ordinals ("1st", "2nd") are allowed; any other digit run is rejected.
_ALLOWED_NUMBER_RE = re.compile(r"\b(?:1[89][0-9]{2}|20[0-9]{2})\b|\b[0-9]+(?:st|nd|rd|th)\b")
_DIGIT_RE = re.compile(r"[0-9]")
_MONEY_RE = re.compile(r"[£$€]")

EVENT_TITLE_MAX = 80


def _blank_to_none(value: Any) -> Optional[str]:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _nonempty_str(value: Any, label: str) -> str:
    text = _blank_to_none(value)
    if text is None:
        raise ValueError(f"{label}: required and must be non-empty")
    return text


def _strict_bool(value: Any, label: str) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered == "true":
            return True
        if lowered == "false":
            return False
    raise ValueError(f"{label}: expected a boolean or 'true'/'false', got {value!r}")


def _pattern(value: Any, regex: re.Pattern, label: str, example: str) -> Optional[str]:
    text = _blank_to_none(value)
    if text is None:
        return None
    if not regex.fullmatch(text):
        raise ValueError(f"invalid {label} {text!r}; expected e.g. {example}")
    return text


def validate_code(value: Any, label: str = "code") -> str:
    """Upper-snake reference code (identity_code, ground_code)."""
    text = _pattern(value, _CODE_RE, label, "OLD_TRAFFORD")
    if text is None:
        raise ValueError(f"{label}: required and must be non-empty")
    return text


def validate_event_id(value: Any) -> str:
    """``event_id``: ``CE`` + five or more digits (§8-5)."""
    text = _pattern(value, _EVENT_ID_RE, "event_id", "CE00001")
    if text is None:
        raise ValueError("event_id: required and must be non-empty")
    return text


def _date(value: Any) -> Optional[str]:
    text = _blank_to_none(value)
    if text is None:
        return None
    return str(parse_partial_date(text))


def _check_pairs(model: BaseModel, pairs: tuple[tuple[str, str], ...], errors: list[str]) -> None:
    """Uniform value-state pair rule (Part 1 §2)."""
    for value_field, status_field in pairs:
        value = getattr(model, value_field)
        status = getattr(model, status_field)
        if value is not None and status is None:
            errors.append(f"{status_field} is required when {value_field} is present")
            continue
        if status is not None:
            try:
                validate_value_state(value, status)
            except ValueError as exc:
                errors.append(str(exc))


def _check_interval(start: Optional[str], end: Optional[str], label: str, errors: list[str]) -> None:
    """Half-open interval: end must not precede start at shared precision."""
    if start is not None and end is not None and not partial_date_leq(start, end):
        errors.append(f"{label}: end date {end} is before start date {start}")


def _require_status(model: BaseModel, fields: tuple[str, ...], errors: list[str]) -> None:
    for field in fields:
        if getattr(model, field) is None:
            errors.append(f"{field} is required on every row")


def _raise(errors: list[str]) -> None:
    if errors:
        raise ValueError("; ".join(errors))


# ---------------------------------------------------------------------------
# Vocabularies
# ---------------------------------------------------------------------------


class OrganizationType(str, Enum):
    """§8-1 organization types."""

    WORKS_TEAM = "works_team"
    MEMBERS_CLUB = "members_club"
    LIMITED_COMPANY = "limited_company"
    PLC = "plc"
    OTHER = "other"


class CapacityBasis(str, Enum):
    """§8-2 capacity basis."""

    OFFICIAL = "official"
    LICENSED = "licensed"
    ESTIMATED = "estimated"
    OTHER = "other"


class HomeGroundType(str, Enum):
    """§8-3 home-ground period types."""

    PRIMARY = "primary"
    TEMPORARY = "temporary"
    OCCASIONAL = "occasional"


class SeasonType(str, Enum):
    """§8-4 season types."""

    REGULAR = "regular"
    WARTIME = "wartime"
    ABANDONED = "abandoned"
    IN_PROGRESS = "in_progress"


class EventCategory(str, Enum):
    """P-8-7 provisional event categories."""

    FOUNDING = "founding"
    NAME_CHANGE = "name_change"
    ORGANIZATIONAL_CHANGE = "organizational_change"
    GROUND_MOVE = "ground_move"
    GROUND_DEVELOPMENT = "ground_development"
    DISASTER = "disaster"
    PROMOTION = "promotion"
    RELEGATION = "relegation"
    COMPETITION_ENTRY = "competition_entry"
    COMPETITION_WITHDRAWAL = "competition_withdrawal"
    WARTIME_SUSPENSION = "wartime_suspension"
    OWNERSHIP_CHANGE = "ownership_change"
    MANAGER_CHANGE = "manager_change"
    FINANCIAL_CRISIS = "financial_crisis"
    CLUB_RECORD = "club_record"
    FIRST_OR_LAST = "first_or_last"
    OTHER = "other"


class InvolvementCode(str, Enum):
    """§8-6 provisional involvement codes."""

    DIED = "died"
    SURVIVED = "survived"
    INJURED = "injured"
    CAREER_ENDED = "career_ended"
    PARTICIPANT = "participant"
    SCORER = "scorer"
    CAPTAIN = "captain"
    OTHER = "other"


_FROZEN = ConfigDict(frozen=True, extra="forbid")


# ---------------------------------------------------------------------------
# Dataset 26 — mufc_club_identities.csv (§8-1)
# ---------------------------------------------------------------------------


class ClubIdentity(BaseModel):
    """One name or organizational identity the club played under, for one period."""

    model_config = _FROZEN

    identity_code: str
    official_name: str
    short_name: Optional[str] = None
    organization_type: Optional[OrganizationType] = None
    organization_type_status: Optional[ValueStatus] = None
    start_date: Optional[str] = None
    start_date_status: Optional[ValueStatus] = None
    end_date: Optional[str] = None
    end_date_status: Optional[ValueStatus] = None
    predecessor_identity_code: Optional[str] = None
    change_event_id: Optional[str] = None
    identity_note: Optional[str] = None
    needs_review: bool

    @field_validator("identity_code")
    @classmethod
    def _code(cls, v):
        return validate_code(v, "identity_code")

    @field_validator("predecessor_identity_code", mode="before")
    @classmethod
    def _pred(cls, v):
        return None if _blank_to_none(v) is None else validate_code(v, "predecessor_identity_code")

    @field_validator("change_event_id", mode="before")
    @classmethod
    def _event(cls, v):
        return None if _blank_to_none(v) is None else validate_event_id(v)

    @field_validator("official_name")
    @classmethod
    def _name(cls, v):
        return _nonempty_str(v, "official_name")

    @field_validator("short_name", "identity_note", mode="before")
    @classmethod
    def _free(cls, v):
        return _blank_to_none(v)

    @field_validator("start_date", "end_date", mode="before")
    @classmethod
    def _dates(cls, v):
        return _date(v)

    @field_validator("needs_review", mode="before")
    @classmethod
    def _bool(cls, v, info):
        return _strict_bool(v, info.field_name)

    @model_validator(mode="after")
    def _rules(self):
        errors: list[str] = []
        _check_pairs(self, (
            ("organization_type", "organization_type_status"),
            ("start_date", "start_date_status"),
            ("end_date", "end_date_status"),
        ), errors)
        _require_status(self, ("organization_type_status", "start_date_status"), errors)
        _check_interval(self.start_date, self.end_date, "identity period", errors)
        if self.organization_type is OrganizationType.OTHER and self.identity_note is None:
            errors.append("organization_type 'other' requires identity_note")
        if self.predecessor_identity_code == self.identity_code:
            errors.append("predecessor_identity_code cannot equal identity_code")
        _raise(errors)
        return self


# ---------------------------------------------------------------------------
# Dataset 27 — grounds.csv and its child tables (§8-2)
# ---------------------------------------------------------------------------


class Ground(BaseModel):
    """One physical ground; names and capacities over time are child rows."""

    model_config = _FROZEN

    ground_code: str
    primary_name: str
    locality: Optional[str] = None
    locality_status: Optional[ValueStatus] = None
    latitude: Optional[float] = None
    latitude_status: Optional[ValueStatus] = None
    longitude: Optional[float] = None
    longitude_status: Optional[ValueStatus] = None
    opened_date: Optional[str] = None
    opened_date_status: Optional[ValueStatus] = None
    closed_date: Optional[str] = None
    closed_date_status: Optional[ValueStatus] = None
    ground_note: Optional[str] = None
    needs_review: bool

    @field_validator("ground_code")
    @classmethod
    def _code(cls, v):
        return validate_code(v, "ground_code")

    @field_validator("primary_name")
    @classmethod
    def _name(cls, v):
        return _nonempty_str(v, "primary_name")

    @field_validator("locality", "ground_note", mode="before")
    @classmethod
    def _free(cls, v):
        return _blank_to_none(v)

    @field_validator("opened_date", "closed_date", mode="before")
    @classmethod
    def _dates(cls, v):
        return _date(v)

    @field_validator("latitude", "longitude", mode="before")
    @classmethod
    def _coord(cls, v, info):
        if v is None or (isinstance(v, str) and not v.strip()):
            return None
        if isinstance(v, bool):
            raise ValueError(f"{info.field_name}: booleans are not coordinates")
        return float(v)

    @field_validator("needs_review", mode="before")
    @classmethod
    def _bool(cls, v, info):
        return _strict_bool(v, info.field_name)

    @model_validator(mode="after")
    def _rules(self):
        errors: list[str] = []
        _check_pairs(self, (
            ("locality", "locality_status"),
            ("latitude", "latitude_status"),
            ("longitude", "longitude_status"),
            ("opened_date", "opened_date_status"),
            ("closed_date", "closed_date_status"),
        ), errors)
        if self.latitude is not None and not -90 <= self.latitude <= 90:
            errors.append("latitude must be between -90 and 90")
        if self.longitude is not None and not -180 <= self.longitude <= 180:
            errors.append("longitude must be between -180 and 180")
        if (self.latitude is None) != (self.longitude is None):
            errors.append("latitude and longitude must be given together")
        _check_interval(self.opened_date, self.closed_date, "ground open period", errors)
        _raise(errors)
        return self


class GroundName(BaseModel):
    """One name a ground carried in one period; key ``(ground_code, start_date)``."""

    model_config = _FROZEN

    ground_code: str
    ground_name: str
    start_date: str
    start_date_status: ValueStatus
    end_date: Optional[str] = None
    end_date_status: Optional[ValueStatus] = None

    @field_validator("ground_code")
    @classmethod
    def _code(cls, v):
        return validate_code(v, "ground_code")

    @field_validator("ground_name")
    @classmethod
    def _name(cls, v):
        return _nonempty_str(v, "ground_name")

    @field_validator("start_date", mode="before")
    @classmethod
    def _start(cls, v):
        d = _date(v)
        if d is None:
            raise ValueError("start_date: required (key component)")
        return d

    @field_validator("end_date", mode="before")
    @classmethod
    def _end(cls, v):
        return _date(v)

    @model_validator(mode="after")
    def _rules(self):
        errors: list[str] = []
        _check_pairs(self, (("start_date", "start_date_status"), ("end_date", "end_date_status")), errors)
        _check_interval(self.start_date, self.end_date, "ground name period", errors)
        _raise(errors)
        return self


class GroundCapacity(BaseModel):
    """One documented capacity in force from a date; key ``(ground_code, effective_date)``."""

    model_config = _FROZEN

    ground_code: str
    effective_date: str
    effective_date_status: ValueStatus
    capacity: Any = None
    capacity_status: ValueStatus
    capacity_precision: Optional[str] = None
    capacity_basis: CapacityBasis

    @field_validator("ground_code")
    @classmethod
    def _code(cls, v):
        return validate_code(v, "ground_code")

    @field_validator("effective_date", mode="before")
    @classmethod
    def _eff(cls, v):
        d = _date(v)
        if d is None:
            raise ValueError("effective_date: required (key component)")
        return d

    @field_validator("capacity_precision", mode="before")
    @classmethod
    def _prec(cls, v):
        text = _blank_to_none(v)
        if text is not None and text not in {"exact", "at_least", "partial"}:
            raise ValueError("capacity_precision must be exact, at_least or partial (D-05)")
        return text

    @model_validator(mode="after")
    def _rules(self):
        errors: list[str] = []
        _check_pairs(self, (("effective_date", "effective_date_status"), ("capacity", "capacity_status")), errors)
        c = self.capacity
        if c is not None and (isinstance(c, bool) or not isinstance(c, int) or c <= 0):
            errors.append(f"capacity must be a positive integer; got {c!r}")
        if c is None and self.capacity_precision is not None:
            errors.append("capacity_precision requires a capacity value")
        _raise(errors)
        return self


# ---------------------------------------------------------------------------
# Dataset 28 — mufc_home_grounds.csv (§8-3)
# ---------------------------------------------------------------------------


class HomeGround(BaseModel):
    """One period in which a club team used one ground as home."""

    model_config = _FROZEN

    ground_code: str
    start_date: str
    start_date_status: ValueStatus
    end_date: Optional[str] = None
    end_date_status: Optional[ValueStatus] = None
    home_ground_type: HomeGroundType
    team_code: str = "first_team"
    reason_event_id: Optional[str] = None
    needs_review: bool

    @field_validator("ground_code")
    @classmethod
    def _code(cls, v):
        return validate_code(v, "ground_code")

    @field_validator("start_date", mode="before")
    @classmethod
    def _start(cls, v):
        d = _date(v)
        if d is None:
            raise ValueError("start_date: required (key component)")
        return d

    @field_validator("end_date", mode="before")
    @classmethod
    def _end(cls, v):
        return _date(v)

    @field_validator("team_code")
    @classmethod
    def _team(cls, v):
        text = _pattern(v, _TEAM_CODE_RE, "team_code", "first_team")
        if text is None:
            raise ValueError("team_code: required")
        return text

    @field_validator("reason_event_id", mode="before")
    @classmethod
    def _event(cls, v):
        return None if _blank_to_none(v) is None else validate_event_id(v)

    @field_validator("needs_review", mode="before")
    @classmethod
    def _bool(cls, v, info):
        return _strict_bool(v, info.field_name)

    @model_validator(mode="after")
    def _rules(self):
        errors: list[str] = []
        _check_pairs(self, (("start_date", "start_date_status"), ("end_date", "end_date_status")), errors)
        _check_interval(self.start_date, self.end_date, "home ground period", errors)
        _raise(errors)
        return self


# ---------------------------------------------------------------------------
# Dataset 29 — mufc_club_events.csv and bridge (§8-5, §8-6)
# ---------------------------------------------------------------------------


class ClubEvent(BaseModel):
    """One dated, documented event in club history; structured facts live in linked rows."""

    model_config = _FROZEN

    event_id: str
    event_date: Optional[str] = None
    event_date_status: Optional[ValueStatus] = None
    event_end_date: Optional[str] = None
    event_end_date_status: Optional[ValueStatus] = None
    event_season: Optional[str] = None
    event_season_status: Optional[ValueStatus] = None
    event_category: EventCategory
    event_title: str
    event_text: str
    historical_significance: str
    linked_match_id: Optional[str] = None
    linked_competition_code: Optional[str] = None
    linked_season_id: Optional[str] = None
    linked_ground_code: Optional[str] = None
    linked_identity_code: Optional[str] = None
    linked_staff_id: Optional[str] = None
    linked_tenure_id: Optional[str] = None
    linked_owner_id: Optional[str] = None
    linked_stake_id: Optional[str] = None
    linked_finance_event_id: Optional[str] = None
    needs_review: bool

    @field_validator("event_id")
    @classmethod
    def _id(cls, v):
        return validate_event_id(v)

    @field_validator("event_date", "event_end_date", mode="before")
    @classmethod
    def _dates(cls, v):
        return _date(v)

    @field_validator("event_season", "linked_season_id", mode="before")
    @classmethod
    def _season(cls, v):
        text = _blank_to_none(v)
        return None if text is None else validate_season_id(text)

    @field_validator("event_title")
    @classmethod
    def _title(cls, v):
        text = _nonempty_str(v, "event_title")
        if len(text) > EVENT_TITLE_MAX:
            raise ValueError(f"event_title: at most {EVENT_TITLE_MAX} characters")
        if _MONEY_RE.search(text) or _DIGIT_RE.search(_ALLOWED_NUMBER_RE.sub("", text)):
            raise ValueError("event_title: no statistics, scores or money; only years and ordinals (§8-7 rule 6)")
        return text

    @field_validator("event_text", "historical_significance")
    @classmethod
    def _text(cls, v, info):
        return _nonempty_str(v, info.field_name)

    @field_validator("linked_competition_code", mode="before")
    @classmethod
    def _comp(cls, v):
        text = _blank_to_none(v)
        return None if text is None else validate_competition_code(text)

    @field_validator("linked_ground_code", "linked_identity_code", mode="before")
    @classmethod
    def _codes(cls, v, info):
        return None if _blank_to_none(v) is None else validate_code(v, info.field_name)

    @field_validator("linked_match_id", mode="before")
    @classmethod
    def _match(cls, v):
        return _pattern(v, _MATCH_ID_RE, "linked_match_id", "M00001")

    @field_validator("linked_staff_id", mode="before")
    @classmethod
    def _staff(cls, v):
        return _pattern(v, _STAFF_ID_RE, "linked_staff_id", "S00001")

    @field_validator("linked_tenure_id", mode="before")
    @classmethod
    def _tenure(cls, v):
        return _pattern(v, _TENURE_ID_RE, "linked_tenure_id", "T00001")

    @field_validator("linked_owner_id", mode="before")
    @classmethod
    def _owner(cls, v):
        return _pattern(v, _OWNER_ID_RE, "linked_owner_id", "OW00001")

    @field_validator("linked_stake_id", mode="before")
    @classmethod
    def _stake(cls, v):
        return _pattern(v, _STAKE_ID_RE, "linked_stake_id", "OS00001")

    @field_validator("linked_finance_event_id", mode="before")
    @classmethod
    def _fe(cls, v):
        return _pattern(v, _FINANCE_EVENT_ID_RE, "linked_finance_event_id", "FE00001")

    @field_validator("needs_review", mode="before")
    @classmethod
    def _bool(cls, v, info):
        return _strict_bool(v, info.field_name)

    @model_validator(mode="after")
    def _rules(self):
        errors: list[str] = []
        _check_pairs(self, (
            ("event_date", "event_date_status"),
            ("event_end_date", "event_end_date_status"),
            ("event_season", "event_season_status"),
        ), errors)
        _check_interval(self.event_date, self.event_end_date, "event period", errors)
        if self.event_end_date is not None and self.event_date is None:
            errors.append("event_end_date requires event_date")
        _raise(errors)
        return self


class ClubEventPlayer(BaseModel):
    """One player's involvement in one club event; key ``(event_id, canonical_player_id, involvement_code)``."""

    model_config = _FROZEN

    event_id: str
    canonical_player_id: str
    involvement_code: InvolvementCode
    involvement_note: Optional[str] = None
    player_note_id: Optional[str] = None
    needs_review: bool

    @field_validator("event_id")
    @classmethod
    def _id(cls, v):
        return validate_event_id(v)

    @field_validator("canonical_player_id")
    @classmethod
    def _player(cls, v):
        return validate_player_id(v)

    @field_validator("involvement_note", mode="before")
    @classmethod
    def _note(cls, v):
        return _blank_to_none(v)

    @field_validator("player_note_id", mode="before")
    @classmethod
    def _note_id(cls, v):
        text = _blank_to_none(v)
        return None if text is None else validate_note_id(text)

    @field_validator("needs_review", mode="before")
    @classmethod
    def _bool(cls, v, info):
        return _strict_bool(v, info.field_name)

    @model_validator(mode="after")
    def _rules(self):
        if self.involvement_code is InvolvementCode.OTHER and self.involvement_note is None:
            raise ValueError("involvement_code 'other' requires involvement_note")
        return self


# ---------------------------------------------------------------------------
# Dataset 30 — mufc_seasons.csv (§8-4)
# ---------------------------------------------------------------------------


class Season(BaseModel):
    """One club season in scope; the season dimension for every seasonal dataset."""

    model_config = _FROZEN

    season_id: str
    season_type: SeasonType
    start_date: Optional[str] = None
    start_date_status: Optional[ValueStatus] = None
    end_date: Optional[str] = None
    end_date_status: Optional[ValueStatus] = None
    identity_code: str
    primary_ground_code: Optional[str] = None
    primary_ground_code_status: Optional[ValueStatus] = None
    league_competition_code: Optional[str] = None
    league_competition_code_status: Optional[ValueStatus] = None
    league_tier: Any = None
    league_tier_status: Optional[ValueStatus] = None
    season_note: Optional[str] = None
    needs_review: bool

    @field_validator("season_id")
    @classmethod
    def _season(cls, v):
        return validate_season_id(v)

    @field_validator("start_date", "end_date", mode="before")
    @classmethod
    def _dates(cls, v):
        return _date(v)

    @field_validator("identity_code")
    @classmethod
    def _identity(cls, v):
        return validate_code(v, "identity_code")

    @field_validator("primary_ground_code", mode="before")
    @classmethod
    def _ground(cls, v):
        return None if _blank_to_none(v) is None else validate_code(v, "primary_ground_code")

    @field_validator("league_competition_code", mode="before")
    @classmethod
    def _league(cls, v):
        text = _blank_to_none(v)
        return None if text is None else validate_competition_code(text)

    @field_validator("season_note", mode="before")
    @classmethod
    def _note(cls, v):
        return _blank_to_none(v)

    @field_validator("needs_review", mode="before")
    @classmethod
    def _bool(cls, v, info):
        return _strict_bool(v, info.field_name)

    @model_validator(mode="after")
    def _rules(self):
        errors: list[str] = []
        _check_pairs(self, (
            ("start_date", "start_date_status"),
            ("end_date", "end_date_status"),
            ("primary_ground_code", "primary_ground_code_status"),
            ("league_competition_code", "league_competition_code_status"),
            ("league_tier", "league_tier_status"),
        ), errors)
        _check_interval(self.start_date, self.end_date, "season", errors)
        t = self.league_tier
        if t is not None and (isinstance(t, bool) or not isinstance(t, int) or t < 1):
            errors.append(f"league_tier must be a positive integer; got {t!r}")
        if self.league_competition_code is None and self.league_tier is not None:
            errors.append("league_tier requires league_competition_code")
        if self.season_type is SeasonType.IN_PROGRESS and self.end_date_status not in (None, ValueStatus.UNKNOWN):
            errors.append("an in_progress season has no established end_date")
        _raise(errors)
        return self
