"""Tests for ``src/schema/match_appearances.py`` (DATA_DICTIONARY Part 9).

All fixture data is synthetic placeholders, not sourced records.
"""

import pytest
from pydantic import ValidationError

from src.schema.match_appearances import MatchAppearance, MatchRole


def _row(**kw):
    data = {"match_id": "M00001", "canonical_player_id": "P00001", "season_id": "1950-51",
            "competition_code": "FIXTURE_COMP", "role": "starter", "goals": 0, "sent_off": False,
            "minutes": 90, "minutes_status": "calculated", "minutes_precision": "exact"}
    data.update(kw)
    return data


def test_valid_starter():
    row = MatchAppearance(**_row())
    assert row.role is MatchRole.STARTER and row.minutes == 90


def test_valid_substitute_with_minute():
    row = MatchAppearance(**_row(role="substitute", sub_on_minute=60, minutes=30, substitution_detail="ON for X 60'"))
    assert row.sub_on_minute == 60


def test_sub_minute_only_for_substitutes():
    with pytest.raises(ValidationError, match="only to substitutes"):
        MatchAppearance(**_row(sub_on_minute=60))


def test_unknown_minutes_store_null():
    row = MatchAppearance(**_row(minutes=None, minutes_status="unknown", minutes_precision=None))
    assert row.minutes is None
    with pytest.raises(ValidationError):
        MatchAppearance(**_row(minutes=45, minutes_status="unknown", minutes_precision=None))


def test_at_least_precision_kept():
    assert MatchAppearance(**_row(minutes_precision="at_least")).minutes_precision.value == "at_least"


def test_not_tracked_minutes_rejected():
    with pytest.raises(ValidationError, match="not allowed"):
        MatchAppearance(**_row(minutes=None, minutes_status="not_tracked", minutes_precision=None))


@pytest.mark.parametrize("goals", [-1, 1.5, True, None])
def test_bad_goals(goals):
    with pytest.raises(ValidationError):
        MatchAppearance(**_row(goals=goals))


def test_implausible_minutes():
    with pytest.raises(ValidationError, match="130"):
        MatchAppearance(**_row(minutes=200))


@pytest.mark.parametrize("field,value", [("match_id", "X1"), ("canonical_player_id", "P1"), ("season_id", "1950/51"), ("role", "unused")])
def test_bad_keys(field, value):
    with pytest.raises(ValidationError):
        MatchAppearance(**_row(**{field: value}))


def test_extra_column_rejected():
    with pytest.raises(ValidationError):
        MatchAppearance(**_row(assists=1))
