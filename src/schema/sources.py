"""Typed model for ``sources.csv`` — provenance observations (Part 1B-2).

Field names equal the backticked column names in ``docs/DATA_DICTIONARY.md`` §3
(provenance fields) and dataset 10, in that order. Timestamps must be UTC-aware
ISO 8601 with zero offset; the original validated text is stored verbatim.
Conditional requiredness of ``derivation_rule`` follows row 101: required when
``data_origin`` is ``derived``, blank otherwise (the "status is calculated"
branch has no column at observation grain and is not modeled here). The
conditional requiredness of ``confidence`` and the unnamed conflict-record
pointer are not modeled (reported as AMBIGUOUS). ``target_dataset`` /
``target_row_key`` requiredness is unspecified — modeled optional.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, field_validator, model_validator

from src.schema.common import (
    ConflictStatus,
    Confidence,
    DataOrigin,
    VerificationStatus,
    validate_observation_id,
    validate_player_id,
)


_ZERO_OFFSET = timedelta(0)


def _blank_to_none(value: Any) -> Optional[str]:
    """Normalize ``None`` or blank/whitespace-only text to ``None``."""
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _nonempty_str(value: Any, label: str) -> str:
    """Required non-empty free text (surrounding whitespace stripped)."""
    text = _blank_to_none(value)
    if text is None:
        raise ValueError(f"{label}: required and must be non-empty")
    return text


def _parse_utc_timestamp(value: Any, label: str, required: bool):
    """Parse a UTC-aware ISO 8601 timestamp; store the original validated text.

    Naive timestamps and nonzero offsets are rejected (``Z`` or ``+00:00``).
    """
    text = _blank_to_none(value)
    if text is None:
        if required:
            raise ValueError(f"{label}: expected a UTC-aware ISO 8601 timestamp")
        return None
    try:
        parsed = datetime.fromisoformat(text)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{label}: not a valid ISO 8601 timestamp {text!r}") from exc
    if parsed.utcoffset() is None or parsed.utcoffset() != _ZERO_OFFSET:
        raise ValueError(f"{label}: must be UTC (offset +00:00 / Z), got {text!r}")
    return text


class SourceObservation(BaseModel):
    """One row of ``sources.csv`` (§3 provenance fields, dataset 10)."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    observation_id: str
    canonical_player_id: Optional[str] = None
    target_dataset: Optional[str] = None
    target_row_key: Optional[str] = None
    source: str
    source_url: str
    source_player_id: Optional[str] = None
    source_record_id: Optional[str] = None
    retrieved_at: str
    source_last_checked: Optional[str] = None
    data_origin: DataOrigin
    verification_status: VerificationStatus = VerificationStatus.SINGLE_SOURCE
    confidence: Optional[Confidence] = None
    derivation_rule: Optional[str] = None
    conflict_status: ConflictStatus = ConflictStatus.NONE

    # --- field-level validation ---------------------------------------------

    @field_validator("observation_id")
    @classmethod
    def _check_observation_id(cls, value):
        return validate_observation_id(value)

    @field_validator("canonical_player_id", mode="before")
    @classmethod
    def _blank_canonical_to_none(cls, value):
        text = _blank_to_none(value)
        if text is None:
            return None
        return validate_player_id(text)

    @field_validator("target_dataset", "target_row_key", mode="before")
    @classmethod
    def _blank_keys_to_none(cls, value):
        # Free-text keys; requiredness unspecified — blanks normalize to NULL.
        return _blank_to_none(value)

    @field_validator("source")
    @classmethod
    def _check_source(cls, value):
        return _nonempty_str(value, "source")

    @field_validator("source_url", mode="before")
    @classmethod
    def _check_source_url(cls, value):
        # Free text: a URI or `path + sheet` for project files (row 93).
        # No URL/path format is invented.
        return _nonempty_str(value, "source_url")

    @field_validator("source_player_id", "source_record_id", mode="before")
    @classmethod
    def _blank_source_ids_to_none(cls, value):
        return _blank_to_none(value)

    @field_validator("retrieved_at", mode="before")
    @classmethod
    def _check_retrieved_at(cls, value):
        return _parse_utc_timestamp(value, "retrieved_at", required=True)

    @field_validator("source_last_checked", mode="before")
    @classmethod
    def _check_source_last_checked(cls, value):
        return _parse_utc_timestamp(value, "source_last_checked", required=False)

    @field_validator("derivation_rule", mode="before")
    @classmethod
    def _blank_derivation_to_none(cls, value):
        return _blank_to_none(value)

    # --- row-level rules -----------------------------------------------------

    @model_validator(mode="after")
    def _check_row_rules(self) -> "SourceObservation":
        # source_last_checked >= retrieved_at when both are present (equal passes).
        if self.source_last_checked is not None:
            earlier = datetime.fromisoformat(self.retrieved_at)
            later = datetime.fromisoformat(self.source_last_checked)
            if later < earlier:
                raise ValueError(
                    "source_last_checked must be >= retrieved_at when both are present"
                )

        # derivation_rule: required iff data_origin is derived; blank otherwise (row 101).
        if self.data_origin is DataOrigin.DERIVED and self.derivation_rule is None:
            raise ValueError("derivation_rule is required when data_origin is 'derived'")
        if self.data_origin is not DataOrigin.DERIVED and self.derivation_rule is not None:
            raise ValueError(
                f"derivation_rule must be blank unless data_origin is 'derived'"
                f" (got origin {self.data_origin.value!r})"
            )

        return self
