"""Typed row model for ``mufc_historical_notes.csv`` (dataset 9; DATA_DICTIONARY
Part 3 §3-4, SPEC §2.6).

One row = one documented note or event about a player's Manchester United career
(Part 1 §4 row 9); a player may have several notes or none (§2.6 requirements 6
and 8). Field names and declaration order follow the dictionary table exactly
(lines 705–715; decisions P-3-13 to P-3-16, OWNER-APPROVED 2026-11-13).

The ``note_category`` vocabulary is exactly the ten provisional tokens of
P-3-14 (U-35: refined only once Stage 2+ shows which kinds of notes the sources
support — no token is invented or dropped here).

Value-state pairs for ``event_date`` / ``event_season`` follow §2 via
:func:`src.schema.common.validate_value_state` under the uniform pair rule: a
present value requires its status; a present status is checked against the
stored value. Both columns are Optional in the table, so — unlike "Required"
columns whose status siblings must be present on every row (cf.
``HonorsRecord``, ``MufcPlayer``) — both sides of each pair may be absent.

Provenance (``source``, ``source_url``, ``verification_status``,
``confidence``, ``conflict_status``) is not stored on the note: per P-3-16 it
lives in ``sources.csv``, linked by ``target_dataset = mufc_historical_notes``
and ``target_row_key = note_id``.

Out of scope for a single-row model (cross-dataset / data-level rules):
- FK to dataset 1 via ``canonical_player_id``;
- uniqueness and never-reuse/never-reassignment of ``note_id``;
- §2.6 requirement 3: at least one of ``event_date`` / ``event_season`` is
  present whenever either can be established (depends on the evidence, not on
  the row);
- P-3-14 content rule: a ``note_category = other`` note must give its reason
  in the note text.

The ``linked_final_match_marker`` token set follows Part 2c-2 line 598
(``single_match``, ``first_leg``, ``second_leg``, ordinal ``replay_N``); the
exact ``replay_N`` shape (positive N, no leading zeros) mirrors the existing
validator in :mod:`src.schema.titles`.
"""

from __future__ import annotations

import re
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, field_validator, model_validator

from src.schema.common import (
    ValueStatus,
    parse_partial_date,
    validate_competition_code,
    validate_note_id,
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


def _nonempty_str(value: Any, label: str) -> str:
    """Required non-empty free text (surrounding whitespace stripped)."""
    text = _blank_to_none(value)
    if text is None:
        raise ValueError(f"{label}: required and must be non-empty")
    return text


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


def _normalize_season_id(value: Any, label: str) -> Optional[str]:
    """Blank → ``None``; otherwise validate and store the season id."""
    text = _blank_to_none(value)
    if text is None:
        return None
    return validate_season_id(text)


# linked_final_match_marker (Part 2c-2 line 598): fixed single-match / leg
# markers plus ordinal replays. ``replay_N`` requires a positive N with no
# leading zeros; the exact token shape mirrors src.schema.titles and is an
# implementation choice recorded in the test suite.
_LEG_MARKERS = frozenset({"single_match", "first_leg", "second_leg"})
_REPLAY_MARKER_RE = re.compile(r"^replay_[1-9][0-9]*$")


def _validate_final_match_marker(value: Any) -> str:
    """``linked_final_match_marker`` token set (Part 2c-2): ``single_match``,
    ``first_leg``, ``second_leg`` or ordinal ``replay_N``."""
    if not isinstance(value, str):
        raise ValueError(
            f"linked_final_match_marker must be a string; got {type(value).__name__}"
        )
    if value in _LEG_MARKERS:
        return value
    if _REPLAY_MARKER_RE.fullmatch(value):
        return value
    raise ValueError(
        "invalid linked_final_match_marker "
        f"{value!r}; expected single_match, first_leg, second_leg or replay_N (e.g. replay_1)"
    )


# ---------------------------------------------------------------------------
# Vocabularies (DATA_DICTIONARY P-3-14)
# ---------------------------------------------------------------------------


class NoteCategory(str, Enum):
    """P-3-14 provisional note-category set — exactly the ten tokens below (U-35)."""

    CLUB_HISTORY_EVENT = "club_history_event"
    SQUAD_GROUP = "squad_group"
    DECISIVE_CONTRIBUTION = "decisive_contribution"
    CAPTAINCY = "captaincy"
    DEBUT_OR_FAREWELL = "debut_or_farewell"
    INJURY_RETURN = "injury_return"
    CLUB_RECORD = "club_record"
    FIRST_OR_LAST = "first_or_last"
    LANDMARK_MATCH_CONTRIBUTION = "landmark_match_contribution"
    OTHER = "other"


class HistoricalNote(BaseModel):
    """One row of ``mufc_historical_notes.csv`` (dataset 9; Part 3 §3-4).

    Surrogate key ``note_id`` per P-3-13. Cross-dataset rules (FK to dataset 1,
    note_id uniqueness/never-reuse) and the data-level completeness/content
    rules (§2.6 requirement 3; P-3-14 'other' reason in the note text) are out
    of scope for this single-row model. Provenance lives in ``sources.csv`` per
    P-3-16, not on the row (extra columns such as ``source`` are rejected).
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    note_id: str
    canonical_player_id: str

    event_date: Optional[str] = None
    event_date_status: Optional[ValueStatus] = None
    event_date_approximate: Optional[bool] = None
    event_season: Optional[str] = None
    event_season_status: Optional[ValueStatus] = None

    note_category: NoteCategory
    note_text: str
    historical_significance: str

    linked_competition_code: Optional[str] = None
    linked_season_id: Optional[str] = None
    linked_final_match_marker: Optional[str] = None

    # --- field-level normalization ------------------------------------------

    @field_validator("note_id")
    @classmethod
    def _check_note_id(cls, value):
        return validate_note_id(value)

    @field_validator("canonical_player_id")
    @classmethod
    def _check_canonical_player_id(cls, value):
        return validate_player_id(value)

    @field_validator("note_text", "historical_significance")
    @classmethod
    def _required_free_text(cls, value, info):
        return _nonempty_str(value, info.field_name)

    @field_validator("event_date", mode="before")
    @classmethod
    def _normalize_event_date(cls, value):
        return _normalize_partial_date(value, "event_date")

    @field_validator("event_season", mode="before")
    @classmethod
    def _normalize_event_season(cls, value):
        return _normalize_season_id(value, "event_season")

    @field_validator("linked_competition_code", mode="before")
    @classmethod
    def _normalize_linked_competition_code(cls, value):
        text = _blank_to_none(value)
        if text is None:
            return None
        return validate_competition_code(text)

    @field_validator("linked_season_id", mode="before")
    @classmethod
    def _normalize_linked_season_id(cls, value):
        return _normalize_season_id(value, "linked_season_id")

    @field_validator("linked_final_match_marker", mode="before")
    @classmethod
    def _normalize_linked_final_match_marker(cls, value):
        text = _blank_to_none(value)
        if text is None:
            return None
        return _validate_final_match_marker(text)

    @field_validator("event_date_approximate", mode="before")
    @classmethod
    def _strict_bools(cls, value, info):
        return _strict_bool(value, info.field_name)

    # --- row-level rules -----------------------------------------------------

    @model_validator(mode="after")
    def _check_row_rules(self) -> "HistoricalNote":
        errors: list[str] = []
        # Uniform pair rule (§2 + validate_value_state). Both columns are
        # Optional, so both sides of each pair may be absent.
        for value_field, status_field in (
            ("event_date", "event_date_status"),
            ("event_season", "event_season_status"),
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
        if errors:
            raise ValueError("; ".join(errors))
        return self
