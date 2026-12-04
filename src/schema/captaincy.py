"""Typed row model for the club season-level captaincy dataset (DATA_DICTIONARY Part 4, SPEC §2.7).

``SeasonalCaptaincy`` — dataset 6, ``mufc_seasonal_captaincy.csv`` (Part 4-1): one row per player × one Manchester United season for which captaincy information is relevant or available; key ``(canonical_player_id, season_id)`` with at most one row per key. A row does not require a ``mufc_seasonal_stats.csv`` row, and a missing row is not evidence that a player was not captain (P-4-1). The three seasonal roles are independent of each other and of match-level acting captaincy; wearing the armband in one match establishes none of them (§4-1 intro; §4-2 rules 2 and 6).

Field names and declaration order follow the dictionary table exactly. The three role fields use :class:`SeasonalRole` — capitalized ``Yes``/``No``/``Unknown`` tokens, a classification vocabulary deliberately distinct from the lowercase seven-state metric vocabulary of Part 1 §2 (P-4-2); no status column accompanies them. The ``matches_as_acting_captain`` triple is normalized via :func:`src.schema.common.validate_metric` (§2, D-05): unknown never becomes zero, ``0`` only with status ``zero``, and a missing precision on a present value normalizes to ``exact``; the count's ``disputed`` state may hold the documented consensus number or null (Part 4 table). Dates are reduced-precision ISO 8601 with no status columns (P-4-4; U-38 deferred to the pilot).

Only ``src.schema.common`` provides shared vocabulary — this module must not import ``src.schema.models``. The two review conditions of Part 4 rule 3 surface as :meth:`consistency_flags` results (flags only, never auto-corrected). Cross-dataset rules — the count ceilings of rule 5 (U-36), source traceability of rule 8, conflicts of rule 9, FK checks and key uniqueness — are out of scope for a single-row model.
"""

from __future__ import annotations

from collections.abc import Mapping
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, field_validator, model_validator

from src.schema.common import (
    Precision,
    ValueStatus,
    parse_partial_date,
    partial_date_leq,
    validate_metric,
    validate_player_id,
    validate_season_id,
)


# ---------------------------------------------------------------------------
# Field-level normalization helpers (the titles.py pattern; implementation
# choices where the dictionary is silent are noted in the test suite and the
# completion report)
# ---------------------------------------------------------------------------

def _blank_to_none(value: Any) -> Optional[str]:
    """Normalize ``None`` or blank/whitespace-only text to ``None``."""
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _normalize_partial_date(value: Any, label: str) -> Optional[str]:
    """Blank → ``None``; otherwise parse and store the normalized text (P-1b-1)."""
    text = _blank_to_none(value)
    if text is None:
        return None
    return str(parse_partial_date(text))


class SeasonalRole(str, Enum):
    """The three independent seasonal captaincy roles (Part 4; P-4-2).

    ``Unknown`` is the insufficient-evidence state. The capitalized tokens are a
    classification vocabulary deliberately distinct from the lowercase metric
    ``ValueStatus`` tokens of Part 1 §2; these fields carry no status column.
    """

    YES = "Yes"
    NO = "No"
    UNKNOWN = "Unknown"


class SeasonalCaptaincy(BaseModel):
    """One row of ``mufc_seasonal_captaincy.csv`` (dataset 6; Part 4-1).

    Key ``(canonical_player_id, season_id)``. Required on every row: both key
    components, the three role classifications, and
    ``matches_as_acting_captain_status`` — even when the count is absent (e.g. None with
    'unknown'). Dates are optional reduced-precision ISO; a non-null date requires at
    least one role to be ``Yes``, and both dates present require the start on or before
    the end (reduced-precision ≤). The acting-captain count uses the Part 1 §2 status +
    precision vocabulary (P-4-3): unknown never becomes zero, ``0`` only with status
    ``zero``/precision ``exact``, missing precision on a present value normalizes to
    ``exact`` (D-05), and it is blank when the count is null. A present count at
    precision ``exact`` or ``partial`` requires the verified scope in
    ``captaincy_notes`` (§4-2 rules 4, 7 and 10).

    Cross-dataset rules (FK checks, key uniqueness, rule 5 count ceilings / U-36,
    rule 8 source traceability, rule 9 conflicts) are out of scope for this single-row
    model.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    canonical_player_id: str
    season_id: str

    # --- the three independent seasonal roles (P-4-2) --------------------------

    seasonal_captain: SeasonalRole
    seasonal_co_captain: SeasonalRole
    seasonal_vice_captain: SeasonalRole

    # --- appointment dates, any of the three roles (P-4-4; U-38 deferred) -------

    captaincy_start_date: Optional[str] = None
    captaincy_end_date: Optional[str] = None

    # --- acting-captain count triple (Part 1 §2 vocabulary; P-4-3) --------------
    # Typed Any on purpose so raw bool/float inputs reach the normalizer and are
    # rejected there with a clear message instead of being silently coerced.
    matches_as_acting_captain: Any = None
    matches_as_acting_captain_status: Optional[ValueStatus] = None
    matches_as_acting_captain_precision: Optional[Precision] = None

    captaincy_notes: Optional[str] = None

    # --- field-level normalization -------------------------------------------

    @field_validator("canonical_player_id")
    @classmethod
    def _check_canonical_player_id(cls, value):
        return validate_player_id(value)

    @field_validator("season_id")
    @classmethod
    def _check_season_id(cls, value):
        return validate_season_id(value)

    @field_validator("captaincy_start_date", "captaincy_end_date", mode="before")
    @classmethod
    def _normalize_dates(cls, value, info):
        return _normalize_partial_date(value, info.field_name)

    @field_validator("captaincy_notes", mode="before")
    @classmethod
    def _blank_captaincy_notes(cls, value):
        return _blank_to_none(value)

    # --- row-level rules ---------------------------------------------------------

    @model_validator(mode="before")
    @classmethod
    def _normalize_metrics(cls, data: Any) -> Any:
        if not isinstance(data, Mapping):
            return data
        result = dict(data)
        name = "matches_as_acting_captain"
        status_key = f"{name}_status"
        # A missing status is left untouched; the row rules report it as required.
        if result.get(status_key) is None:
            return result
        value, status, precision = validate_metric(
            result.get(name), result[status_key], result.get(f"{name}_precision")
        )
        result[name] = value
        result[status_key] = status
        result[f"{name}_precision"] = precision
        return result

    @model_validator(mode="after")
    def _check_row_rules(self) -> "SeasonalCaptaincy":
        errors: list[str] = []
        # 1. Required status sibling on every row (Part 4 table), even when the
        #    count is None (e.g. None with 'unknown').
        if self.matches_as_acting_captain_status is None:
            errors.append("matches_as_acting_captain_status is required on every row")

        any_role_yes = (
            self.seasonal_captain is SeasonalRole.YES
            or self.seasonal_co_captain is SeasonalRole.YES
            or self.seasonal_vice_captain is SeasonalRole.YES
        )

        # 2. A non-null start or end date requires at least one role to be Yes (Part 4 table).
        if (self.captaincy_start_date is not None or self.captaincy_end_date is not None) and not any_role_yes:
            errors.append(
                "a non-null captaincy_start_date or captaincy_end_date requires at least one of "
                "seasonal_captain, seasonal_co_captain or seasonal_vice_captain to be 'Yes'"
            )

        # 3. Both dates present: the start is on or before the end (reduced-precision ≤).
        if self.captaincy_start_date is not None and self.captaincy_end_date is not None:
            try:
                in_order = partial_date_leq(self.captaincy_start_date, self.captaincy_end_date)
            except ValueError:  # unreachable after field normalization; guard anyway
                in_order = False
            if not in_order:
                errors.append(
                    f"captaincy_start_date must be on or before captaincy_end_date "
                    f"({self.captaincy_start_date} is after {self.captaincy_end_date})"
                )

        # 4. A present count at precision exact/partial requires the verified scope in
        #    captaincy_notes (§4-2 rules 4, 7 and 10; status 'zero' normalizes to exact).
        if (
            self.matches_as_acting_captain is not None
            and self.matches_as_acting_captain_precision in (Precision.EXACT, Precision.PARTIAL)
            and self.captaincy_notes is None
        ):
            errors.append(
                "a present matches_as_acting_captain with precision 'exact' or 'partial' requires captaincy_notes stating the verified scope"
            )

        if errors:
            raise ValueError("; ".join(errors))
        return self

    def consistency_flags(self) -> list[str]:
        """The two review conditions of Part 4 rule 3 — flags only, never auto-corrected.

        (a) ``seasonal_captain`` and ``seasonal_co_captain`` both ``Yes`` needs an explanation in
        ``captaincy_notes``; (b) ``seasonal_vice_captain = Yes`` with the other two roles
        ``Unknown`` is flagged to confirm that the appointment is documented in its own right.
        """
        flags: list[str] = []
        if (
            self.seasonal_captain is SeasonalRole.YES
            and self.seasonal_co_captain is SeasonalRole.YES
            and self.captaincy_notes is None
        ):
            flags.append(
                "seasonal_captain and seasonal_co_captain are both 'Yes' but captaincy_notes carries no explanation"
            )
        if (
            self.seasonal_vice_captain is SeasonalRole.YES
            and self.seasonal_captain is SeasonalRole.UNKNOWN
            and self.seasonal_co_captain is SeasonalRole.UNKNOWN
        ):
            flags.append(
                "seasonal_vice_captain is 'Yes' while seasonal_captain and seasonal_co_captain are both 'Unknown'; confirm the appointment is documented in its own right"
            )
        return flags
