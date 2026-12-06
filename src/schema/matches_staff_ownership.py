"""Typed row models for matches, staff, ownership and finance (DATA_DICTIONARY Part 7).

Authority: ``docs/DATA_DICTIONARY.md`` Part 7 (owner-approved 2026-12-06).

- ``Match``             — dataset 16, ``mufc_matches.csv`` (§7-1)
- ``StaffMember``       — dataset 17, ``mufc_staff.csv`` (§7-2)
- ``StaffRole``         — dataset 18, ``staff_roles.csv`` (§7-3)
- ``StaffTenure``       — dataset 19, ``mufc_staff_tenures.csv`` (§7-4)
- ``MatchStaff``        — dataset 20, ``mufc_match_staff.csv`` (§7-5)
- ``Owner``             — dataset 21, ``mufc_owners.csv`` (§7-6)
- ``OwnershipStake``    — dataset 22, ``mufc_ownership_stakes.csv`` (§7-7)
- ``FinanceEvent``      — dataset 23, ``mufc_finance_events.csv`` (§7-8)
- ``ClubFinanceYear``   — dataset 24, ``mufc_club_finances.csv`` (§7-8)

The models hold the fields the dictionary tables define. Published files carry further
provenance and link columns (``source_url``, ``ownership_period_id`` and so on, documented
in the Part 7 prose and the README files); those are ignored here. Key uniqueness and
foreign keys are checked by the tests on the published files, not by these models.
"""

from __future__ import annotations

import re
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, field_validator

from src.schema.common import validate_player_id, validate_season_id

_MATCH_ID_RE = re.compile(r"^M[0-9]{5}$")
_STAFF_ID_RE = re.compile(r"^S[0-9]{5}$")
_TENURE_ID_RE = re.compile(r"^T[0-9]{5}$")
_OWNER_ID_RE = re.compile(r"^OW[0-9]{5}$")
_STAKE_ID_RE = re.compile(r"^OS[0-9]{5}$")
_EVENT_ID_RE = re.compile(r"^FE[0-9]{5}$")
_DATE_RE = re.compile(r"^[0-9]{4}(-(0[1-9]|1[0-2])(-(0[1-9]|[12][0-9]|3[01]))?)?$")
_NUMBER_RE = re.compile(r"^-?[0-9]+(\.[0-9]+)?$")


def _blank(v: Any) -> Optional[str]:
    if v is None:
        return None
    s = str(v).strip()
    return s or None


def _strict_bool(v: Any) -> bool:
    if isinstance(v, bool):
        return v
    if isinstance(v, str) and v in ("true", "false"):
        return v == "true"
    raise ValueError(f"must be true or false, got {v!r}")


def _pattern(v: Any, regex: re.Pattern, label: str) -> Optional[str]:
    v = _blank(v)
    if v is not None and not regex.match(v):
        raise ValueError(f"{label} has an invalid format: {v!r}")
    return v


def _number(v: Any, label: str) -> Optional[float]:
    v = _blank(v)
    if v is None:
        return None
    if not _NUMBER_RE.match(v):
        raise ValueError(f"{label} must be a number, got {v!r}")
    return float(v)


class _Row(BaseModel):
    model_config = ConfigDict(extra="ignore", frozen=True)

    @field_validator("needs_review", mode="before", check_fields=False)
    @classmethod
    def _needs_review(cls, v: Any) -> bool:
        return _strict_bool(v)


# ---------------------------------------------------------------- 7-1 matches


class MatchStatus(str, Enum):
    PLAYED = "played"
    ABANDONED = "abandoned"
    EXPUNGED = "expunged"
    VOID = "void"


class VenueType(str, Enum):
    HOME = "home"
    AWAY = "away"
    NEUTRAL = "neutral"


class Result(str, Enum):
    WIN = "win"
    DRAW = "draw"
    LOSS = "loss"


class DecidedBy(str, Enum):
    EXTRA_TIME = "extra_time"
    PENALTY_SHOOTOUT = "penalty_shootout"
    NOT_APPLICABLE = "not_applicable"


class Match(_Row):
    match_id: str
    season_id: str
    competition_code: str
    match_date: Optional[str] = None
    match_status: MatchStatus
    counts_as_competitive: bool
    venue_type: Optional[VenueType] = None
    ground_name: Optional[str] = None
    opponent_name: str
    raw_opponent_name: Optional[str] = None
    round_or_stage: Optional[str] = None
    raw_round_name: Optional[str] = None
    tie_marker: Optional[str] = None
    mufc_goals: Optional[int] = None
    opponent_goals: Optional[int] = None
    decided_by: Optional[DecidedBy] = None
    shootout_mufc: Optional[int] = None
    shootout_opponent: Optional[int] = None
    result: Optional[Result] = None
    attendance: Optional[int] = None
    needs_review: bool

    @field_validator("match_id", mode="before")
    @classmethod
    def _match_id(cls, v: Any) -> str:
        v = _pattern(v, _MATCH_ID_RE, "match_id")
        if v is None:
            raise ValueError("match_id is required")
        return v

    @field_validator("season_id", mode="before")
    @classmethod
    def _season(cls, v: Any) -> str:
        return validate_season_id(v)

    @field_validator("match_date", mode="before")
    @classmethod
    def _date(cls, v: Any) -> Optional[str]:
        return _pattern(v, _DATE_RE, "match_date")

    @field_validator("counts_as_competitive", mode="before")
    @classmethod
    def _competitive(cls, v: Any) -> bool:
        return _strict_bool(v)

    @field_validator(
        "venue_type", "decided_by", "result", "ground_name", "raw_opponent_name",
        "round_or_stage", "raw_round_name", "tie_marker", mode="before",
    )
    @classmethod
    def _optional_text(cls, v: Any) -> Optional[str]:
        return _blank(v)

    @field_validator(
        "mufc_goals", "opponent_goals", "shootout_mufc", "shootout_opponent", "attendance",
        mode="before",
    )
    @classmethod
    def _counts(cls, v: Any) -> Optional[int]:
        v = _blank(v)
        if v is None:
            return None
        if not re.fullmatch(r"[0-9]+", v):
            raise ValueError(f"must be a whole number, got {v!r}")
        return int(v)


# ---------------------------------------------------------------- 7-2 to 7-5 staff


class StaffMember(_Row):
    staff_id: str
    full_name: str
    known_as: Optional[str] = None
    date_of_birth: Optional[str] = None
    canonical_player_id: Optional[str] = None
    owner_id: Optional[str] = None
    needs_review: bool

    @field_validator("staff_id", mode="before")
    @classmethod
    def _staff_id(cls, v: Any) -> str:
        v = _pattern(v, _STAFF_ID_RE, "staff_id")
        if v is None:
            raise ValueError("staff_id is required")
        return v

    @field_validator("known_as", mode="before")
    @classmethod
    def _known(cls, v: Any) -> Optional[str]:
        return _blank(v)

    @field_validator("date_of_birth", mode="before")
    @classmethod
    def _dob(cls, v: Any) -> Optional[str]:
        return _pattern(v, _DATE_RE, "date_of_birth")

    @field_validator("canonical_player_id", mode="before")
    @classmethod
    def _player(cls, v: Any) -> Optional[str]:
        v = _blank(v)
        return validate_player_id(v) if v is not None else None

    @field_validator("owner_id", mode="before")
    @classmethod
    def _owner(cls, v: Any) -> Optional[str]:
        return _pattern(v, _OWNER_ID_RE, "owner_id")


class StaffRole(_Row):
    role_code: str
    role_name: str
    role_group: str
    description: Optional[str] = None


class AppointmentType(str, Enum):
    PERMANENT = "permanent"
    CARETAKER = "caretaker"
    INTERIM = "interim"
    JOINT = "joint"


class StaffTenure(_Row):
    tenure_id: str
    staff_id: str
    role_code: str
    team_code: str
    title_as_used: Optional[str] = None
    appointment_type: AppointmentType
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    end_reason: Optional[str] = None
    tenure_note: Optional[str] = None
    needs_review: bool

    @field_validator("tenure_id", mode="before")
    @classmethod
    def _tenure_id(cls, v: Any) -> str:
        v = _pattern(v, _TENURE_ID_RE, "tenure_id")
        if v is None:
            raise ValueError("tenure_id is required")
        return v

    @field_validator("staff_id", mode="before")
    @classmethod
    def _staff_id(cls, v: Any) -> str:
        v = _pattern(v, _STAFF_ID_RE, "staff_id")
        if v is None:
            raise ValueError("staff_id is required")
        return v

    @field_validator("start_date", "end_date", mode="before")
    @classmethod
    def _dates(cls, v: Any) -> Optional[str]:
        return _pattern(v, _DATE_RE, "tenure date")

    @field_validator("title_as_used", "end_reason", "tenure_note", mode="before")
    @classmethod
    def _optional_text(cls, v: Any) -> Optional[str]:
        return _blank(v)


class LinkBasis(str, Enum):
    DOCUMENTED = "documented"
    DERIVED_FROM_TENURE = "derived_from_tenure"


class MatchStaff(_Row):
    match_id: str
    staff_id: str
    role_code: str
    tenure_id: Optional[str] = None
    link_basis: LinkBasis
    in_charge_of_team: bool
    absence_note: Optional[str] = None
    needs_review: bool

    @field_validator("match_id", mode="before")
    @classmethod
    def _match_id(cls, v: Any) -> str:
        v = _pattern(v, _MATCH_ID_RE, "match_id")
        if v is None:
            raise ValueError("match_id is required")
        return v

    @field_validator("staff_id", mode="before")
    @classmethod
    def _staff_id(cls, v: Any) -> str:
        v = _pattern(v, _STAFF_ID_RE, "staff_id")
        if v is None:
            raise ValueError("staff_id is required")
        return v

    @field_validator("tenure_id", mode="before")
    @classmethod
    def _tenure_id(cls, v: Any) -> Optional[str]:
        return _pattern(v, _TENURE_ID_RE, "tenure_id")

    @field_validator("in_charge_of_team", mode="before")
    @classmethod
    def _in_charge(cls, v: Any) -> bool:
        return _strict_bool(v)

    @field_validator("absence_note", mode="before")
    @classmethod
    def _note(cls, v: Any) -> Optional[str]:
        return _blank(v)


# ---------------------------------------------------------------- 7-6 to 7-8 ownership and finance


class OwnerType(str, Enum):
    INDIVIDUAL = "individual"
    FAMILY_GROUP = "family_group"
    COMPANY = "company"
    PUBLIC_SHAREHOLDERS = "public_shareholders"
    OTHER_INSTITUTION = "other_institution"


class Owner(_Row):
    owner_id: str
    owner_name: str
    owner_type: OwnerType
    controlled_by_owner_id: Optional[str] = None
    staff_id: Optional[str] = None
    needs_review: bool

    @field_validator("owner_id", mode="before")
    @classmethod
    def _owner_id(cls, v: Any) -> str:
        v = _pattern(v, _OWNER_ID_RE, "owner_id")
        if v is None:
            raise ValueError("owner_id is required")
        return v

    @field_validator("controlled_by_owner_id", mode="before")
    @classmethod
    def _controller(cls, v: Any) -> Optional[str]:
        return _pattern(v, _OWNER_ID_RE, "controlled_by_owner_id")

    @field_validator("staff_id", mode="before")
    @classmethod
    def _staff(cls, v: Any) -> Optional[str]:
        return _pattern(v, _STAFF_ID_RE, "staff_id")


class ControlRole(str, Enum):
    CONTROLLING = "controlling"
    SIGNIFICANT_MINORITY = "significant_minority"
    MINORITY = "minority"
    PUBLIC_FLOAT = "public_float"


class OwnershipStake(_Row):
    stake_id: str
    owner_id: str
    holding_entity: Optional[str] = None
    start_date: str
    end_date: Optional[str] = None
    equity_share_pct: Optional[float] = None
    voting_share_pct: Optional[float] = None
    control_role: ControlRole
    stake_note: Optional[str] = None
    needs_review: bool

    @field_validator("stake_id", mode="before")
    @classmethod
    def _stake_id(cls, v: Any) -> str:
        v = _pattern(v, _STAKE_ID_RE, "stake_id")
        if v is None:
            raise ValueError("stake_id is required")
        return v

    @field_validator("owner_id", mode="before")
    @classmethod
    def _owner_id(cls, v: Any) -> str:
        v = _pattern(v, _OWNER_ID_RE, "owner_id")
        if v is None:
            raise ValueError("owner_id is required")
        return v

    @field_validator("start_date", "end_date", mode="before")
    @classmethod
    def _dates(cls, v: Any) -> Optional[str]:
        return _pattern(v, _DATE_RE, "stake date")

    @field_validator("equity_share_pct", "voting_share_pct", mode="before")
    @classmethod
    def _pct(cls, v: Any) -> Optional[float]:
        v = _number(v, "share percentage")
        if v is not None and not 0 <= v <= 100:
            raise ValueError(f"share percentage out of range: {v}")
        return v

    @field_validator("holding_entity", "stake_note", mode="before")
    @classmethod
    def _optional_text(cls, v: Any) -> Optional[str]:
        return _blank(v)


class FinanceEvent(_Row):
    event_id: str
    event_date: str
    event_type: str
    owner_id: Optional[str] = None
    amount_gbp: Optional[float] = None
    reported_amount: Optional[float] = None
    reported_currency: Optional[str] = None
    debt_borrower_entity: Optional[str] = None
    event_note: Optional[str] = None
    needs_review: bool

    @field_validator("event_id", mode="before")
    @classmethod
    def _event_id(cls, v: Any) -> str:
        v = _pattern(v, _EVENT_ID_RE, "event_id")
        if v is None:
            raise ValueError("event_id is required")
        return v

    @field_validator("event_date", mode="before")
    @classmethod
    def _date(cls, v: Any) -> Optional[str]:
        return _pattern(v, _DATE_RE, "event_date")

    @field_validator("owner_id", mode="before")
    @classmethod
    def _owner(cls, v: Any) -> Optional[str]:
        return _pattern(v, _OWNER_ID_RE, "owner_id")

    @field_validator("amount_gbp", "reported_amount", mode="before")
    @classmethod
    def _amount(cls, v: Any) -> Optional[float]:
        return _number(v, "amount")

    @field_validator("reported_currency", "debt_borrower_entity", "event_note", mode="before")
    @classmethod
    def _optional_text(cls, v: Any) -> Optional[str]:
        return _blank(v)


class ClubFinanceYear(_Row):
    fiscal_year_id: str
    reporting_entity: str
    period_end_date: str
    season_id: str
    gross_debt: Optional[float] = None
    cash: Optional[float] = None
    net_debt: Optional[float] = None
    finance_costs: Optional[float] = None
    net_transfer_payables: Optional[float] = None
    finance_note: Optional[str] = None
    needs_review: bool

    @field_validator("period_end_date", mode="before")
    @classmethod
    def _date(cls, v: Any) -> Optional[str]:
        return _pattern(v, _DATE_RE, "period_end_date")

    @field_validator("season_id", mode="before")
    @classmethod
    def _season(cls, v: Any) -> str:
        return validate_season_id(v)

    @field_validator("gross_debt", "cash", "net_debt", "finance_costs", "net_transfer_payables", mode="before")
    @classmethod
    def _money(cls, v: Any) -> Optional[float]:
        return _number(v, "amount")

    @field_validator("finance_note", mode="before")
    @classmethod
    def _note(cls, v: Any) -> Optional[str]:
        return _blank(v)
