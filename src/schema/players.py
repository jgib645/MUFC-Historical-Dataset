"""Typed model for ``mufc_players.csv`` (Part 1B-2).

Field names equal the backticked column names in ``docs/DATA_DICTIONARY.md``
Part 1b and Pass 3-3, including every ``_status`` / ``_approximate`` sibling.
Value-state pairs follow §2 via :func:`src.schema.common.validate_value_state`
under the uniform pair rule: a present value requires its status; a present
status is checked against the stored value; both may be absent (even on
"Required" columns). Cross-row rules (surviving-ID references) are out of
scope for a single-row model.
"""

from __future__ import annotations

import re
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, field_validator, model_validator

from src.schema.common import (
    ValueStatus,
    parse_partial_date,
    validate_player_id,
    validate_season_id,
    validate_value_state,
)


# ---------------------------------------------------------------------------
# Vocabularies (DATA_DICTIONARY P-1b-3 / P-1b-5)
# ---------------------------------------------------------------------------


class PositionGroup(str, Enum):
    """P-1b-5 group layer — the same four tokens are valid in every era."""

    GOALKEEPER = "goalkeeper"
    DEFENDER = "defender"
    MIDFIELDER = "midfielder"
    FORWARD = "forward"


class PrimaryPosition(str, Enum):
    """P-1b-5 specific vocabulary (exactly 16 tokens)."""

    GOALKEEPER = "goalkeeper"
    FULL_BACK = "full_back"
    WING_BACK = "wing_back"
    CENTRE_HALF = "centre_half"
    HALF_BACK = "half_back"
    WING_HALF = "wing_half"
    OUTSIDE_FORWARD = "outside_forward"
    INSIDE_FORWARD = "inside_forward"
    CENTRE_FORWARD = "centre_forward"
    CENTRE_BACK = "centre_back"
    DEFENSIVE_MIDFIELDER = "defensive_midfielder"
    ATTACKING_MIDFIELDER = "attacking_midfielder"
    CENTRE_MIDFIELDER = "centre_midfielder"
    WIDE_MIDFIELDER = "wide_midfielder"
    WINGER = "winger"
    SWEEPER = "sweeper"


class PreferredFoot(str, Enum):
    LEFT = "left"
    RIGHT = "right"


class IdentityVerificationStatus(str, Enum):
    """P-1b-3 identity evidence state."""

    UNVERIFIED = "unverified"
    PENDING_REVIEW = "pending_review"
    VERIFIED = "verified"


class PlayerScope(str, Enum):
    """Which kind of United player the record is for (added 2026-12-06).

    ``official``: the record's United career is in official competitive matches (every record before 2026-12-06).
    ``wartime_only``: the person played for United only in unofficial wartime football (1915-19, 1939-46), as a
    guest or as a registered player who never made an official appearance. These records honour those players;
    they never count toward official player totals.
    """

    OFFICIAL = "official"
    WARTIME_ONLY = "wartime_only"


class PlayerRecordStatus(str, Enum):
    """P-1b-3 record lifecycle state (default ``candidate``)."""

    CANDIDATE = "candidate"
    CONFIRMED = "confirmed"
    MERGED = "merged"
    EXCLUDED = "excluded"


# P-1b-5 mapping: specific role → group. ``centre_half`` is era-dependent
# (P-1b-7) and handled separately in :meth:`MufcPlayer.position_group_mismatch`.
_POSITION_TO_GROUP: dict[str, str] = {
    "goalkeeper": "goalkeeper",
    "full_back": "defender",
    "wing_back": "defender",
    "centre_back": "defender",
    "sweeper": "defender",
    "defensive_midfielder": "midfielder",
    "attacking_midfielder": "midfielder",
    "centre_midfielder": "midfielder",
    "wide_midfielder": "midfielder",
    "wing_half": "midfielder",
    "half_back": "midfielder",
    "outside_forward": "forward",
    "inside_forward": "forward",
    "centre_forward": "forward",
    "winger": "forward",
}

_PRIMARY_POSITION_VALUES = frozenset(_POSITION_TO_GROUP) | {"centre_half"}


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


def _split_pipe_list(raw: Any, label: str) -> Optional[list[str]]:
    """Parse a pipe-separated list (or an already-split list).

    Blank/None input yields ``None``; items are stripped and empty or
    whitespace-only items raise ValueError. Whitespace handling around the
    separator is unspecified by the dictionary — stripping is an
    implementation choice.
    """
    if raw is None:
        return None
    if isinstance(raw, (list, tuple)):
        parts = [str(item) for item in raw]
    else:
        text = str(raw).strip()
        if not text:
            return None
        parts = text.split("|")
    items: list[str] = []
    for part in parts:
        item = part.strip()
        if not item:
            raise ValueError(f"{label}: empty item in pipe-separated value {raw!r}")
        items.append(item)
    return items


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


_HEIGHT_RE = re.compile(r"-?[0-9]+")


def _coerce_height_cm(value: Any) -> Optional[int]:
    """Integer cm; booleans rejected, digit strings accepted.

    The dictionary's plausible-range check is flag-only and the range itself
    is undefined here, so any integer is stored.
    """
    if value is None:
        return None
    if isinstance(value, bool):
        raise ValueError(f"height_cm: expected an integer or digit string, got {value!r}")
    if isinstance(value, int):
        return value
    text = _blank_to_none(value)
    if text is not None and _HEIGHT_RE.fullmatch(text):
        return int(text)
    raise ValueError(f"height_cm: expected an integer or digit string, got {value!r}")


def _partial_date_leq(a_text: str, b_text: str) -> bool:
    """Lexicographic ≤ over the components both dates share (year, then month,
    then day); equal at shared precision passes."""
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


def _season_start_year(season_id: str) -> int:
    """Start year of a ``YYYY-YY`` season id."""
    return int(season_id[:4])


# The 16 value-state pairs (Part 1b + Pass 3-3), in dictionary order.
_VALUE_STATE_PAIRS = (
    ("full_name", "full_name_status"),
    ("date_of_birth", "date_of_birth_status"),
    ("place_of_birth", "place_of_birth_status"),
    ("date_of_death", "date_of_death_status"),
    ("place_of_death", "place_of_death_status"),
    ("nationality", "nationality_status"),
    ("position_group", "position_group_status"),
    ("primary_position", "primary_position_status"),
    ("preferred_foot", "preferred_foot_status"),
    ("height_cm", "height_cm_status"),
    ("mufc_debut_date", "mufc_debut_date_status"),
    ("mufc_last_appearance_date", "mufc_last_appearance_date_status"),
    ("mufc_first_season", "mufc_first_season_status"),
    ("mufc_last_season", "mufc_last_season_status"),
    ("academy_start_date", "academy_start_date_status"),
    ("academy_end_date", "academy_end_date_status"),
)

# P-1b-3 matrix: the two explicitly forbidden cells. The three dash cells are
# accepted (reported as ambiguous in the completion report).
_FORBIDDEN_COMBINATIONS = {
    (PlayerRecordStatus.CONFIRMED, IdentityVerificationStatus.PENDING_REVIEW),
    (PlayerRecordStatus.EXCLUDED, IdentityVerificationStatus.VERIFIED),
}


class MufcPlayer(BaseModel):
    """One row of ``mufc_players.csv`` (Part 1b + Pass 3-3 columns)."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    canonical_player_id: str
    merged_into_player_id: Optional[str] = None
    display_name: str

    full_name: Optional[str] = None
    full_name_status: Optional[ValueStatus] = None
    date_of_birth: Optional[str] = None
    date_of_birth_status: Optional[ValueStatus] = None
    date_of_birth_approximate: Optional[bool] = None
    place_of_birth: Optional[str] = None
    place_of_birth_status: Optional[ValueStatus] = None
    date_of_death: Optional[str] = None
    date_of_death_status: Optional[ValueStatus] = None
    date_of_death_approximate: Optional[bool] = None
    place_of_death: Optional[str] = None
    place_of_death_status: Optional[ValueStatus] = None
    nationality: Optional[list[str]] = None
    nationality_status: Optional[ValueStatus] = None

    position_group: Optional[PositionGroup] = None
    position_group_status: Optional[ValueStatus] = None
    primary_position: Optional[PrimaryPosition] = None
    primary_position_status: Optional[ValueStatus] = None
    secondary_positions: Optional[list[str]] = None

    preferred_foot: Optional[PreferredFoot] = None
    preferred_foot_status: Optional[ValueStatus] = None
    height_cm: Optional[int] = None
    height_cm_status: Optional[ValueStatus] = None

    mufc_debut_date: Optional[str] = None
    mufc_debut_date_status: Optional[ValueStatus] = None
    mufc_debut_date_approximate: Optional[bool] = None
    mufc_last_appearance_date: Optional[str] = None
    mufc_last_appearance_date_status: Optional[ValueStatus] = None
    mufc_last_appearance_date_approximate: Optional[bool] = None
    mufc_first_season: Optional[str] = None
    mufc_first_season_status: Optional[ValueStatus] = None
    mufc_last_season: Optional[str] = None
    mufc_last_season_status: Optional[ValueStatus] = None

    # Tri-state per SPEC §2.5 / dictionary line 181: key required, null allowed.
    mufc_academy_graduate: Optional[bool]
    identity_verification_status: IdentityVerificationStatus
    player_record_status: PlayerRecordStatus = PlayerRecordStatus.CANDIDATE
    aliases: Optional[list[str]] = None
    identity_notes: Optional[str] = None

    academy_start_date: Optional[str] = None
    academy_start_date_status: Optional[ValueStatus] = None
    academy_start_date_approximate: Optional[bool] = None
    academy_end_date: Optional[str] = None
    academy_end_date_status: Optional[ValueStatus] = None
    academy_end_date_approximate: Optional[bool] = None
    academy_note: Optional[str] = None
    academy_needs_review: bool

    # Added 2026-12-06: official vs wartime-only records (see PlayerScope).
    player_scope: PlayerScope = PlayerScope.OFFICIAL

    # --- field-level normalization ------------------------------------------

    @field_validator("canonical_player_id")
    @classmethod
    def _check_canonical_player_id(cls, value):
        return validate_player_id(value)

    @field_validator("merged_into_player_id")
    @classmethod
    def _check_merged_into_player_id(cls, value):
        text = _blank_to_none(value)
        if text is None:
            return None
        return validate_player_id(text)

    @field_validator("display_name")
    @classmethod
    def _check_display_name(cls, value):
        return _nonempty_str(value, "display_name")

    @field_validator("full_name", "place_of_birth", "place_of_death", "identity_notes", "academy_note")
    @classmethod
    def _blank_text_to_none(cls, value):
        return _blank_to_none(value)

    @field_validator(
        "date_of_birth",
        "date_of_death",
        "mufc_debut_date",
        "mufc_last_appearance_date",
        "academy_start_date",
        "academy_end_date",
    )
    @classmethod
    def _normalize_dates(cls, value, info):
        return _normalize_partial_date(value, info.field_name)

    @field_validator("mufc_first_season", "mufc_last_season")
    @classmethod
    def _normalize_seasons(cls, value, info):
        return _normalize_season_id(value, info.field_name)

    @field_validator("nationality", "aliases", mode="before")
    @classmethod
    def _split_text_lists(cls, value, info):
        return _split_pipe_list(value, info.field_name)

    @field_validator("secondary_positions", mode="before")
    @classmethod
    def _check_secondary_positions(cls, value):
        items = _split_pipe_list(value, "secondary_positions")
        if items is not None:
            for item in items:
                if item not in _PRIMARY_POSITION_VALUES:
                    raise ValueError(
                        f"secondary_positions: {item!r} is not a P-1b-5 specific position"
                    )
        return items

    @field_validator("height_cm", mode="before")
    @classmethod
    def _check_height_cm(cls, value):
        return _coerce_height_cm(value)

    @field_validator(
        "date_of_birth_approximate",
        "date_of_death_approximate",
        "mufc_debut_date_approximate",
        "mufc_last_appearance_date_approximate",
        "academy_start_date_approximate",
        "academy_end_date_approximate",
        "academy_needs_review",
        "mufc_academy_graduate",
        mode="before",
    )
    @classmethod
    def _strict_booleans(cls, value, info):
        return _strict_bool(value, info.field_name)

    # --- row-level rules -----------------------------------------------------

    @model_validator(mode="after")
    def _check_row_rules(self) -> "MufcPlayer":
        # 1. Value-state pairs (§2 uniform pair rule + validate_value_state).
        errors: list[str] = []
        for value_field, status_field in _VALUE_STATE_PAIRS:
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
        # 1b. Required columns (dictionary): position_group and primary_position
        # are Required, so their status siblings must be present on every row —
        # even when the value is absent (e.g. value None with status 'unknown').
        for status_field in ("position_group_status", "primary_position_status"):
            if getattr(self, status_field) is None:
                errors.append(f"{status_field} is required on every row")
        if errors:
            raise ValueError("; ".join(errors))

        # 2. P-1b-4: debut / last-appearance dates are OBSERVED only for now.
        for value_field, status_field in (
            ("mufc_debut_date", "mufc_debut_date_status"),
            ("mufc_last_appearance_date", "mufc_last_appearance_date_status"),
        ):
            if getattr(self, status_field) is ValueStatus.CALCULATED:
                raise ValueError(
                    f"{status_field}: 'calculated' is not allowed yet — {value_field} "
                    "is OBSERVED only for now (P-1b-4)"
                )

        # 3. merged_into_player_id rules (row 166). The surviving-ID reference
        # check is cross-row and therefore out of scope here.
        if self.player_record_status is PlayerRecordStatus.MERGED:
            if self.merged_into_player_id is None:
                raise ValueError(
                    "merged_into_player_id is required when player_record_status is 'merged'"
                )
            if self.merged_into_player_id == self.canonical_player_id:
                raise ValueError("merged_into_player_id must not be self-referential")
        elif self.merged_into_player_id is not None:
            raise ValueError("merged_into_player_id must be blank on every non-'merged' row")

        # 4. identity_notes requiredness (row 185).
        notes_required = (
            self.player_record_status in (PlayerRecordStatus.MERGED, PlayerRecordStatus.EXCLUDED)
            or self.identity_verification_status is IdentityVerificationStatus.PENDING_REVIEW
        )
        if notes_required and not self.identity_notes:
            raise ValueError(
                "identity_notes is required when player_record_status is merged/excluded "
                "or identity_verification_status is pending_review"
            )

        # 5. Ordering rules (rows 177–180, 687). Comparison of mixed-precision
        # dates over shared components is an implementation choice.
        if self.date_of_birth is not None and self.date_of_death is not None:
            if not _partial_date_leq(self.date_of_birth, self.date_of_death):
                raise ValueError("date_of_birth must be ≤ date_of_death when both are present")
        if self.mufc_debut_date is not None and self.mufc_last_appearance_date is not None:
            if not _partial_date_leq(self.mufc_debut_date, self.mufc_last_appearance_date):
                raise ValueError(
                    "mufc_debut_date must be ≤ mufc_last_appearance_date when both are present"
                )
        if self.academy_start_date is not None and self.academy_end_date is not None:
            if not _partial_date_leq(self.academy_start_date, self.academy_end_date):
                raise ValueError(
                    "academy_start_date must be ≤ academy_end_date when both are present"
                )
        if self.mufc_first_season is not None and self.mufc_last_season is not None:
            if _season_start_year(self.mufc_first_season) > _season_start_year(self.mufc_last_season):
                raise ValueError(
                    "mufc_first_season must be ≤ mufc_last_season when both are present"
                )

        # 6. P-1b-3 allowed-combination matrix (rows 193–200).
        if (self.player_record_status, self.identity_verification_status) in _FORBIDDEN_COMBINATIONS:
            raise ValueError(
                f"forbidden combination player_record_status={self.player_record_status.value!r} "
                f"× identity_verification_status={self.identity_verification_status.value!r} "
                "(P-1b-3 matrix)"
            )

        return self

    def position_group_mismatch(self) -> bool:
        """P-1b-5/P-1b-7 review flag — never an error, never auto-corrected.

        True only when both ``primary_position`` and ``position_group`` are
        present and the group contradicts the mapping table; era-dependent
        ``centre_half`` uses ``mufc_first_season`` (midfielder through 1924-25,
        defender from 1925-26). Returns False when either side is absent or
        the era cannot be determined.
        """
        if self.primary_position is None or self.position_group is None:
            return False
        position = self.primary_position.value
        if position == "centre_half":
            if self.mufc_first_season is None:
                return False
            expected = (
                "defender" if _season_start_year(self.mufc_first_season) >= 1925 else "midfielder"
            )
        else:
            expected = _POSITION_TO_GROUP[position]
        return self.position_group.value != expected
