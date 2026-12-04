"""Typed row models for the finals and honors datasets (DATA_DICTIONARY Part 2c, SPEC §2.3).

- ``HonorsRecord`` — dataset 5, ``mufc_honors.csv`` (Part 2c-1): one row per player's
  association with one title win; key ``(canonical_player_id, competition_code,
  season_id)`` (P-2c-2).
- ``FinalsRecord`` — dataset 4, ``mufc_finals.csv`` (Part 2c-2): one row per documented
  participation in one match of one won final; key ``(canonical_player_id,
  competition_code, season_id, final_match_marker)`` (P-2c-7).

Field names and declaration order follow the dictionary tables exactly. Value-state
pairs use :func:`src.schema.common.validate_value_state` under the uniform pair rule:
a present value requires its status; a present status is checked against the stored
value. The ``goals_in_final`` / ``assists_in_final`` triples are normalized via
:func:`src.schema.common.validate_metric` (§2, D-05). Cross-dataset rules (FK checks,
season validity range P-2a-4, key uniqueness P-2c-2/P-2c-7, and the P-2c-9
honors↔finals consistency rule) are out of scope for a single-row model.
"""

from __future__ import annotations

import re
from enum import Enum
from typing import Any, Mapping, Optional

from pydantic import BaseModel, ConfigDict, field_validator, model_validator

from src.schema.common import (
    Precision,
    ValueStatus,
    parse_partial_date,
    validate_competition_code,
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


def _normalize_partial_date(value: Any, label: str) -> Optional[str]:
    """Blank → ``None``; otherwise parse and store the normalized text."""
    text = _blank_to_none(value)
    if text is None:
        return None
    return str(parse_partial_date(text))


# final_match_marker (Part 1 §4 row 4): fixed single-match / leg markers, plus
# ordinal replays. ``replay_N`` requires a positive N with no leading zeros; the
# dictionary only fixes "ordinal" — the exact token shape is an implementation
# choice recorded in the test suite and completion report.
_LEG_MARKERS = frozenset({"single_match", "first_leg", "second_leg"})
_REPLAY_MARKER_RE = re.compile(r"^replay_[1-9][0-9]*$")


def _validate_final_match_marker(value: Any) -> str:
    """Key component: ``single_match``, ``first_leg``, ``second_leg`` or ordinal ``replay_N``."""
    if not isinstance(value, str):
        raise ValueError(f"final_match_marker must be a string; got {type(value).__name__}")
    if value in _LEG_MARKERS:
        return value
    if _REPLAY_MARKER_RE.fullmatch(value):
        return value
    raise ValueError(
        f"invalid final_match_marker {value!r}; expected single_match, first_leg, "
        "second_leg or replay_N (e.g. replay_1)"
    )


def _normalize_finals_metrics(data: Mapping[str, Any]) -> dict[str, Any]:
    """Normalize every present ``<metric>`` triple (the common.Metric pattern).

    Triples whose ``_status`` is missing are left untouched; the row rules
    report them as required. §2 value-state rules apply, and a missing
    precision on a present value normalizes to ``exact`` (D-05). Nothing is
    invented: unknown never becomes zero.
    """
    result = dict(data)
    for name in ("goals_in_final", "assists_in_final"):
        status_key = f"{name}_status"
        if result.get(status_key) is None:
            continue
        value, status, precision = validate_metric(
            result.get(name), result[status_key], result.get(f"{name}_precision")
        )
        result[name] = value
        result[status_key] = status
        result[f"{name}_precision"] = precision
    return result


class TitleInvolvement(str, Enum):
    """P-2c-3 ordered involvement levels (the highest documented level)."""

    SQUAD_MEMBER = "squad_member"
    COMPETITION_APPEARANCE = "competition_appearance"
    FINAL_APPEARANCE = "final_appearance"
    FINAL_CONTRIBUTION = "final_contribution"


class HonorsRecord(BaseModel):
    """One row of ``mufc_honors.csv`` (dataset 5; Part 2c-1).

    Key ``(canonical_player_id, competition_code, season_id)`` (P-2c-2); a row
    exists only where documented evidence ties the player to the winning squad.
    ``title_involvement_status`` and ``title_date_status`` are required on every
    row — even when the value is absent (e.g. value None with status 'unknown').
    Cross-dataset rules (FK checks, P-2a-4 season range, key uniqueness, P-2c-9)
    are out of scope for this single-row model.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    canonical_player_id: str
    competition_code: str
    season_id: str
    title_involvement: Optional[TitleInvolvement] = None
    title_involvement_status: Optional[ValueStatus] = None
    other_contribution_note: Optional[str] = None
    title_date: Optional[str] = None
    title_date_status: Optional[ValueStatus] = None
    title_date_approximate: Optional[bool] = None
    needs_review: bool

    # --- field validators -----------------------------------------------------

    @field_validator("canonical_player_id")
    @classmethod
    def _check_canonical_player_id(cls, value):
        return validate_player_id(value)

    @field_validator("competition_code")
    @classmethod
    def _check_competition_code(cls, value):
        return validate_competition_code(value)

    @field_validator("season_id")
    @classmethod
    def _check_season_id(cls, value):
        return validate_season_id(value)

    @field_validator("other_contribution_note", mode="before")
    @classmethod
    def _blank_other_contribution_note(cls, value):
        return _blank_to_none(value)

    @field_validator("title_date", mode="before")
    @classmethod
    def _normalize_title_date(cls, value):
        return _normalize_partial_date(value, "title_date")

    @field_validator("needs_review", "title_date_approximate", mode="before")
    @classmethod
    def _strict_booleans(cls, value, info):
        return _strict_bool(value, info.field_name)

    # --- row-level rules ---------------------------------------------------------

    @model_validator(mode="after")
    def _check_row_rules(self) -> "HonorsRecord":
        errors: list[str] = []
        # 1. Value-state pairs (§2 uniform pair rule + validate_value_state).
        for value_field, status_field in (
            ("title_involvement", "title_involvement_status"),
            ("title_date", "title_date_status"),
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
        # 2. Required columns (dictionary): both status siblings must be present on
        #    every row — even when the value is absent (e.g. None with 'unknown').
        for status_field in ("title_involvement_status", "title_date_status"):
            if getattr(self, status_field) is None:
                errors.append(f"{status_field} is required on every row")
        if errors:
            raise ValueError("; ".join(errors))
        return self


class FinalsRecord(BaseModel):
    """One row of ``mufc_finals.csv`` (dataset 4; Part 2c-2).

    Key ``(canonical_player_id, competition_code, season_id, final_match_marker)``
    (P-2c-7); a row exists for a documented appearance in a won final.
    ``final_match_date_status``, ``goals_in_final_status`` and
    ``assists_in_final_status`` are required on every row — even when the value is
    absent; ``_precision`` is optional and defaults to exact when a value is present
    (D-05). Cross-dataset rules (FK checks, P-2a-4 season range, key uniqueness, the
    same date repeating for every player in a match, P-2c-9) are out of scope here.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    canonical_player_id: str
    competition_code: str
    season_id: str
    final_match_marker: str

    # --- value-state pair + metric triples in dictionary order -------------------

    final_match_date: Optional[str] = None
    final_match_date_status: Optional[ValueStatus] = None
    final_match_date_approximate: Optional[bool] = None

    # Typed Any on purpose so raw bool/float inputs reach the normalizer and are
    # rejected there with a clear message instead of being silently coerced.
    goals_in_final: Any = None
    goals_in_final_status: Optional[ValueStatus] = None
    goals_in_final_precision: Optional[Precision] = None

    assists_in_final: Any = None
    assists_in_final_status: Optional[ValueStatus] = None
    assists_in_final_precision: Optional[Precision] = None

    # --- field validators -----------------------------------------------------

    @field_validator("canonical_player_id")
    @classmethod
    def _check_canonical_player_id(cls, value):
        return validate_player_id(value)

    @field_validator("competition_code")
    @classmethod
    def _check_competition_code(cls, value):
        return validate_competition_code(value)

    @field_validator("season_id")
    @classmethod
    def _check_season_id(cls, value):
        return validate_season_id(value)

    @field_validator("final_match_marker", mode="before")
    @classmethod
    def _check_final_match_marker(cls, value):
        return _validate_final_match_marker(value)

    @field_validator("final_match_date", mode="before")
    @classmethod
    def _normalize_final_match_date(cls, value):
        return _normalize_partial_date(value, "final_match_date")

    @field_validator("final_match_date_approximate", mode="before")
    @classmethod
    def _strict_bools(cls, value, info):
        return _strict_bool(value, info.field_name)

    # --- row-level rules ---------------------------------------------------------

    @model_validator(mode="before")
    @classmethod
    def _normalize_metrics(cls, data: Any) -> Any:
        if isinstance(data, Mapping):
            return _normalize_finals_metrics(data)
        return data

    @model_validator(mode="after")
    def _check_row_rules(self) -> "FinalsRecord":
        errors: list[str] = []
        # 1. Date value-state pair (§2 uniform pair rule + validate_value_state).
        if self.final_match_date is not None and self.final_match_date_status is None:
            errors.append("final_match_date_status is required when final_match_date is present")
        elif self.final_match_date_status is not None:
            try:
                validate_value_state(self.final_match_date, self.final_match_date_status)
            except ValueError as exc:
                errors.append(str(exc))
        # 2. Required status siblings on every row (Part 2c-2 table), even when the
        #    value is absent (e.g. None with status 'unknown').
        for name in ("final_match_date", "goals_in_final", "assists_in_final"):
            if getattr(self, f"{name}_status") is None:
                errors.append(f"{name}_status is required on every row")
        if errors:
            raise ValueError("; ".join(errors))
        return self
