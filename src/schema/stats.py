"""Typed row models for the statistics datasets (DATA_DICTIONARY Part 2a/2b).

- ``CompetitionStats``  — dataset 3, ``mufc_competition_stats.csv`` (Part 2a): grain player × season × normalized competition.
- ``SeasonalStats``     — dataset 2, ``mufc_seasonal_stats.csv`` (Part 2b-1/2b-2): one row per player-season, all competitions combined (owner ruling 2026-10-28 includes ``preseason_trophy`` rows); derived from dataset 3, never hand-edited.
- ``SeasonalBreakdown`` — ``mufc_seasonal_breakdown.csv`` (Part 2b-3): player × season × competition_scope × competition_category; six core metrics only (P-2b-7).

Field names and declaration order follow the dictionary tables exactly; metric column order comes from :mod:`src.schema.metrics` (the Part 2a family sub-pass order). Only ``src.schema.common`` provides shared vocabulary — this module must not import ``src.schema.models``. Cross-metric relations are never auto-corrected: they surface as :meth:`consistency_flags` results. The P-2a-27 ``total_red_cards`` rule is enforced as a hard error on dataset-3 rows; on seasonal rows the same sum stays a consistency flag (P-2b-5).
"""

from __future__ import annotations

from collections.abc import Mapping
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, field_validator, model_validator

from src.schema.competitions import CompetitionCategory, CompetitionScope
from src.schema.common import (
    Precision,
    ValueStatus,
    validate_competition_code,
    validate_metric,
    validate_player_id,
    validate_season_id,
)
from src.schema.metrics import METRIC_NAMES


# Countable states of P-2b-3 rule 3: the only states that carry a value usable
# in cross-metric arithmetic (dictionary line 512 / P-2a-27). Disputed inputs
# are excluded — a disputed input makes any derived figure non-authoritative.
_COUNTABLE = frozenset(
    {ValueStatus.OBSERVED, ValueStatus.ZERO, ValueStatus.CALCULATED}
)

# Six core metrics carried by the breakdown rows (P-2b-7; dictionary line 531).
_BREAKDOWN_CORE_METRICS: tuple[str, ...] = (
    "appearances",
    "starts",
    "substitute_appearances",
    "minutes",
    "goals",
    "assists",
)


class CompetitionScope(str, Enum):
    """``competition_scope`` enum for the breakdown key (Part 2b-3)."""

    DOMESTIC = "domestic"
    EUROPEAN = "european"
    INTERNATIONAL = "international"


class CompetitionCategory(str, Enum):
    """``competition_category`` enum for the breakdown key (Part 2b-3)."""

    LEAGUE = "league"
    CUP = "cup"
    PRESEASON_TROPHY = "preseason_trophy"
    OTHER = "other"


def _normalize_metric_fields(data: Mapping[str, Any], metric_names: tuple[str, ...]) -> dict[str, Any]:
    """Normalize every present ``<metric>`` triple (the common.Metric pattern).

    Triples whose ``_status`` is missing are left untouched; the row rules
    report them as required. §2 value-state rules apply, and a missing
    precision on a present value normalizes to ``exact`` (D-05). Nothing is
    invented: unknown never becomes zero.
    """
    result = dict(data)
    for name in metric_names:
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


class _StatsRow(BaseModel):
    """Shared machinery for the statistics row models (frozen, no extras)."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    # --- shared helpers ------------------------------------------------------

    def _triple(self, name: str) -> tuple[Optional[int], Optional[ValueStatus], Optional[Precision]]:
        return (
            getattr(self, name),
            getattr(self, f"{name}_status"),
            getattr(self, f"{name}_precision"),
        )

    def _all_countable_exact(self, *names: str) -> bool:
        """True when every named metric is countable (observed/zero/calculated) and exact."""
        for name in names:
            value, status, precision = self._triple(name)
            if value is None or status not in _COUNTABLE or precision is not Precision.EXACT:
                return False
        return True

    def _sum_equals_flag(self, lhs_a: str, lhs_b: str, rhs: str) -> Optional[str]:
        if self._all_countable_exact(lhs_a, lhs_b, rhs):
            a = getattr(self, lhs_a)
            b = getattr(self, lhs_b)
            c = getattr(self, rhs)
            if a + b != c:
                return f"{lhs_a} + {lhs_b} = {rhs}: {a} + {b} != {c}"
        return None

    def _sum_lte_flag(self, lhs_a: str, lhs_b: str, rhs: str) -> Optional[str]:
        if self._all_countable_exact(lhs_a, lhs_b, rhs):
            a = getattr(self, lhs_a)
            b = getattr(self, lhs_b)
            c = getattr(self, rhs)
            if a + b > c:
                return f"{lhs_a} + {lhs_b} <= {rhs}: {a} + {b} > {c}"
        return None

    def _lte_flag(self, lhs: str, rhs: str) -> Optional[str]:
        if self._all_countable_exact(lhs, rhs):
            a = getattr(self, lhs)
            b = getattr(self, rhs)
            if a > b:
                return f"{lhs} <= {rhs}: {a} > {b}"
        return None

    def _gte_flag(self, lhs: str, rhs: str) -> Optional[str]:
        if self._all_countable_exact(lhs, rhs):
            a = getattr(self, lhs)
            b = getattr(self, rhs)
            if a < b:
                return f"{lhs} >= {rhs}: {a} < {b}"
        return None

    def _flag_appearances(self) -> Optional[str]:
        return self._sum_equals_flag("starts", "substitute_appearances", "appearances")


class CompetitionStats(_StatsRow):
    """One row of ``mufc_competition_stats.csv`` (dataset 3; Part 2a).

    Key ``(canonical_player_id, season_id, competition_code)``, then the 81
    metric columns in family sub-pass order. Every ``<metric>_status`` is
    required on every row; ``_precision`` is optional and defaults to exact
    when a value is present (D-05). The P-2a-27 total_red_cards rule is a hard
    error here; all five cross-metric relations additionally surface via
    :meth:`consistency_flags` (flags only, never auto-corrected).
    """

    canonical_player_id: str
    season_id: str
    competition_code: str

    # --- metric triples in dictionary order ----------------------------------

    # playing_time
    appearances: Any = None
    appearances_status: Optional[ValueStatus] = None
    appearances_precision: Optional[Precision] = None

    starts: Any = None
    starts_status: Optional[ValueStatus] = None
    starts_precision: Optional[Precision] = None

    substitute_appearances: Any = None
    substitute_appearances_status: Optional[ValueStatus] = None
    substitute_appearances_precision: Optional[Precision] = None

    minutes: Any = None
    minutes_status: Optional[ValueStatus] = None
    minutes_precision: Optional[Precision] = None

    # attacking_core
    goals: Any = None
    goals_status: Optional[ValueStatus] = None
    goals_precision: Optional[Precision] = None

    assists: Any = None
    assists_status: Optional[ValueStatus] = None
    assists_precision: Optional[Precision] = None

    winning_goals: Any = None
    winning_goals_status: Optional[ValueStatus] = None
    winning_goals_precision: Optional[Precision] = None

    shots: Any = None
    shots_status: Optional[ValueStatus] = None
    shots_precision: Optional[Precision] = None

    shots_on_target: Any = None
    shots_on_target_status: Optional[ValueStatus] = None
    shots_on_target_precision: Optional[Precision] = None

    chances_created: Any = None
    chances_created_status: Optional[ValueStatus] = None
    chances_created_precision: Optional[Precision] = None

    # penalties / own goals / key passes
    penalties_taken: Any = None
    penalties_taken_status: Optional[ValueStatus] = None
    penalties_taken_precision: Optional[Precision] = None

    penalties_scored: Any = None
    penalties_scored_status: Optional[ValueStatus] = None
    penalties_scored_precision: Optional[Precision] = None

    penalties_missed: Any = None
    penalties_missed_status: Optional[ValueStatus] = None
    penalties_missed_precision: Optional[Precision] = None

    own_goals: Any = None
    own_goals_status: Optional[ValueStatus] = None
    own_goals_precision: Optional[Precision] = None

    key_passes: Any = None
    key_passes_status: Optional[ValueStatus] = None
    key_passes_precision: Optional[Precision] = None

    # defensive
    tackles: Any = None
    tackles_status: Optional[ValueStatus] = None
    tackles_precision: Optional[Precision] = None

    interceptions: Any = None
    interceptions_status: Optional[ValueStatus] = None
    interceptions_precision: Optional[Precision] = None

    clearances: Any = None
    clearances_status: Optional[ValueStatus] = None
    clearances_precision: Optional[Precision] = None

    blocks: Any = None
    blocks_status: Optional[ValueStatus] = None
    blocks_precision: Optional[Precision] = None

    # goalkeeping
    saves: Any = None
    saves_status: Optional[ValueStatus] = None
    saves_precision: Optional[Precision] = None

    clean_sheets: Any = None
    clean_sheets_status: Optional[ValueStatus] = None
    clean_sheets_precision: Optional[Precision] = None

    goals_conceded: Any = None
    goals_conceded_status: Optional[ValueStatus] = None
    goals_conceded_precision: Optional[Precision] = None

    penalties_saved: Any = None
    penalties_saved_status: Optional[ValueStatus] = None
    penalties_saved_precision: Optional[Precision] = None

    # disciplinary
    yellow_cards: Any = None
    yellow_cards_status: Optional[ValueStatus] = None
    yellow_cards_precision: Optional[Precision] = None

    second_yellow_dismissals: Any = None
    second_yellow_dismissals_status: Optional[ValueStatus] = None
    second_yellow_dismissals_precision: Optional[Precision] = None

    straight_red_cards: Any = None
    straight_red_cards_status: Optional[ValueStatus] = None
    straight_red_cards_precision: Optional[Precision] = None

    total_red_cards: Any = None
    total_red_cards_status: Optional[ValueStatus] = None
    total_red_cards_precision: Optional[Precision] = None

    # --- field-level normalization -------------------------------------------

    @field_validator("canonical_player_id")
    @classmethod
    def _check_canonical_player_id(cls, value):
        return validate_player_id(value)

    @field_validator("season_id")
    @classmethod
    def _check_season_id(cls, value):
        return validate_season_id(value)

    @field_validator("competition_code")
    @classmethod
    def _check_competition_code(cls, value):
        return validate_competition_code(value)

    # --- row-level rules ------------------------------------------------------

    @model_validator(mode="before")
    @classmethod
    def _normalize_metrics(cls, data: Any) -> Any:
        if isinstance(data, Mapping):
            return _normalize_metric_fields(data, METRIC_NAMES)
        return data

    @model_validator(mode="after")
    def _check_row_rules(self) -> "CompetitionStats":
        errors: list[str] = []
        # Every metric status is required on every row (Part 2a tables), even
        # when the value is absent (e.g. None with status 'unknown').
        for name in METRIC_NAMES:
            if getattr(self, f"{name}_status") is None:
                errors.append(f"{name}_status is required on every row")

        # P-2a-27 (hard rule): status 'calculated' only where the total is the
        # sum of exact, non-disputed second_yellow_dismissals + straight_red_cards.
        if self.total_red_cards_status is ValueStatus.CALCULATED:
            sdd_value = self.second_yellow_dismissals
            src_value = self.straight_red_cards
            inputs_exact = (
                self.second_yellow_dismissals_status in _COUNTABLE
                and self.second_yellow_dismissals_precision is Precision.EXACT
                and self.straight_red_cards_status in _COUNTABLE
                and self.straight_red_cards_precision is Precision.EXACT
            )
            if not inputs_exact:
                errors.append(
                    "total_red_cards status 'calculated' requires exact, non-disputed "
                    "second_yellow_dismissals and straight_red_cards (P-2a-27)"
                )
            elif self.total_red_cards != sdd_value + src_value:
                errors.append(
                    f"total_red_cards must equal second_yellow_dismissals + straight_red_cards "
                    f"when calculated ({self.total_red_cards} != {sdd_value} + {src_value})"
                )

        if errors:
            raise ValueError("; ".join(errors))
        return self

    def consistency_flags(self) -> list[str]:
        """Cross-metric relations (dictionary line 512 / P-2b-5); flags only.

        Each relation is evaluated only when every involved metric is countable
        (observed / zero / calculated) and exact; otherwise it is skipped —
        unknown inputs are never treated as zero, and nothing is auto-corrected.
        """
        flags: list[str] = []
        for flag in (
            self._flag_appearances(),
            self._lte_flag("shots_on_target", "shots"),
            self._sum_lte_flag("penalties_scored", "penalties_missed", "penalties_taken"),
            self._gte_flag("goals", "penalties_scored"),
            self._sum_equals_flag("second_yellow_dismissals", "straight_red_cards", "total_red_cards"),
        ):
            if flag is not None:
                flags.append(flag)
        return flags


class SeasonalStats(_StatsRow):
    """One row of ``mufc_seasonal_stats.csv`` (dataset 2; Part 2b-1/2b-2).

    Key ``(canonical_player_id, season_id)`` plus the helper column
    ``competition_rows_included`` (P-2b-4), then the same 81 metric columns as
    dataset 3. Headline totals combine ALL dataset-3 rows for the player-season
    including ``preseason_trophy`` (owner ruling 2026-10-28). Values derive per
    ``dr_seasonal_sum`` — so the total_red_cards sum is a consistency flag here
    (P-2b-5), not a hard error.
    """

    canonical_player_id: str
    season_id: str
    competition_rows_included: Optional[int] = None

    # --- metric triples in dictionary order ----------------------------------

    # playing_time
    appearances: Any = None
    appearances_status: Optional[ValueStatus] = None
    appearances_precision: Optional[Precision] = None

    starts: Any = None
    starts_status: Optional[ValueStatus] = None
    starts_precision: Optional[Precision] = None

    substitute_appearances: Any = None
    substitute_appearances_status: Optional[ValueStatus] = None
    substitute_appearances_precision: Optional[Precision] = None

    minutes: Any = None
    minutes_status: Optional[ValueStatus] = None
    minutes_precision: Optional[Precision] = None

    # attacking_core
    goals: Any = None
    goals_status: Optional[ValueStatus] = None
    goals_precision: Optional[Precision] = None

    assists: Any = None
    assists_status: Optional[ValueStatus] = None
    assists_precision: Optional[Precision] = None

    winning_goals: Any = None
    winning_goals_status: Optional[ValueStatus] = None
    winning_goals_precision: Optional[Precision] = None

    shots: Any = None
    shots_status: Optional[ValueStatus] = None
    shots_precision: Optional[Precision] = None

    shots_on_target: Any = None
    shots_on_target_status: Optional[ValueStatus] = None
    shots_on_target_precision: Optional[Precision] = None

    chances_created: Any = None
    chances_created_status: Optional[ValueStatus] = None
    chances_created_precision: Optional[Precision] = None

    # penalties / own goals / key passes
    penalties_taken: Any = None
    penalties_taken_status: Optional[ValueStatus] = None
    penalties_taken_precision: Optional[Precision] = None

    penalties_scored: Any = None
    penalties_scored_status: Optional[ValueStatus] = None
    penalties_scored_precision: Optional[Precision] = None

    penalties_missed: Any = None
    penalties_missed_status: Optional[ValueStatus] = None
    penalties_missed_precision: Optional[Precision] = None

    own_goals: Any = None
    own_goals_status: Optional[ValueStatus] = None
    own_goals_precision: Optional[Precision] = None

    key_passes: Any = None
    key_passes_status: Optional[ValueStatus] = None
    key_passes_precision: Optional[Precision] = None

    # defensive
    tackles: Any = None
    tackles_status: Optional[ValueStatus] = None
    tackles_precision: Optional[Precision] = None

    interceptions: Any = None
    interceptions_status: Optional[ValueStatus] = None
    interceptions_precision: Optional[Precision] = None

    clearances: Any = None
    clearances_status: Optional[ValueStatus] = None
    clearances_precision: Optional[Precision] = None

    blocks: Any = None
    blocks_status: Optional[ValueStatus] = None
    blocks_precision: Optional[Precision] = None

    # goalkeeping
    saves: Any = None
    saves_status: Optional[ValueStatus] = None
    saves_precision: Optional[Precision] = None

    clean_sheets: Any = None
    clean_sheets_status: Optional[ValueStatus] = None
    clean_sheets_precision: Optional[Precision] = None

    goals_conceded: Any = None
    goals_conceded_status: Optional[ValueStatus] = None
    goals_conceded_precision: Optional[Precision] = None

    penalties_saved: Any = None
    penalties_saved_status: Optional[ValueStatus] = None
    penalties_saved_precision: Optional[Precision] = None

    # disciplinary
    yellow_cards: Any = None
    yellow_cards_status: Optional[ValueStatus] = None
    yellow_cards_precision: Optional[Precision] = None

    second_yellow_dismissals: Any = None
    second_yellow_dismissals_status: Optional[ValueStatus] = None
    second_yellow_dismissals_precision: Optional[Precision] = None

    straight_red_cards: Any = None
    straight_red_cards_status: Optional[ValueStatus] = None
    straight_red_cards_precision: Optional[Precision] = None

    total_red_cards: Any = None
    total_red_cards_status: Optional[ValueStatus] = None
    total_red_cards_precision: Optional[Precision] = None

    # --- field-level normalization -------------------------------------------

    @field_validator("canonical_player_id")
    @classmethod
    def _check_canonical_player_id(cls, value):
        return validate_player_id(value)

    @field_validator("season_id")
    @classmethod
    def _check_season_id(cls, value):
        return validate_season_id(value)

    @field_validator("competition_rows_included")
    @classmethod
    def _check_competition_rows_included(cls, value):
        if value is None:
            return None
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError(f"competition_rows_included must be an integer; got {type(value).__name__}")
        if value < 0:
            raise ValueError("competition_rows_included must be >= 0")
        return value

    # --- row-level rules ------------------------------------------------------

    @model_validator(mode="before")
    @classmethod
    def _normalize_metrics(cls, data: Any) -> Any:
        if isinstance(data, Mapping):
            return _normalize_metric_fields(data, METRIC_NAMES)
        return data

    @model_validator(mode="after")
    def _check_row_rules(self) -> "SeasonalStats":
        errors: list[str] = []
        for name in METRIC_NAMES:
            if getattr(self, f"{name}_status") is None:
                errors.append(f"{name}_status is required on every row")
        if errors:
            raise ValueError("; ".join(errors))
        return self

    def consistency_flags(self) -> list[str]:
        """Cross-metric relations carried over to the seasonal level (P-2b-5).

        Evaluated only when every involved metric is countable and exact; flags
        only, never auto-corrected. Includes the total_red_cards sum, which on
        this derived dataset is a check rather than a hard error.
        """
        flags: list[str] = []
        for flag in (
            self._flag_appearances(),
            self._lte_flag("shots_on_target", "shots"),
            self._sum_lte_flag("penalties_scored", "penalties_missed", "penalties_taken"),
            self._gte_flag("goals", "penalties_scored"),
            self._sum_equals_flag("second_yellow_dismissals", "straight_red_cards", "total_red_cards"),
        ):
            if flag is not None:
                flags.append(flag)
        return flags


class SeasonalBreakdown(_StatsRow):
    """One row of ``mufc_seasonal_breakdown.csv`` (Part 2b-3).

    Composite key ``(canonical_player_id, season_id, competition_scope,
    competition_category)`` plus required ``competition_rows_included`` >= 1.
    Six core metrics only (P-2b-7); the other 21 metrics are split by the filter
    recipe against dataset 3 joined to ``competitions.csv``. Only the
    appearances cross-check applies — the remaining relations involve metrics
    this dataset does not carry.
    """

    canonical_player_id: str
    season_id: str
    competition_scope: CompetitionScope
    competition_category: CompetitionCategory
    competition_rows_included: int

    # --- metric triples in dictionary order (P-2b-7) -------------------------

    appearances: Any = None
    appearances_status: Optional[ValueStatus] = None
    appearances_precision: Optional[Precision] = None

    starts: Any = None
    starts_status: Optional[ValueStatus] = None
    starts_precision: Optional[Precision] = None

    substitute_appearances: Any = None
    substitute_appearances_status: Optional[ValueStatus] = None
    substitute_appearances_precision: Optional[Precision] = None

    minutes: Any = None
    minutes_status: Optional[ValueStatus] = None
    minutes_precision: Optional[Precision] = None

    goals: Any = None
    goals_status: Optional[ValueStatus] = None
    goals_precision: Optional[Precision] = None

    assists: Any = None
    assists_status: Optional[ValueStatus] = None
    assists_precision: Optional[Precision] = None

    # --- field-level normalization -------------------------------------------

    @field_validator("canonical_player_id")
    @classmethod
    def _check_canonical_player_id(cls, value):
        return validate_player_id(value)

    @field_validator("season_id")
    @classmethod
    def _check_season_id(cls, value):
        return validate_season_id(value)

    @field_validator("competition_rows_included")
    @classmethod
    def _check_competition_rows_included(cls, value):
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError(f"competition_rows_included must be an integer; got {type(value).__name__}")
        if value < 1:
            raise ValueError("competition_rows_included must be >= 1")
        return value

    # --- row-level rules ------------------------------------------------------

    @model_validator(mode="before")
    @classmethod
    def _normalize_metrics(cls, data: Any) -> Any:
        if isinstance(data, Mapping):
            return _normalize_metric_fields(data, _BREAKDOWN_CORE_METRICS)
        return data

    @model_validator(mode="after")
    def _check_row_rules(self) -> "SeasonalBreakdown":
        errors: list[str] = []
        for name in _BREAKDOWN_CORE_METRICS:
            if getattr(self, f"{name}_status") is None:
                errors.append(f"{name}_status is required on every row")
        if errors:
            raise ValueError("; ".join(errors))
        return self

    def consistency_flags(self) -> list[str]:
        """Appearances cross-check only (P-2b-5); flags only, never auto-corrected."""
        flag = self._flag_appearances()
        return [flag] if flag is not None else []
