"""Registry of the 27 club statistics metrics (DATA_DICTIONARY Part 2a/2b).

Metric names equal the backticked column names in ``docs/DATA_DICTIONARY.md``.
Each metric has three sibling columns — ``<metric>``, ``<metric>_status``,
``<metric>_precision`` — listed after the key columns of each statistics
dataset table, grouped by family (the Part 2a-3 headings). Family keys are the
snake_case form of those headings; metric order within a family follows the
dataset-3 tables.
"""

from __future__ import annotations

from typing import Any

from src.schema.common import ValueStatus


# The six families in dataset-table order; 27 metrics total (Part 2a-2/2a-3).
METRIC_FAMILIES: dict[str, tuple[str, ...]] = {
    "playing_time": (
        "appearances",
        "starts",
        "substitute_appearances",
        "minutes",
    ),
    "attacking_core": (
        "goals",
        "assists",
        "winning_goals",
        "shots",
        "shots_on_target",
        "chances_created",
    ),
    "penalties_own_goals_key_passes": (
        "penalties_taken",
        "penalties_scored",
        "penalties_missed",
        "own_goals",
        "key_passes",
    ),
    "defensive": (
        "tackles",
        "interceptions",
        "clearances",
        "blocks",
    ),
    "goalkeeping": (
        "saves",
        "clean_sheets",
        "goals_conceded",
        "penalties_saved",
    ),
    "disciplinary": (
        "yellow_cards",
        "second_yellow_dismissals",
        "straight_red_cards",
        "total_red_cards",
    ),
}

METRIC_NAMES: tuple[str, ...] = tuple(
    name for family in METRIC_FAMILIES.values() for name in family
)


def metric_columns(name: str) -> tuple[str, str, str]:
    """The three sibling columns of one metric, in dictionary column order."""
    if name not in METRIC_NAMES:
        raise ValueError(
            f"unknown metric {name!r}; expected one of " + ", ".join(METRIC_NAMES)
        )
    return (name, f"{name}_status", f"{name}_precision")


def all_metric_columns() -> tuple[str, ...]:
    """All 81 metric columns in the dictionary's dataset column order."""
    return tuple(col for name in METRIC_NAMES for col in metric_columns(name))


# States that may appear on a fully valueless row: the §2 valueless states plus
# disputed (disputed-without-value also stores NULL with no precision).
_BLANK_STATES = frozenset(
    {
        ValueStatus.UNKNOWN,
        ValueStatus.NOT_TRACKED,
        ValueStatus.NOT_APPLICABLE,
        ValueStatus.DISPUTED,
    }
)


def blank_metric_columns(status: ValueStatus | str = ValueStatus.UNKNOWN) -> dict[str, Any]:
    """Map every metric column of a fully valueless row.

    ``status`` must be one of unknown / not_tracked / not_applicable (valueless
    per §2) or disputed (disputed-without-value). Each ``<metric>`` and
    ``<metric>_precision`` column maps to None; each ``<metric>_status`` column
    is set to ``status`` so that key columns plus this mapping already form a
    valid row.
    """
    if isinstance(status, str):
        try:
            status = ValueStatus(status)
        except ValueError as exc:
            raise ValueError(
                f"unknown value status {status!r}; expected one of "
                + ", ".join(s.value for s in ValueStatus)
            ) from exc
    if status not in _BLANK_STATES:
        raise ValueError(
            f"blank metric columns need a state that stores NULL; got {status.value!r}"
        )
    data: dict[str, Any] = {}
    for name in METRIC_NAMES:
        data[name] = None
        data[f"{name}_status"] = status
        data[f"{name}_precision"] = None
    return data
