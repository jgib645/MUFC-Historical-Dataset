"""Typed row models for DATA_DICTIONARY Part 7 (matches, staff, ownership and finance).

Datasets 16 to 25, owner-approved 2026-12-06 (P-7-1 to P-7-14):

- ``Match`` — dataset 16, ``mufc_matches.csv`` (§7-1)
- ``Staff`` — dataset 17, ``mufc_staff.csv`` (§7-2)
- ``StaffRole`` — dataset 18, ``staff_roles.csv`` (§7-3)
- ``StaffTenure`` — dataset 19, ``mufc_staff_tenures.csv`` (§7-4)
- ``MatchStaff`` — dataset 20, ``mufc_match_staff.csv`` (§7-5)
- ``Owner`` — dataset 21, ``mufc_owners.csv`` (§7-6)
- ``OwnershipStake`` — dataset 22, ``mufc_ownership_stakes.csv`` (§7-7)
- ``FinanceEvent`` — dataset 23, ``mufc_finance_events.csv`` (§7-8)
- ``ClubFinances`` — dataset 24, ``mufc_club_finances.csv`` (§7-8)
- ``Team`` — dataset 25, ``teams.csv`` (§7-3)

Field names follow the §7 tables; value + ``_status`` (+ ``_precision``) pairs follow Part 1 §2. The
published CSVs carry extra convenience and provenance columns (display names, granularity, source URLs),
so these models ignore columns they do not declare. Cross-dataset rules (§7-9: keys, foreign keys, one
person in charge per match, tenure intervals) are checked in ``tests/test_part7_data.py``.
"""

from __future__ import annotations

import re
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, field_validator, model_validator

from src.schema.common import Precision, ValueStatus

_NUMERIC_STATES = {ValueStatus.OBSERVED, ValueStatus.CALCULATED, ValueStatus.DISPUTED, ValueStatus.ZERO}


def _blank_to_none(value: Any) -> Any:
    if isinstance(value, str) and not value.strip():
        return None
    return value


def _bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str) and value.strip().lower() in {"true", "false"}:
        return value.strip().lower() == "true"
    raise ValueError(f"expected a boolean or 'true'/'false', got {value!r}")


def _check_id(value: Any, prefix: str) -> str:
    text = str(value or "").strip()
    if not re.fullmatch(prefix + r"\d{5}", text):
        raise ValueError(f"expected {prefix}#####, got {value!r}")
    return text


class _Part7Row(BaseModel):
    """Shared behaviour: blanks become None, booleans are strict, unknown is never zero."""

    model_config = ConfigDict(frozen=True, extra="ignore")

    @model_validator(mode="before")
    @classmethod
    def _blanks(cls, data: Any) -> Any:
        if isinstance(data, dict):
            return {k: _blank_to_none(v) for k, v in data.items()}
        return data

    @field_validator("needs_review", mode="before", check_fields=False)
    @classmethod
    def _needs_review(cls, value: Any) -> bool:
        return _bool(value)

    @model_validator(mode="after")
    def _value_states(self) -> "_Part7Row":
        """A stored value needs a state that supports it; ``zero`` only with 0; unknown is never 0."""
        for name in type(self).model_fields:
            if not name.endswith("_status"):
                continue
            base = name[: -len("_status")]
            if base not in type(self).model_fields:
                continue
            value, status = getattr(self, base), getattr(self, name)
            if value is None or isinstance(value, (str, bool)) or status is None:
                continue
            if status not in _NUMERIC_STATES:
                raise ValueError(f"{base}: value {value!r} stored with status {status.value!r}")
            if status is ValueStatus.ZERO and value != 0:
                raise ValueError(f"{base}: status 'zero' with value {value!r}")
        return self


class Match(_Part7Row):
    match_id: str
    season_id: str
    competition_code: str
    match_date: Optional[str] = None
    match_date_status: Optional[ValueStatus] = None
    match_status: str
    counts_as_competitive: bool
    venue_type: Optional[str] = None
    venue_type_status: Optional[ValueStatus] = None
    ground_name: Optional[str] = None
    ground_name_status: Optional[ValueStatus] = None
    opponent_name: str
    raw_opponent_name: Optional[str] = None
    round_or_stage: Optional[str] = None
    round_or_stage_status: Optional[ValueStatus] = None
    raw_round_name: Optional[str] = None
    tie_marker: Optional[str] = None
    mufc_goals: Optional[int] = None
    mufc_goals_status: Optional[ValueStatus] = None
    opponent_goals: Optional[int] = None
    opponent_goals_status: Optional[ValueStatus] = None
    decided_by: Optional[str] = None
    decided_by_status: Optional[ValueStatus] = None
    shootout_mufc: Optional[int] = None
    shootout_mufc_status: Optional[ValueStatus] = None
    shootout_opponent: Optional[int] = None
    shootout_opponent_status: Optional[ValueStatus] = None
    result: Optional[str] = None
    result_status: Optional[ValueStatus] = None
    attendance: Optional[int] = None
    attendance_status: Optional[ValueStatus] = None
    attendance_precision: Optional[Precision] = None
    needs_review: bool

    _m = field_validator("match_id")(classmethod(lambda cls, v: _check_id(v, "M")))
    _c = field_validator("counts_as_competitive", mode="before")(classmethod(lambda cls, v: _bool(v)))

    @field_validator("match_status")
    @classmethod
    def _status(cls, v: str) -> str:
        if v not in {"played", "abandoned", "void", "expunged", "awarded"}:
            raise ValueError(f"match_status {v!r}")
        return v

    @field_validator("venue_type")
    @classmethod
    def _venue(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and v not in {"home", "away", "neutral"}:
            raise ValueError(f"venue_type {v!r}")
        return v

    @field_validator("result")
    @classmethod
    def _result(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and v not in {"win", "draw", "loss"}:
            raise ValueError(f"result {v!r}")
        return v


class Staff(_Part7Row):
    staff_id: str
    full_name: str
    known_as: Optional[str] = None
    date_of_birth: Optional[str] = None
    date_of_birth_status: Optional[ValueStatus] = None
    canonical_player_id: Optional[str] = None
    canonical_player_id_status: Optional[ValueStatus] = None
    owner_id: Optional[str] = None
    needs_review: bool

    _s = field_validator("staff_id")(classmethod(lambda cls, v: _check_id(v, "S")))


class StaffRole(_Part7Row):
    role_code: str
    role_name: str
    role_group: str
    description: Optional[str] = None

    @field_validator("role_group")
    @classmethod
    def _group(cls, v: str) -> str:
        if v not in {"head_of_team", "coaching_staff", "football_executive"}:
            raise ValueError(f"role_group {v!r}")
        return v


class Team(_Part7Row):
    team_code: str


class StaffTenure(_Part7Row):
    tenure_id: str
    staff_id: str
    role_code: str
    team_code: str
    title_as_used: str
    appointment_type: Optional[str] = None
    appointment_type_status: Optional[ValueStatus] = None
    start_date: Optional[str] = None
    start_date_status: Optional[ValueStatus] = None
    end_date: Optional[str] = None
    end_date_status: Optional[ValueStatus] = None
    end_reason: Optional[str] = None
    tenure_note: Optional[str] = None
    needs_review: bool

    _t = field_validator("tenure_id")(classmethod(lambda cls, v: _check_id(v, "T")))
    _s = field_validator("staff_id")(classmethod(lambda cls, v: _check_id(v, "S")))


class MatchStaff(_Part7Row):
    match_id: str
    staff_id: str
    role_code: str
    tenure_id: Optional[str] = None
    link_basis: str
    in_charge_of_team: Optional[bool] = None
    in_charge_of_team_status: Optional[ValueStatus] = None
    absence_note: Optional[str] = None
    needs_review: bool

    _i = field_validator("in_charge_of_team", mode="before")(
        classmethod(lambda cls, v: None if v is None else _bool(v))
    )

    @field_validator("link_basis")
    @classmethod
    def _basis(cls, v: str) -> str:
        if v not in {"derived_from_tenure", "documented"}:
            raise ValueError(f"link_basis {v!r}")
        return v

    @model_validator(mode="after")
    def _derived_needs_tenure(self) -> "MatchStaff":
        if self.link_basis == "derived_from_tenure" and not self.tenure_id:
            raise ValueError("derived_from_tenure rows need a tenure_id")
        return self


class Owner(_Part7Row):
    owner_id: str
    owner_name: str
    owner_type: str
    controlled_by_owner_id: Optional[str] = None
    staff_id: Optional[str] = None
    needs_review: bool

    @field_validator("owner_type")
    @classmethod
    def _type(cls, v: str) -> str:
        if v not in {"individual", "family_group", "company", "public_shareholders", "other_institution"}:
            raise ValueError(f"owner_type {v!r}")
        return v


class OwnershipStake(_Part7Row):
    stake_id: str
    owner_id: str
    holding_entity: str
    start_date: Optional[str] = None
    start_date_status: Optional[ValueStatus] = None
    end_date: Optional[str] = None
    end_date_status: Optional[ValueStatus] = None
    equity_share_pct: Optional[float] = None
    equity_share_pct_status: Optional[ValueStatus] = None
    equity_share_pct_precision: Optional[Precision] = None
    voting_share_pct: Optional[float] = None
    voting_share_pct_status: Optional[ValueStatus] = None
    voting_share_pct_precision: Optional[Precision] = None
    control_role: Optional[str] = None
    control_role_status: Optional[ValueStatus] = None
    stake_note: Optional[str] = None
    needs_review: bool

    @model_validator(mode="after")
    def _pct_range(self) -> "OwnershipStake":
        for name in ("equity_share_pct", "voting_share_pct"):
            v = getattr(self, name)
            if v is not None and not 0 <= v <= 100:
                raise ValueError(f"{name} {v} outside 0-100")
        return self


class FinanceEvent(_Part7Row):
    event_id: str
    event_date: Optional[str] = None
    event_date_status: Optional[ValueStatus] = None
    event_type: str
    owner_id: Optional[str] = None
    amount_gbp: Optional[float] = None
    amount_gbp_status: Optional[ValueStatus] = None
    amount_gbp_precision: Optional[Precision] = None
    reported_amount: Optional[float] = None
    reported_currency: Optional[str] = None
    debt_borrower_entity: Optional[str] = None
    event_note: Optional[str] = None
    needs_review: bool


class ClubFinances(_Part7Row):
    fiscal_year_id: str
    reporting_entity: str
    period_end_date: Optional[str] = None
    season_id: Optional[str] = None
    gross_debt: Optional[float] = None
    gross_debt_status: Optional[ValueStatus] = None
    gross_debt_precision: Optional[Precision] = None
    cash: Optional[float] = None
    cash_status: Optional[ValueStatus] = None
    cash_precision: Optional[Precision] = None
    net_debt: Optional[float] = None
    net_debt_status: Optional[ValueStatus] = None
    finance_costs: Optional[float] = None
    finance_costs_status: Optional[ValueStatus] = None
    finance_costs_precision: Optional[Precision] = None
    net_transfer_payables: Optional[float] = None
    net_transfer_payables_status: Optional[ValueStatus] = None
    net_transfer_payables_precision: Optional[Precision] = None
    finance_note: Optional[str] = None
    needs_review: bool
