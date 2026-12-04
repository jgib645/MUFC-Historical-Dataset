import pytest
import sys, os
print('sys.path', sys.path)
from src.schema.models import SeasonStatRecord, StatValue, DataStatus, Precision

# Helper to create record with minutes_raw and minimal other fields

def make_record(minutes):
    return SeasonStatRecord(
        source_id="test_src",
        canonical_player_id="player1",
        season_id="2022-23",
        minutes_raw=minutes,
        appearances=StatValue(value=10, status=DataStatus.DERIVED),
        starts=StatValue(value=8, status=DataStatus.DERIVED),
        substitute_in=StatValue(value=2, status=DataStatus.DERIVED),
    )

@pytest.mark.parametrize("raw,expected_value,expected_status,expected_precision", [
    ("0", 0, DataStatus.KNOWN_ZERO, Precision.EXACT),
    ("88", 88, DataStatus.DERIVED, Precision.EXACT),
    ("1h 23m", 83, DataStatus.DERIVED, Precision.EXACT),
    ("90+", 90, DataStatus.DERIVED, Precision.LOWER_BOUND),
    (None, None, DataStatus.UNKNOWN, None),
])
def test_minutes_parsing(raw, expected_value, expected_status, expected_precision):
    rec = make_record(raw)
    assert rec.minutes_parsed.value == expected_value
    assert rec.minutes_parsed.status == expected_status
    assert rec.minutes_precision == expected_precision

@pytest.mark.parametrize("raw", ["abc", "12x", "-5"])
def test_minutes_invalid(raw):
    rec = make_record(raw)
    assert rec.minutes_parsed.value is None
    assert rec.minutes_parsed.status == DataStatus.DISPUTED
    assert rec.minutes_precision is None

# Test card aggregation when both present

def test_card_aggregation():
    rec = SeasonStatRecord(
        source_id="src",
        canonical_player_id="p1",
        season_id="2023-24",
        second_yellow_dismissals=StatValue(value=1, status=DataStatus.DERIVED),
        straight_red_cards=StatValue(value=2, status=DataStatus.DERIVED),
    )
    assert rec.total_red_cards.value == 3
    assert rec.total_red_cards.status == DataStatus.DERIVED

# Test card aggregation missing values

def test_card_aggregation_missing():
    rec = SeasonStatRecord(
        source_id="src",
        canonical_player_id="p1",
        season_id="2023-24",
    )
    assert rec.total_red_cards.value is None
    assert rec.total_red_cards.status == DataStatus.UNKNOWN
