"""Typed row model for the international careers dataset (DATA_DICTIONARY Part 3 §3-1).

``InternationalCareer`` — dataset 7, ``international_careers.csv``: one row per player × nation covering the whole senior career before, during and after United (P-3-1); a player may hold rows for more than one nation. Key ``(canonical_player_id, nation_code)``; FK → dataset 1 only. International data is independent of MUFC dates and never joins to MUFC club rows (Part 3 §3-1 scope rules); youth, B-team, unofficial and Olympic appearances are excluded (rules 5–6).

Field names and declaration order follow the dictionary table exactly: two key columns, then 25 metric triples in dictionary order — ``caps``, ``starts``, ``substitute_appearances``, ``minutes``, ``tournament_appearances``, then the 20 metrics SPEC §2.4 names, mapped to the club metric names (P-3-4). ``chances_created``, ``key_passes`` and ``own_goals`` are not in this dataset (P-3-4), and there is no field named ``appearances`` — ``caps`` is the appearances metric (§2.4 "senior international caps"). Every ``<metric>_status`` is required on every row; a value stays NULL unless its state supports a number, unknown never becomes zero (P-3-5), and a missing precision on a present value normalizes to ``exact`` (D-05). Provenance stays in the shared ``sources.csv`` architecture — this model carries no provenance columns.

Cross-metric relations are flags only: they surface as :meth:`consistency_flags` results and are never auto-corrected. The P-2b-5 cross-checks apply to these rows, so a stored ``total_red_cards`` that is not marked ``calculated`` surfaces sum mismatches as flags only; a stored value with status ``calculated`` must instead equal the sum of exact, non-disputed ``second_yellow_dismissals`` + ``straight_red_cards`` (P-3-17; the dataset-3 P-2a-27 pattern) or it is a validation error at row validation. There is also the ``tournament_appearances <= caps`` subset rule (P-3-3). Cross-dataset rules — FK resolution against dataset 1 and key uniqueness — are out of scope for this single-row model.

Only ``src.schema.common`` provides shared vocabulary — this module must not import ``src.schema.models``.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, field_validator, model_validator

from src.schema.common import (
    Precision,
    ValueStatus,
    validate_metric,
    validate_nation_code,
    validate_player_id,
)


# The 25 metrics carried by dataset-7 rows in dictionary column order
# (Part 3 §3-1 table; P-3-4). ``caps`` is the appearances metric for this
# dataset — there is no field named ``appearances``.
_METRIC_NAMES: tuple[str, ...] = (
    "caps",
    "starts",
    "substitute_appearances",
    "minutes",
    "tournament_appearances",
    # attacking_core (§2.4)
    "goals",
    "assists",
    "winning_goals",
    "shots",
    "shots_on_target",
    # penalties (§2.4)
    "penalties_taken",
    "penalties_scored",
    "penalties_missed",
    # defensive (§2.4)
    "tackles",
    "interceptions",
    "clearances",
    "blocks",
    # goalkeeping (§2.4)
    "saves",
    "clean_sheets",
    "goals_conceded",
    "penalties_saved",
    # disciplinary (§2.4)
    "yellow_cards",
    "second_yellow_dismissals",
    "straight_red_cards",
    "total_red_cards",
)


# Countable states for cross-metric arithmetic (P-2b-5; dictionary line 512):
# only observed / zero / calculated carry a value usable in sums and
# comparisons. Disputed inputs are excluded — a disputed input makes any derived
# figure non-authoritative, so relations involving one are skipped.
_COUNTABLE = frozenset(
    {ValueStatus.OBSERVED, ValueStatus.ZERO, ValueStatus.CALCULATED}
)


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


class InternationalCareer(BaseModel):
    """One row of ``international_careers.csv`` (dataset 7; Part 3 §3-1).

    Key ``(canonical_player_id, nation_code)`` — FK → dataset 1 only. One row per
    player × nation covering the whole senior career regardless of MUFC dates
    (P-3-1). ``caps`` counts appearances in official senior national-team matches,
    including recognized friendlies; youth, B-team, unofficial and Olympic matches
    are excluded (P-3-2). ``tournament_appearances`` is a subset of ``caps`` (P-3-3).

    Every ``<metric>_status`` is required on every row, even when the value is
    absent (e.g. None with status 'unknown'). A missing precision on a present
    value normalizes to ``exact`` (D-05); unknown never becomes zero, and 0 only
    stores under status ``zero``. Incomplete historical records stay visible via
    precision ``partial`` or state ``unknown``, never filled or zeroed (P-3-5). A
    stored ``total_red_cards`` with status ``calculated`` must equal the sum of
    exact, non-disputed ``second_yellow_dismissals`` + ``straight_red_cards`` or it
    is a validation error at row validation (P-3-17; dataset 3's P-2a-27 pattern);
    totals not marked ``calculated`` keep the flag-only mismatch treatment.

    Cross-dataset rules — FK resolution against dataset 1 and key uniqueness — are
    out of scope for this single-row model. Provenance lives in the shared
    ``sources.csv`` architecture, not on this row.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    canonical_player_id: str
    nation_code: str

    # --- metric triples in dictionary order (Part 3 §3-1) ----------------------
    # Typed Any on purpose so raw bool/float inputs reach the normalizer and are
    # rejected there with a clear message instead of being silently coerced.

    caps: Any = None
    caps_status: Optional[ValueStatus] = None
    caps_precision: Optional[Precision] = None

    starts: Any = None
    starts_status: Optional[ValueStatus] = None
    starts_precision: Optional[Precision] = None

    substitute_appearances: Any = None
    substitute_appearances_status: Optional[ValueStatus] = None
    substitute_appearances_precision: Optional[Precision] = None

    minutes: Any = None
    minutes_status: Optional[ValueStatus] = None
    minutes_precision: Optional[Precision] = None

    tournament_appearances: Any = None
    tournament_appearances_status: Optional[ValueStatus] = None
    tournament_appearances_precision: Optional[Precision] = None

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

    penalties_taken: Any = None
    penalties_taken_status: Optional[ValueStatus] = None
    penalties_taken_precision: Optional[Precision] = None

    penalties_scored: Any = None
    penalties_scored_status: Optional[ValueStatus] = None
    penalties_scored_precision: Optional[Precision] = None

    penalties_missed: Any = None
    penalties_missed_status: Optional[ValueStatus] = None
    penalties_missed_precision: Optional[Precision] = None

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

    @field_validator("nation_code")
    @classmethod
    def _check_nation_code(cls, value):
        return validate_nation_code(value)

    # --- row-level rules ------------------------------------------------------

    @model_validator(mode="before")
    @classmethod
    def _normalize_metrics(cls, data: Any) -> Any:
        if isinstance(data, Mapping):
            return _normalize_metric_fields(data, _METRIC_NAMES)
        return data

    @model_validator(mode="after")
    def _check_row_rules(self) -> "InternationalCareer":
        errors: list[str] = []
        # Every metric status is required on every row (Part 3 §3-1 table), even
        # when the value is absent (e.g. None with status 'unknown').
        for name in _METRIC_NAMES:
            if getattr(self, f"{name}_status") is None:
                errors.append(f"{name}_status is required on every row")

        # P-3-17 / P-2a-27 (hard rule): a stored total_red_cards with status
        # 'calculated' must be the sum of exact, non-disputed
        # second_yellow_dismissals + straight_red_cards. Missing, unknown,
        # not_tracked, not_applicable, disputed or non-exact inputs cannot
        # support it; nothing is ever auto-corrected (P-3-17).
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
                    "second_yellow_dismissals and straight_red_cards (P-2a-27; P-3-17)"
                )
            elif self.total_red_cards != sdd_value + src_value:
                errors.append(
                    f"total_red_cards must equal second_yellow_dismissals + straight_red_cards "
                    f"when calculated ({self.total_red_cards} != {sdd_value} + {src_value})"
                )

        if errors:
            raise ValueError("; ".join(errors))
        return self

    # --- consistency checks (flags only) ---------------------------------------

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

    def consistency_flags(self) -> list[str]:
        """Cross-metric relations (P-2b-5 applied to dataset 7; P-3-3); flags only.

        Each relation is evaluated only when every involved metric is countable
        (observed / zero / calculated) and exact; otherwise it is skipped —
        unknown inputs are never treated as zero, disputed inputs make any derived
        figure non-authoritative, and nothing is auto-corrected. The relations:

        - ``starts + substitute_appearances = caps`` (Part 3 §3-1 ``starts`` row)
        - ``shots_on_target <= shots`` (P-2b-5)
        - ``penalties_scored + penalties_missed <= penalties_taken`` (P-2b-5)
        - ``goals >= penalties_scored`` (P-2b-5)
        - ``second_yellow_dismissals + straight_red_cards = total_red_cards``
          (P-2b-5; flag-only for totals not marked ``calculated`` — a stored total
          with status ``calculated`` that fails this sum is the P-3-17 / P-2a-27
          validation error, raised at row validation)
        - ``tournament_appearances <= caps`` (P-3-3 subset rule)
        """
        flags: list[str] = []
        for flag in (
            self._sum_equals_flag("starts", "substitute_appearances", "caps"),
            self._lte_flag("shots_on_target", "shots"),
            self._sum_lte_flag("penalties_scored", "penalties_missed", "penalties_taken"),
            self._gte_flag("goals", "penalties_scored"),
            self._sum_equals_flag("second_yellow_dismissals", "straight_red_cards", "total_red_cards"),
            self._lte_flag("tournament_appearances", "caps"),
        ):
            if flag is not None:
                flags.append(flag)
        return flags
