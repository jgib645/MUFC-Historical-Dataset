"""Typed row models for player movements and assist observations (DATA_DICTIONARY Part 12).

Authority: ``docs/DATA_DICTIONARY.md`` Part 12 (proposed 2026-12-05, awaiting owner approval).

- ``PlayerTransfer``     — dataset 37, ``mufc_player_transfers.csv`` (§12-1)
- ``AssistObservation``  — dataset 38, ``mufc_assist_observations.csv`` (§12-2)
- ``PlayerWage``         — dataset 39, ``mufc_player_wages.csv`` (§12-3)

Key uniqueness and foreign keys (players, opponents, matches) are checked by the tests on the
published files, not by these models.
"""

from __future__ import annotations

import re
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, field_validator, model_validator

from src.schema.common import validate_player_id, validate_season_id

_TRANSFER_ID_RE = re.compile(r"^TR[0-9]{5,}$")
_AO_ID_RE = re.compile(r"^AO[0-9]{4,}$")
_OPP_ID_RE = re.compile(r"^OPP[0-9]{4,}$")
_MATCH_ID_RE = re.compile(r"^M[0-9]{5,}$")
_DAY_RE = re.compile(r"^[0-9]{4}-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])$")
_MONTH_RE = re.compile(r"^[0-9]{4}-(0[1-9]|1[0-2])$")
_YEAR_RE = re.compile(r"^[0-9]{4}$")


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


def _int_or_none(v: Any, label: str) -> Optional[int]:
    v = _blank(v)
    if v is None:
        return None
    if not re.fullmatch(r"[0-9]+", v):
        raise ValueError(f"{label} must be a whole number of pounds, got {v!r}")
    return int(v)


class Direction(str, Enum):
    IN = "in"
    OUT = "out"
    CONTRACT = "contract"


class MovementType(str, Enum):
    ACADEMY_TRAINEE = "academy_trainee"
    SIGNED_PROFESSIONAL = "signed_professional"
    PERMANENT_TRANSFER = "permanent_transfer"
    FREE_TRANSFER = "free_transfer"
    LOAN_IN = "loan_in"
    LOAN_IN_ENDED = "loan_in_ended"
    LOAN_MADE_PERMANENT = "loan_made_permanent"
    LOAN_OUT = "loan_out"
    WARTIME_GUEST = "wartime_guest"
    RE_SIGNED = "re_signed"
    RETURNED_FROM_RETIREMENT = "returned_from_retirement"
    NON_CONTRACT = "non_contract"
    RELEASED = "released"
    CONTRACT_EXPIRED = "contract_expired"
    CONTRACT_CANCELLED = "contract_cancelled"
    RETIRED = "retired"
    DIED = "died"
    SUSPENDED = "suspended"
    JOINED_ARMED_FORCES = "joined_armed_forces"
    UNKNOWN = "unknown"


_ALLOWED_DIRECTION = {
    MovementType.ACADEMY_TRAINEE: {Direction.IN},
    MovementType.SIGNED_PROFESSIONAL: {Direction.CONTRACT},
    MovementType.PERMANENT_TRANSFER: {Direction.IN, Direction.OUT},
    MovementType.FREE_TRANSFER: {Direction.IN, Direction.OUT},
    MovementType.LOAN_IN: {Direction.IN},
    MovementType.LOAN_IN_ENDED: {Direction.OUT},
    MovementType.LOAN_MADE_PERMANENT: {Direction.IN},
    MovementType.LOAN_OUT: {Direction.OUT},
    MovementType.RE_SIGNED: {Direction.IN},
    MovementType.RETURNED_FROM_RETIREMENT: {Direction.IN},
    MovementType.NON_CONTRACT: {Direction.IN},
    MovementType.UNKNOWN: {Direction.IN, Direction.OUT},
}


class DatePrecision(str, Enum):
    DAY = "day"
    MONTH = "month"
    YEAR = "year"
    UNKNOWN = "unknown"


class FeeStatus(str, Enum):
    REPORTED = "reported"
    FREE = "free"
    UNDISCLOSED = "undisclosed"
    SWAP = "swap"
    NOT_RECORDED = "not_recorded"
    NOT_APPLICABLE = "not_applicable"
    REPORTED_NON_GBP = "reported_non_gbp"


class Source(str, Enum):
    MUFCINFO = "mufcinfo"
    WIKIPEDIA = "wikipedia"


class Corroboration(str, Enum):
    PRIMARY_ONLY = "primary_only"
    SECONDARY_ONLY = "secondary_only"
    CORROBORATED = "corroborated"
    CONFLICT = "conflict"
    FILLED_FROM_SECONDARY = "filled_from_secondary"


class PlayerLinkStatus(str, Enum):
    MUFCINFO_PLAYER_PAGE = "mufcinfo_player_page"
    WIKIPEDIA_NAME = "wikipedia_name"
    WIKIPEDIA_INITIAL_SURNAME = "wikipedia_initial_surname"
    WIKIPEDIA_ARTICLE = "wikipedia_article"
    NOT_IN_PLAYERS_TABLE = "not_in_players_table"
    AMBIGUOUS = "ambiguous"


class PlayerTransfer(BaseModel):
    """One row of ``mufc_player_transfers.csv``: one movement of one player into or out of the club."""

    model_config = ConfigDict(extra="forbid")

    transfer_id: str
    canonical_player_id: Optional[str] = None
    player_name: str
    player_link_status: PlayerLinkStatus
    spell_number: Optional[int] = None
    direction: Direction
    movement_type: MovementType
    movement_date: Optional[str] = None
    movement_date_precision: DatePrecision
    season_id: Optional[str] = None
    counterparty_club: Optional[str] = None
    counterparty_opponent_id: Optional[str] = None
    loan_end_date: Optional[str] = None
    fee_gbp: Optional[int] = None
    fee_status: FeeStatus
    add_ons_gbp: Optional[int] = None
    fee_note: Optional[str] = None
    fee_source: Optional[Source] = None
    source: Source
    source_url: str
    source_text: Optional[str] = None
    secondary_source: Optional[Source] = None
    secondary_source_url: Optional[str] = None
    secondary_fee_text: Optional[str] = None
    corroboration_status: Corroboration
    needs_review: bool
    review_note: Optional[str] = None

    @field_validator("transfer_id", mode="before")
    @classmethod
    def _tid(cls, v):
        return _pattern(v, _TRANSFER_ID_RE, "transfer_id")

    @field_validator("canonical_player_id", mode="before")
    @classmethod
    def _pid(cls, v):
        v = _blank(v)
        return validate_player_id(v) if v else None

    @field_validator("season_id", mode="before")
    @classmethod
    def _sid(cls, v):
        v = _blank(v)
        return validate_season_id(v) if v else None

    @field_validator("counterparty_opponent_id", mode="before")
    @classmethod
    def _opp(cls, v):
        return _pattern(v, _OPP_ID_RE, "counterparty_opponent_id")

    @field_validator("fee_gbp", "add_ons_gbp", mode="before")
    @classmethod
    def _money(cls, v, info):
        return _int_or_none(v, info.field_name)

    @field_validator("spell_number", mode="before")
    @classmethod
    def _spell(cls, v):
        v = _blank(v)
        return int(v) if v else None

    @field_validator("needs_review", mode="before")
    @classmethod
    def _nr(cls, v):
        return _strict_bool(v, "needs_review")

    @field_validator("player_name", "source_url", "counterparty_club", "fee_note", "source_text",
                     "secondary_source_url", "secondary_fee_text", "review_note", "movement_date",
                     "loan_end_date", mode="before")
    @classmethod
    def _txt(cls, v, info):
        v = _blank(v)
        if info.field_name in ("player_name", "source_url") and v is None:
            raise ValueError(f"{info.field_name} is required")
        return v

    @field_validator("fee_source", "secondary_source", mode="before")
    @classmethod
    def _src(cls, v):
        return _blank(v)

    @model_validator(mode="after")
    def _rules(self):
        allowed = _ALLOWED_DIRECTION.get(self.movement_type, {Direction.OUT})
        if self.direction not in allowed:
            raise ValueError(f"{self.movement_type.value} cannot have direction {self.direction.value}")
        p = self.movement_date_precision
        d = self.movement_date
        if p == DatePrecision.UNKNOWN:
            if d:
                raise ValueError("movement_date must be blank when precision is unknown")
        else:
            regex = {DatePrecision.DAY: _DAY_RE, DatePrecision.MONTH: _MONTH_RE, DatePrecision.YEAR: _YEAR_RE}[p]
            if not d or not regex.match(d):
                raise ValueError(f"movement_date {d!r} does not match precision {p.value}")
        if self.loan_end_date and self.movement_type not in (MovementType.LOAN_OUT, MovementType.LOAN_IN):
            raise ValueError("loan_end_date is only for loans")
        if self.fee_status == FeeStatus.REPORTED and self.fee_gbp is None:
            raise ValueError("a reported fee needs fee_gbp")
        if self.fee_status == FeeStatus.FREE and self.fee_gbp not in (0, None):
            raise ValueError("a free transfer has fee_gbp 0")
        if self.fee_status in (FeeStatus.NOT_RECORDED, FeeStatus.UNDISCLOSED, FeeStatus.NOT_APPLICABLE,
                               FeeStatus.REPORTED_NON_GBP) and self.fee_gbp is not None:
            raise ValueError(f"fee_gbp must be blank when fee_status is {self.fee_status.value}")
        if self.fee_gbp is not None and self.fee_source is None:
            raise ValueError("fee_gbp needs fee_source")
        if (self.source == Source.MUFCINFO) != (self.player_link_status == PlayerLinkStatus.MUFCINFO_PLAYER_PAGE):
            raise ValueError("mufcinfo_player_page is the link status of MUFCInfo rows, and only of them")
        if self.player_link_status in (PlayerLinkStatus.NOT_IN_PLAYERS_TABLE, PlayerLinkStatus.AMBIGUOUS):
            if self.canonical_player_id:
                raise ValueError("unlinked rows have no canonical_player_id")
        elif not self.canonical_player_id:
            raise ValueError("linked rows need canonical_player_id")
        if self.corroboration_status in (Corroboration.CORROBORATED, Corroboration.CONFLICT,
                                         Corroboration.FILLED_FROM_SECONDARY) and not self.secondary_source:
            raise ValueError("corroboration needs a secondary source")
        if self.needs_review and not self.review_note:
            raise ValueError("needs_review requires review_note")
        return self


class AssistObservationType(str, Enum):
    MATCH = "match"
    RUNNING_TOTAL_SEASON_ALL_COMPS = "running_total_season_all_comps"
    RUNNING_TOTAL_SEASON_LEAGUE = "running_total_season_league"
    RUNNING_TOTAL_EUROPEAN = "running_total_european"
    RUNNING_TOTAL_SPAN = "running_total_span"
    RUNNING_TOTAL_CAREER_ALL_COMPS = "running_total_career_all_comps"
    RUNNING_TOTAL_CAREER_PREMIER_LEAGUE = "running_total_career_premier_league"
    CAREER_TOTAL_PREMIER_LEAGUE = "career_total_premier_league"
    SEASON_TOTAL_LEAGUE = "season_total_league"


class AssistQualifier(str, Enum):
    EXACT = "exact"
    AT_LEAST = "at_least"
    DERIVED = "derived"


class AssistObservation(BaseModel):
    """One row of ``mufc_assist_observations.csv``: assists credited to a player in a source's prose."""

    model_config = ConfigDict(extra="forbid")

    assist_observation_id: str
    canonical_player_id: str
    player_name: str
    observation_type: AssistObservationType
    match_id: Optional[str] = None
    match_date: str
    season_id: str
    assists: int
    assists_qualifier: AssistQualifier
    assisted_player_ids: Optional[str] = None
    assisted_player_names: Optional[str] = None
    source: Source
    source_url: str
    source_quote: str
    link_note: Optional[str] = None

    @field_validator("assist_observation_id", mode="before")
    @classmethod
    def _id(cls, v):
        return _pattern(v, _AO_ID_RE, "assist_observation_id")

    @field_validator("canonical_player_id", mode="before")
    @classmethod
    def _pid(cls, v):
        return validate_player_id(_blank(v))

    @field_validator("season_id", mode="before")
    @classmethod
    def _sid(cls, v):
        return validate_season_id(_blank(v))

    @field_validator("match_id", mode="before")
    @classmethod
    def _mid(cls, v):
        return _pattern(v, _MATCH_ID_RE, "match_id")

    @field_validator("match_date", mode="before")
    @classmethod
    def _md(cls, v):
        return _pattern(v, _DAY_RE, "match_date")

    @field_validator("assisted_player_ids", "assisted_player_names", "link_note", mode="before")
    @classmethod
    def _opt(cls, v):
        return _blank(v)

    @model_validator(mode="after")
    def _rules(self):
        if self.assists < 1:
            raise ValueError("assists must be at least 1")
        if self.observation_type == AssistObservationType.MATCH and not self.match_id:
            raise ValueError("match observations need match_id")
        ids = (self.assisted_player_ids or "").split(";") if self.assisted_player_ids else []
        names = (self.assisted_player_names or "").split(";") if self.assisted_player_names else []
        if len(ids) != len(names):
            raise ValueError("assisted_player_ids and assisted_player_names must pair up")
        return self


class WageAmountStatus(str, Enum):
    REPORTED = "reported"
    REPORTED_CIRCA = "reported_circa"
    REPORTED_BY_PLAYER = "reported_by_player"


class PlayerWage(BaseModel):
    """One row of ``mufc_player_wages.csv``: one published weekly wage paid by United."""

    model_config = ConfigDict(extra="forbid")

    wage_record_id: str
    canonical_player_id: str
    player_name: str
    wage_gbp_per_week: int
    wage_context: str
    amount_status: WageAmountStatus
    effective_date: Optional[str] = None
    effective_date_precision: DatePrecision
    season_id: Optional[str] = None
    source: Source
    source_url: str
    source_quote: str

    @field_validator("wage_record_id", mode="before")
    @classmethod
    def _id(cls, v):
        return _pattern(v, re.compile(r"^WG[0-9]{4,}$"), "wage_record_id")

    @field_validator("canonical_player_id", mode="before")
    @classmethod
    def _pid(cls, v):
        return validate_player_id(_blank(v))

    @field_validator("season_id", "effective_date", mode="before")
    @classmethod
    def _opt(cls, v, info):
        v = _blank(v)
        if v and info.field_name == "season_id":
            return validate_season_id(v)
        return v

    @model_validator(mode="after")
    def _rules(self):
        if self.wage_gbp_per_week <= 0:
            raise ValueError("wage must be positive")
        p, d = self.effective_date_precision, self.effective_date
        if p == DatePrecision.UNKNOWN:
            if d:
                raise ValueError("effective_date must be blank when precision is unknown")
        else:
            regex = {DatePrecision.DAY: _DAY_RE, DatePrecision.MONTH: _MONTH_RE, DatePrecision.YEAR: _YEAR_RE}[p]
            if not d or not regex.match(d):
                raise ValueError("effective_date does not match its precision")
        return self
