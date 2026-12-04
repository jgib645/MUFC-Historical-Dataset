"""Shared identifier, date, and value-state vocabulary for the MUFC dataset schema.

Part 1B-1 deliverable. Authority: ``docs/DATA_DICTIONARY.md`` (cited per item).
This module is self-contained on purpose; it must not import from
``src.schema.models`` (which carries a different, off-limits enum vocabulary).
"""

from __future__ import annotations

import calendar
import re
from dataclasses import dataclass
from enum import Enum
from typing import Any, Mapping, Optional

from pydantic import BaseModel, ConfigDict, model_validator


# ---------------------------------------------------------------------------
# Value-state vocabulary (DATA_DICTIONARY §2; D-03/D-05) and provenance (§3; D-04)
# ---------------------------------------------------------------------------


class ValueStatus(str, Enum):
    """The seven metric value states; tokens are lowercase snake_case (§2)."""

    OBSERVED = "observed"
    ZERO = "zero"
    UNKNOWN = "unknown"
    NOT_TRACKED = "not_tracked"
    NOT_APPLICABLE = "not_applicable"
    CALCULATED = "calculated"
    DISPUTED = "disputed"


class Precision(str, Enum):
    """Precision vocabulary for numeric metrics (§2; D-05)."""

    EXACT = "exact"
    AT_LEAST = "at_least"
    PARTIAL = "partial"


class ConflictStatus(str, Enum):
    """Candidate-record conflict states.

    §2 state precedence enumerates four tokens; the §3 table shows three.
    Owner decision: implement all four.
    """

    NONE = "none"
    OPEN = "open"
    RESOLVED = "resolved"
    PUBLISHED_QUALIFIED = "published_qualified"


class DataOrigin(str, Enum):
    """Provenance ``data_origin`` set (§3; D-04; confirmed against SPEC §6.1–§6.4)."""

    RAW_OBSERVATION = "raw_observation"
    NORMALIZED = "normalized"
    RECONCILED = "reconciled"
    DERIVED = "derived"


class VerificationStatus(str, Enum):
    """Provisional ``verification_status`` set (§3; D-04; U-3)."""

    SINGLE_SOURCE = "single_source"
    CORROBORATED = "corroborated"
    VERIFIED = "verified"


class Confidence(str, Enum):
    """Provisional ``confidence`` set (§3; D-04; U-3)."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


# ---------------------------------------------------------------------------
# Identifier validators (DATA_DICTIONARY §1; D-01/D-02; P-1b-1; P-2a-1)
# ---------------------------------------------------------------------------

_PLAYER_ID_RE = re.compile(r"^P[0-9]{5}$")
_NOTE_ID_RE = re.compile(r"^N[0-9]{5,}$")
_OBSERVATION_ID_RE = re.compile(r"^O[0-9]{5,}$")
_SEASON_ID_RE = re.compile(r"^([0-9]{4})-([0-9]{2})$")
_COMPETITION_CODE_RE = re.compile(r"^[A-Z][A-Z0-9_]{2,39}$")


def _require_str(value: Any) -> str:
    if not isinstance(value, str):
        raise ValueError(f"expected a string, got {type(value).__name__}")
    return value


def validate_player_id(value: Any) -> str:
    """``canonical_player_id``: ``P`` + zero-padded five-digit sequence (D-01)."""
    text = _require_str(value)
    if not _PLAYER_ID_RE.fullmatch(text):
        raise ValueError(f"invalid canonical_player_id {text!r}; expected P##### (e.g. P00001)")
    return text


def validate_note_id(value: Any) -> str:
    """Surrogate key for note rows: ``N`` + five or more digits (e.g. ``N00001``, ``N123456``).

    §4 dataset row 9 shows the illustrative surrogate keys (``N00001``, …) without
    fixing a digit count; match five or more because rows can exceed 99,999.
    Player ids stay exactly five digits (D-01).
    """
    text = _require_str(value)
    if not _NOTE_ID_RE.fullmatch(text):
        raise ValueError(f"invalid note_id {text!r}; expected N followed by five or more digits (e.g. N00001)")
    return text


def validate_observation_id(value: Any) -> str:
    """Surrogate key for observation rows: ``O`` + five or more digits (e.g. ``O00001``, ``O1234567``).

    §4 dataset row 10 shows the illustrative surrogate keys (``O00001``, …) without
    fixing a digit count; match five or more because observation rows can exceed
    99,999. Player ids stay exactly five digits (D-01).
    """
    text = _require_str(value)
    if not _OBSERVATION_ID_RE.fullmatch(text):
        raise ValueError(f"invalid observation_id {text!r}; expected O followed by five or more digits (e.g. O00001)")
    return text


def validate_season_id(value: Any) -> str:
    """``season_id``: ``YYYY-YY``; end year = two digits of start+1 (§1; D-02)."""
    text = _require_str(value)
    match = _SEASON_ID_RE.fullmatch(text)
    if not match:
        raise ValueError(f"invalid season_id {text!r}; expected YYYY-YY (e.g. 1907-08)")
    start, end = int(match.group(1)), int(match.group(2))
    if end != (start + 1) % 100:
        raise ValueError(f"invalid season_id {text!r}; end year must be two digits of start+1")
    return text


def validate_competition_code(value: Any) -> str:
    """``competition_code`` format per P-2a-1: ``[A-Z][A-Z0-9_]{2,39}``."""
    text = _require_str(value)
    if not _COMPETITION_CODE_RE.fullmatch(text):
        raise ValueError(f"invalid competition_code {text!r}; expected [A-Z][A-Z0-9_]{{2,39}}")
    return text


def validate_nation_code(value: Any) -> str:
    """``nation_code`` format is not fixed in the dictionary (illustrative ENG/NIR).

    Permissive fallback: non-empty string containing no whitespace.
    """
    text = _require_str(value)
    if not re.fullmatch(r"\S+", text):
        raise ValueError(f"invalid nation_code {text!r}; expected a non-empty token with no whitespace")
    return text


# ---------------------------------------------------------------------------
# Partial dates (year / optional month / optional day)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class PartialDate:
    """A calendar year with an optional month and/or day; normalized in ``__str__``."""

    year: int
    month: Optional[int] = None
    day: Optional[int] = None

    def __post_init__(self) -> None:
        if isinstance(self.year, bool) or not isinstance(self.year, int):
            raise ValueError(f"year must be an integer, got {type(self.year).__name__}")
        if self.month is not None:
            if isinstance(self.month, bool) or not isinstance(self.month, int) or not 1 <= self.month <= 12:
                raise ValueError(f"month must be between 1 and 12, got {self.month!r}")
        if self.day is not None:
            if isinstance(self.day, bool) or not isinstance(self.day, int):
                raise ValueError(f"day must be an integer, got {type(self.day).__name__}")
            if self.month is None:
                raise ValueError("a day without a month is inconsistent")
            max_day = calendar.monthrange(self.year, self.month)[1]
            if not 1 <= self.day <= max_day:
                raise ValueError(f"day {self.day} out of range for year {self.year}, month {self.month}")

    def __str__(self) -> str:
        """Normalized text: ``YYYY``, ``YYYY-MM`` or ``YYYY-MM-DD``."""
        if self.day is not None:
            if self.month is None:  # unreachable after validation; guard anyway
                raise ValueError("a day without a month is inconsistent")
            return f"{self.year:04d}-{self.month:02d}-{self.day:02d}"
        if self.month is not None:
            return f"{self.year:04d}-{self.month:02d}"
        return f"{self.year:04d}"


_PARTIAL_DATE_RE = re.compile(r"^([0-9]{4})(?:-([0-9]{2}))?(?:-([0-9]{2}))?$")


def parse_partial_date(raw: Any) -> PartialDate:
    """Parse ``YYYY`` / ``YYYY-MM`` / ``YYYY-MM-DD`` with real-calendar checks.

    Anything else (including None, single-digit parts, and impossible dates such
    as 1900-02-29) raises ValueError.
    """
    text = _require_str(raw)
    match = _PARTIAL_DATE_RE.fullmatch(text)
    if not match:
        raise ValueError(f"invalid partial date {text!r}; expected YYYY, YYYY-MM or YYYY-MM-DD")
    year = int(match.group(1))
    month = int(match.group(2)) if match.group(2) is not None else None
    day = int(match.group(3)) if match.group(3) is not None else None
    try:
        return PartialDate(year=year, month=month, day=day)
    except ValueError as exc:
        raise ValueError(f"invalid partial date {text!r}: {exc}") from exc


def partial_date_leq(a_text: str, b_text: str) -> bool:
    """Lexicographic ≤ over the components both dates share (year, then month,
    then day); equal at shared precision passes.

    Shared ordering helper for reduced-precision dates (Part 1B-4a). Inputs are
    normalized via :func:`parse_partial_date`, so anything other than ``YYYY``,
    ``YYYY-MM`` or ``YYYY-MM-DD`` raises ValueError. A missing component on
    either side ends the comparison: the dates are equal at that shared
    precision and the result is True; only a strictly later shared component
    yields False.
    """
    a = parse_partial_date(a_text)
    b = parse_partial_date(b_text)
    for attr in ("year", "month", "day"):
        av, bv = getattr(a, attr), getattr(b, attr)
        if av is None or bv is None:
            return True  # no further shared component — equal at shared precision
        if av < bv:
            return True
        if av > bv:
            return False
    return True


# ---------------------------------------------------------------------------
# Metric value normalization (DATA_DICTIONARY §2; D-03/D-05; U-25)
# ---------------------------------------------------------------------------

_VALUELESS_STATES = frozenset(
    {ValueStatus.UNKNOWN, ValueStatus.NOT_TRACKED, ValueStatus.NOT_APPLICABLE}
)


def _coerce_status(status: Any) -> ValueStatus:
    if isinstance(status, ValueStatus):
        return status
    if isinstance(status, str):
        try:
            return ValueStatus(status)
        except ValueError:
            pass
    raise ValueError(
        f"unknown value status {status!r}; expected one of " + ", ".join(s.value for s in ValueStatus)
    )


def _coerce_precision(precision: Any) -> Optional[Precision]:
    if precision is None:
        return None
    if isinstance(precision, Precision):
        return precision
    if isinstance(precision, str):
        try:
            return Precision(precision)
        except ValueError:
            pass
    raise ValueError(
        f"unknown precision {precision!r}; expected one of " + ", ".join(p.value for p in Precision)
    )


def validate_metric(value: Any, status: Any, precision: Any) -> tuple[Optional[int], ValueStatus, Optional[Precision]]:
    """Normalize a raw metric triple into the stored ``(value, status, precision)``.

    Canonical rule (§2): unknown never becomes zero. Valueless states (unknown /
    not_tracked / not_applicable, and disputed-without-value) store NULL with no
    precision; numeric states accept integers only — booleans, floats, and
    negatives are rejected, and a bare 0 is the ``zero`` state rather than an
    observed value. A missing precision on a present value normalizes to
    ``exact`` (D-05). Calculated values may be 0 when all inputs were zero (U-25).
    """
    status = _coerce_status(status)
    precision = _coerce_precision(precision)

    if status in _VALUELESS_STATES:
        if value is not None:
            raise ValueError(f"status {status.value!r} stores NULL; got value {value!r}")
        if precision is not None:
            raise ValueError(f"status {status.value!r} carries no precision")
        return (None, status, None)

    if status is ValueStatus.DISPUTED and value is None:
        if precision is not None:
            raise ValueError("a disputed metric without a value carries no precision")
        return (None, status, None)

    if isinstance(value, bool):
        raise ValueError(f"metric values must be integers; got boolean {value!r}")
    if value is None or not isinstance(value, int):
        raise ValueError(f"status {status.value!r} requires an integer value; got {value!r}")

    if status is ValueStatus.ZERO:
        if value != 0:
            raise ValueError("status 'zero' stores exactly the integer 0")
        if precision in (Precision.AT_LEAST, Precision.PARTIAL):
            raise ValueError("status 'zero' requires precision exact or absent")
        return (0, status, precision if precision is not None else Precision.EXACT)

    if status is ValueStatus.OBSERVED:
        if value <= 0:
            raise ValueError("observed values must be positive; a bare zero uses status 'zero'")
    elif status in (ValueStatus.CALCULATED, ValueStatus.DISPUTED):
        if value < 0:
            raise ValueError(f"{status.value!r} values must be non-negative when present")

    return (value, status, precision if precision is not None else Precision.EXACT)


# ---------------------------------------------------------------------------
# Metric model (frozen; D-03 value+status pair with D-05 precision qualifier)
# ---------------------------------------------------------------------------


class Metric(BaseModel):
    """A stored metric triple: value + one of the seven states + optional precision."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    # Typed Any on purpose so raw bool/float inputs reach _normalize and are
    # rejected there with a clear message instead of being silently coerced.
    value: Any = None
    status: ValueStatus
    precision: Optional[Precision] = None

    @model_validator(mode="before")
    @classmethod
    def _normalize(cls, data: Any) -> Any:
        if isinstance(data, Metric):
            data = {"value": data.value, "status": data.status, "precision": data.precision}
        if not isinstance(data, Mapping):
            raise ValueError(f"Metric input must be a mapping or a Metric instance; got {type(data).__name__}")
        unknown_keys = set(data) - {"value", "status", "precision"}
        if unknown_keys:
            raise ValueError(f"unexpected keys for Metric: {sorted(unknown_keys)}")
        value, status, precision = validate_metric(
            data.get("value"), data.get("status"), data.get("precision")
        )
        return {"value": value, "status": status, "precision": precision}


# ---------------------------------------------------------------------------
# Value / value-state pairing check (DATA_DICTIONARY §2) — Part 1B-2 helper
# ---------------------------------------------------------------------------


def validate_value_state(value: Any, status: Any) -> None:
    """Check one stored value against its declared ``ValueStatus`` (§2).

    - ``observed`` / ``calculated`` require a present, non-empty value.
    - ``zero`` stores exactly the numeric zero (booleans rejected).
    - ``unknown`` / ``not_tracked`` / ``not_applicable`` store NULL only.
    - ``disputed`` allows NULL or a present, non-empty value; an empty string is never stored.

    Raises :class:`ValueError` on violation; returns ``None`` when the pair is valid.
    """
    status = _coerce_status(status)

    if status in (ValueStatus.OBSERVED, ValueStatus.CALCULATED):
        if value is None:
            raise ValueError(f"state {status.value!r} requires a present value; got NULL")
        if isinstance(value, str) and value == "":
            raise ValueError(f"state {status.value!r} requires a non-empty value; got ''")
        return

    if status is ValueStatus.ZERO:
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value != 0:
            raise ValueError(f"state 'zero' stores exactly the numeric zero; got {value!r}")
        return

    if status in _VALUELESS_STATES:
        if value is not None:
            raise ValueError(f"state {status.value!r} stores NULL only; got {value!r}")
        return

    # ValueStatus.DISPUTED — NULL or a present non-empty value.
    if isinstance(value, str) and value == "":
        raise ValueError("state 'disputed' allows NULL or a present non-empty value; '' not allowed")
