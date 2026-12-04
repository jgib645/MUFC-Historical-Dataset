"""Tests for ``src/schema/club_history.py`` (DATA_DICTIONARY Part 8 PROPOSAL).

Authority: ``docs/proposals/part8_club_history.md``. All fixture data is
synthetic: codes, names and dates are invented placeholders, not sourced records.
"""

import pytest
from pydantic import ValidationError

from src.schema.club_history import (
    ClubEvent,
    ClubEventPlayer,
    ClubIdentity,
    EventCategory,
    Ground,
    GroundCapacity,
    GroundName,
    HomeGround,
    Season,
)


# ---------------------------------------------------------------------------
# ClubIdentity (dataset 26)
# ---------------------------------------------------------------------------

def _identity(**kw):
    data = {
        "identity_code": "FIXTURE_CLUB_A",
        "official_name": "Fixture Club A",
        "organization_type": "members_club",
        "organization_type_status": "observed",
        "start_date": "1900",
        "start_date_status": "observed",
        "needs_review": False,
    }
    data.update(kw)
    return data


def test_identity_valid_minimal():
    row = ClubIdentity(**_identity())
    assert row.end_date is None


def test_identity_disputed_start_with_null_value():
    row = ClubIdentity(**_identity(start_date=None, start_date_status="disputed"))
    assert row.start_date is None


def test_identity_requires_start_status():
    with pytest.raises(ValidationError, match="start_date_status is required"):
        ClubIdentity(**_identity(start_date=None, start_date_status=None))


def test_identity_end_before_start_rejected():
    with pytest.raises(ValidationError, match="before start date"):
        ClubIdentity(**_identity(start_date="1902-04", end_date="1901", end_date_status="observed"))


def test_identity_other_type_needs_note():
    with pytest.raises(ValidationError, match="identity_note"):
        ClubIdentity(**_identity(organization_type="other"))


def test_identity_self_predecessor_rejected():
    with pytest.raises(ValidationError, match="predecessor"):
        ClubIdentity(**_identity(predecessor_identity_code="FIXTURE_CLUB_A"))


def test_identity_bad_code_rejected():
    with pytest.raises(ValidationError, match="identity_code"):
        ClubIdentity(**_identity(identity_code="fixture club"))


def test_identity_change_event_id_format():
    assert ClubIdentity(**_identity(change_event_id="CE00001")).change_event_id == "CE00001"
    with pytest.raises(ValidationError, match="event_id"):
        ClubIdentity(**_identity(change_event_id="E1"))


def test_identity_extra_column_rejected():
    with pytest.raises(ValidationError):
        ClubIdentity(**_identity(source="x"))


# ---------------------------------------------------------------------------
# Ground and child tables (dataset 27)
# ---------------------------------------------------------------------------

def _ground(**kw):
    data = {"ground_code": "FIXTURE_GROUND", "primary_name": "Fixture Ground", "needs_review": False}
    data.update(kw)
    return data


def test_ground_valid_with_coordinates():
    row = Ground(**_ground(latitude="53.4", latitude_status="observed", longitude=-2.2, longitude_status="observed"))
    assert row.latitude == pytest.approx(53.4)


def test_ground_coordinates_must_pair():
    with pytest.raises(ValidationError, match="together"):
        Ground(**_ground(latitude=53.4, latitude_status="observed"))


def test_ground_coordinate_range():
    with pytest.raises(ValidationError, match="latitude"):
        Ground(**_ground(latitude=95, latitude_status="observed", longitude=0.5, longitude_status="observed"))


def test_ground_unknown_location_is_null():
    row = Ground(**_ground(locality=None, locality_status="unknown"))
    assert row.locality is None
    with pytest.raises(ValidationError, match="NULL only"):
        Ground(**_ground(locality="Somewhere", locality_status="unknown"))


def test_ground_close_before_open_rejected():
    with pytest.raises(ValidationError, match="before start"):
        Ground(**_ground(opened_date="1910", opened_date_status="observed",
                         closed_date="1905", closed_date_status="observed"))


def test_ground_name_requires_start_date():
    with pytest.raises(ValidationError, match="start_date"):
        GroundName(ground_code="FIXTURE_GROUND", ground_name="Name", start_date="", start_date_status="observed")


def test_ground_name_valid():
    row = GroundName(ground_code="FIXTURE_GROUND", ground_name="Name", start_date="1910-02",
                     start_date_status="observed", end_date="1920", end_date_status="observed")
    assert row.start_date == "1910-02"


def test_capacity_positive_integer():
    ok = GroundCapacity(ground_code="FIXTURE_GROUND", effective_date="1910", effective_date_status="observed",
                        capacity=50000, capacity_status="observed", capacity_precision="at_least",
                        capacity_basis="estimated")
    assert ok.capacity == 50000
    for bad in (0, -1, True, 1.5):
        with pytest.raises(ValidationError):
            GroundCapacity(ground_code="FIXTURE_GROUND", effective_date="1910", effective_date_status="observed",
                           capacity=bad, capacity_status="observed", capacity_basis="official")


def test_capacity_unknown_without_precision():
    row = GroundCapacity(ground_code="FIXTURE_GROUND", effective_date="1910", effective_date_status="observed",
                         capacity=None, capacity_status="unknown", capacity_basis="official")
    assert row.capacity is None
    with pytest.raises(ValidationError, match="precision"):
        GroundCapacity(ground_code="FIXTURE_GROUND", effective_date="1910", effective_date_status="observed",
                       capacity=None, capacity_status="unknown", capacity_precision="exact",
                       capacity_basis="official")


# ---------------------------------------------------------------------------
# HomeGround (dataset 28)
# ---------------------------------------------------------------------------

def _home(**kw):
    data = {"ground_code": "FIXTURE_GROUND", "start_date": "1910-02-19", "start_date_status": "observed",
            "home_ground_type": "primary", "needs_review": False}
    data.update(kw)
    return data


def test_home_ground_defaults_to_first_team():
    assert HomeGround(**_home()).team_code == "first_team"


def test_home_ground_bad_type():
    with pytest.raises(ValidationError):
        HomeGround(**_home(home_ground_type="shared"))


def test_home_ground_bad_team_code():
    with pytest.raises(ValidationError, match="team_code"):
        HomeGround(**_home(team_code="First Team"))


def test_home_ground_end_before_start():
    with pytest.raises(ValidationError, match="before start"):
        HomeGround(**_home(end_date="1909", end_date_status="observed"))


# ---------------------------------------------------------------------------
# ClubEvent and bridge (dataset 29)
# ---------------------------------------------------------------------------

def _event(**kw):
    data = {
        "event_id": "CE00001",
        "event_date": "1950-01-01",
        "event_date_status": "observed",
        "event_category": "name_change",
        "event_title": "Fixture club renamed",
        "event_text": "Synthetic fixture text.",
        "historical_significance": "Synthetic significance.",
        "needs_review": False,
    }
    data.update(kw)
    return data


def test_event_valid():
    row = ClubEvent(**_event(linked_identity_code="FIXTURE_CLUB_A", linked_season_id="1949-50"))
    assert row.event_category is EventCategory.NAME_CHANGE


def test_event_title_allows_years_and_ordinals():
    assert ClubEvent(**_event(event_title="1950 fixture event, 1st of its kind")).event_title


@pytest.mark.parametrize("title", ["Won 9-0 at home", "Takeover for £790m", "Crowd of 70000"])
def test_event_title_rejects_stats_and_money(title):
    with pytest.raises(ValidationError, match="rule 6"):
        ClubEvent(**_event(event_title=title))


def test_event_title_length():
    with pytest.raises(ValidationError, match="80"):
        ClubEvent(**_event(event_title="x" * 81))


@pytest.mark.parametrize("field,value", [
    ("linked_match_id", "M00001"),
    ("linked_staff_id", "S00001"),
    ("linked_tenure_id", "T00001"),
    ("linked_owner_id", "OW00001"),
    ("linked_stake_id", "OS00001"),
    ("linked_finance_event_id", "FE00001"),
])
def test_event_part7_links_accept_own_prefix(field, value):
    assert getattr(ClubEvent(**_event(**{field: value})), field) == value


@pytest.mark.parametrize("field,value", [
    ("linked_match_id", "S00001"),
    ("linked_owner_id", "O00001"),
    ("linked_stake_id", "OW00001"),
])
def test_event_part7_links_reject_wrong_prefix(field, value):
    with pytest.raises(ValidationError):
        ClubEvent(**_event(**{field: value}))


def test_event_end_requires_start():
    with pytest.raises(ValidationError, match="requires event_date"):
        ClubEvent(**_event(event_date=None, event_date_status=None,
                           event_end_date="1950", event_end_date_status="observed"))


def test_event_end_before_start():
    with pytest.raises(ValidationError, match="before start"):
        ClubEvent(**_event(event_end_date="1949", event_end_date_status="observed"))


def test_event_bad_id():
    with pytest.raises(ValidationError, match="event_id"):
        ClubEvent(**_event(event_id="N00001"))


def test_event_player_bridge():
    row = ClubEventPlayer(event_id="CE00001", canonical_player_id="P00001", involvement_code="survived",
                          player_note_id="N00001", needs_review=False)
    assert row.player_note_id == "N00001"


def test_event_player_other_needs_note():
    with pytest.raises(ValidationError, match="involvement_note"):
        ClubEventPlayer(event_id="CE00001", canonical_player_id="P00001", involvement_code="other",
                        needs_review=False)


def test_event_player_bad_player_id():
    with pytest.raises(ValidationError):
        ClubEventPlayer(event_id="CE00001", canonical_player_id="P1", involvement_code="participant",
                        needs_review=False)


# ---------------------------------------------------------------------------
# Season (dataset 30)
# ---------------------------------------------------------------------------

def _season(**kw):
    data = {"season_id": "1950-51", "season_type": "regular", "identity_code": "FIXTURE_CLUB_A",
            "league_competition_code": "FIXTURE_LEAGUE", "league_competition_code_status": "observed",
            "league_tier": 1, "league_tier_status": "observed", "needs_review": False}
    data.update(kw)
    return data


def test_season_valid():
    assert Season(**_season()).league_tier == 1


def test_season_pre_league_not_applicable():
    row = Season(**_season(league_competition_code=None, league_competition_code_status="not_applicable",
                           league_tier=None, league_tier_status="not_applicable"))
    assert row.league_tier is None


@pytest.mark.parametrize("tier", [0, -1, True, 1.0])
def test_season_bad_tier(tier):
    with pytest.raises(ValidationError, match="league_tier"):
        Season(**_season(league_tier=tier))


def test_season_tier_requires_league():
    with pytest.raises(ValidationError, match="requires league_competition_code"):
        Season(**_season(league_competition_code=None, league_competition_code_status="unknown"))


def test_season_in_progress_has_no_end():
    with pytest.raises(ValidationError, match="in_progress"):
        Season(**_season(season_type="in_progress", end_date="1951-05", end_date_status="observed"))


def test_season_bad_season_id():
    with pytest.raises(ValidationError):
        Season(**_season(season_id="1950/51"))
