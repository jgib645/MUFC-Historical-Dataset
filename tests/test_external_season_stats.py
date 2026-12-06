"""Tests for ``src/schema/external_season_stats.py`` (DATA_DICTIONARY Part 10).

All fixture data is synthetic placeholders, not sourced records.
"""

import pytest
from pydantic import ValidationError

from src.schema.external_season_stats import CompetitionGroup, ExternalSeasonStats


def _row(**kw):
    data = {"canonical_player_id": "P00001", "match_status": "matched", "source": "fixture_source",
            "source_page_type": "season_page", "source_url": "https://example.org/season",
            "source_player_ref": "Fixture_Player", "source_player_name": "Fixture Player", "season_id": "1950-51",
            "competition_group": "league", "raw_competition_label": "League",
            "appearances": 17, "appearances_status": "observed", "starts": 15, "starts_status": "observed",
            "substitute_appearances": 2, "substitute_appearances_status": "observed",
            "goals": 0, "goals_status": "zero", "yellow_cards": None, "yellow_cards_status": "not_tracked",
            "red_cards": None, "red_cards_status": "not_tracked", "needs_review": False}
    data.update(kw)
    return data


def test_valid_row():
    row = ExternalSeasonStats(**_row())
    assert row.competition_group is CompetitionGroup.LEAGUE and row.appearances == 17


def test_apps_must_equal_starts_plus_subs():
    with pytest.raises(ValidationError, match="starts"):
        ExternalSeasonStats(**_row(appearances=18))


def test_unmatched_row_has_no_player_id():
    row = ExternalSeasonStats(**_row(canonical_player_id=None, match_status="unmatched", needs_review=True))
    assert row.canonical_player_id is None
    with pytest.raises(ValidationError, match="exactly when"):
        ExternalSeasonStats(**_row(canonical_player_id=None))
    with pytest.raises(ValidationError, match="exactly when"):
        ExternalSeasonStats(**_row(match_status="unmatched"))


def test_unknown_metric_is_null():
    with pytest.raises(ValidationError):
        ExternalSeasonStats(**_row(goals=0, goals_status="unknown"))
    assert ExternalSeasonStats(**_row(goals=None, goals_status="unknown")).goals is None


def test_needs_player_reference():
    with pytest.raises(ValidationError, match="required"):
        ExternalSeasonStats(**_row(source_player_ref=None, source_player_name=None))


def test_https_url_required():
    with pytest.raises(ValidationError, match="https"):
        ExternalSeasonStats(**_row(source_url="http://example.org"))


def test_bad_group_rejected():
    with pytest.raises(ValidationError):
        ExternalSeasonStats(**_row(competition_group="friendlies"))


def test_extra_column_rejected():
    with pytest.raises(ValidationError):
        ExternalSeasonStats(**_row(assists=3))
