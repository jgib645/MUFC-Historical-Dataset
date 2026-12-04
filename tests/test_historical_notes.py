"""Tests for ``src/schema/historical_notes.py`` — the typed row model for dataset 9.

Authority: ``docs/DATA_DICTIONARY.md`` Part 3 §3-4 (dataset 9, table lines 705–715;
decisions P-3-13 to P-3-16), all OWNER-APPROVED 2026-11-13. Field names and declaration
order follow the dictionary table exactly. Value-state pairs for ``event_date`` /
``event_season`` use the uniform pair rule via ``common.validate_value_state``; both
columns are Optional, so both sides of each pair may be absent (unlike "Required"
columns whose status siblings must be present on every row). The category vocabulary is
exactly the ten provisional tokens of P-3-14 (U-35: no token invented or dropped here).
Provenance lives in ``sources.csv`` per P-3-16, so provenance columns are rejected as
extra fields. Cross-dataset rules (FK to dataset 1, note_id uniqueness/never-reuse) and
the data-level rules (§2.6 requirement 3; P-3-14 'other' reason in the note text) are out
of scope for a single-row model and are not tested here. All fixtures are synthetic — no
real player or competition data is used.
"""

import pytest
from pydantic import ValidationError

from src.schema.common import ValueStatus
from src.schema.historical_notes import HistoricalNote, NoteCategory


# ---------------------------------------------------------------------------
# Base row: fully valueless valid note; tests override fields.
# ---------------------------------------------------------------------------

def _base(**overrides):
    """A note with no date/season/link data (both optional pairs absent)."""
    data = {
        "note_id": "N00001",
        "canonical_player_id": "P00001",
        "event_date": None,
        "event_date_status": None,
        "event_date_approximate": None,
        "event_season": None,
        "event_season_status": None,
        "note_category": "club_history_event",
        "note_text": "First recorded appearance for the club.",
        "historical_significance": "Marks the earliest documented first-team appearance.",
        "linked_competition_code": None,
        "linked_season_id": None,
        "linked_final_match_marker": None,
    }
    data.update(overrides)
    return data


# ---------------------------------------------------------------------------
# Field names and declaration order (dictionary column order, Part 3 §3-4)
# ---------------------------------------------------------------------------

def test_field_order():
    expected = (
        "note_id", "canonical_player_id",
        "event_date", "event_date_status", "event_date_approximate",
        "event_season", "event_season_status",
        "note_category", "note_text", "historical_significance",
        "linked_competition_code", "linked_season_id", "linked_final_match_marker",
    )
    assert tuple(HistoricalNote.model_fields) == expected


# ---------------------------------------------------------------------------
# Valid rows: fully valueless and concrete examples
# ---------------------------------------------------------------------------

def test_blank_row_valid():
    row = HistoricalNote(**_base())
    assert row.note_id == "N00001"
    assert row.canonical_player_id == "P00001"
    assert row.event_date is None
    assert row.event_date_status is None
    assert row.event_date_approximate is None
    assert row.event_season is None
    assert row.event_season_status is None
    assert row.note_category is NoteCategory.CLUB_HISTORY_EVENT
    assert row.note_text == "First recorded appearance for the club."
    assert row.historical_significance == "Marks the earliest documented first-team appearance."
    assert row.linked_competition_code is None
    assert row.linked_season_id is None
    assert row.linked_final_match_marker is None


def test_concrete_row_with_date_and_links():
    row = HistoricalNote(**_base(
        note_id="N00042",
        event_date="1908-02-08", event_date_status="observed", event_date_approximate=True,
        event_season=None, event_season_status=None,
        note_category="debut_or_farewell",
        note_text="First documented first-team appearance.",
        historical_significance="The earliest recorded debut in club history.",
        linked_competition_code="FA_CUP",
        linked_season_id="1907-08",
        linked_final_match_marker="single_match",
    ))
    assert row.note_id == "N00042"
    assert row.event_date == "1908-02-08"
    assert row.event_date_status is ValueStatus.OBSERVED
    assert row.event_date_approximate is True
    assert row.event_season is None
    assert row.note_category is NoteCategory.DEBUT_OR_FAREWELL
    assert row.linked_competition_code == "FA_CUP"
    assert row.linked_season_id == "1907-08"
    assert row.linked_final_match_marker == "single_match"


def test_concrete_row_with_season_only():
    row = HistoricalNote(**_base(
        note_category="captaincy",
        event_date=None, event_date_status=None,
        event_season="1930-31", event_season_status="observed",
        note_text="Named club captain.",
        historical_significance="First appointment to the captaincy in the 1930s.",
    ))
    assert row.event_date is None
    assert row.event_season == "1930-31"
    assert row.event_season_status is ValueStatus.OBSERVED


# ---------------------------------------------------------------------------
# Omission of every required field (Part 3 §3-4 "Required" columns)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("field", [
    "note_id", "canonical_player_id", "note_category",
    "note_text", "historical_significance",
])
def test_missing_required_field_rejected(field):
    data = _base()
    del data[field]
    with pytest.raises(ValidationError):
        HistoricalNote(**data)


@pytest.mark.parametrize("field", ["note_text", "historical_significance"])
def test_blank_required_free_text_rejected(field):
    with pytest.raises(ValidationError, match="required and must be non-empty"):
        HistoricalNote(**_base(**{field: "   "}))


# ---------------------------------------------------------------------------
# Identifiers (Part 1 §1/§4, P-3-13)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("note_id", ["N00001", "N123456"])
def test_note_id_accepted(note_id):
    assert HistoricalNote(**_base(note_id=note_id)).note_id == note_id


@pytest.mark.parametrize("bad_id", ["X00001", "n00001", "N1234", "P00001"])
def test_bad_note_id_rejected(bad_id):
    with pytest.raises(ValidationError, match="invalid note_id"):
        HistoricalNote(**_base(note_id=bad_id))


@pytest.mark.parametrize("bad_id", ["X00001", "P123456", "p00001"])
def test_bad_player_id_rejected(bad_id):
    with pytest.raises(ValidationError, match="invalid canonical_player_id"):
        HistoricalNote(**_base(canonical_player_id=bad_id))


@pytest.mark.parametrize("season_field", ["event_season", "linked_season_id"])
@pytest.mark.parametrize("bad_season", ["1907-8", "1907-09", "abcd-ef"])
def test_bad_season_id_rejected(season_field, bad_season):
    with pytest.raises(ValidationError, match="invalid season_id"):
        HistoricalNote(**_base(**{season_field: bad_season}))


@pytest.mark.parametrize("bad_code", ["lowercase", "1ABC", "AB"])
def test_bad_linked_competition_code_rejected(bad_code):
    with pytest.raises(ValidationError, match="invalid competition_code"):
        HistoricalNote(**_base(linked_competition_code=bad_code))


# ---------------------------------------------------------------------------
# linked_final_match_marker (Part 2c-2 line 598; mirrors src.schema.titles)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("marker", ["single_match", "first_leg", "second_leg", "replay_1", "replay_12"])
def test_linked_final_match_markers_accepted(marker):
    assert HistoricalNote(**_base(linked_final_match_marker=marker)).linked_final_match_marker == marker


@pytest.mark.parametrize("bad_marker", ["third_leg", "single match", "REPLAY_1", "replay_0", "replay_01"])
def test_bad_linked_final_match_marker_rejected(bad_marker):
    with pytest.raises(ValidationError, match="invalid linked_final_match_marker"):
        HistoricalNote(**_base(linked_final_match_marker=bad_marker))


def test_blank_linked_final_match_marker_normalized_to_none():
    assert HistoricalNote(**_base(linked_final_match_marker="   ")).linked_final_match_marker is None


# ---------------------------------------------------------------------------
# note_category: exactly the ten P-3-14 tokens (U-35 — no invented tokens)
# ---------------------------------------------------------------------------

def test_note_category_tokens_are_exactly_p3_14():
    assert {c.value for c in NoteCategory} == {
        "club_history_event", "squad_group", "decisive_contribution", "captaincy",
        "debut_or_farewell", "injury_return", "club_record", "first_or_last",
        "landmark_match_contribution", "other",
    }


@pytest.mark.parametrize("token", NoteCategory)
def test_all_p3_14_tokens_accepted(token):
    row = HistoricalNote(**_base(note_category=token.value))
    assert row.note_category is token


@pytest.mark.parametrize("bad_token", ["award_win", "Other", "OTHER", "captaincy ", ""])
def test_bad_note_category_rejected(bad_token):
    with pytest.raises(ValidationError):
        HistoricalNote(**_base(note_category=bad_token))


# ---------------------------------------------------------------------------
# event_date: reduced-precision ISO date (P-1b-1) normalization
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("raw, expected", [
    ("1908", "1908"),
    ("1908-02", "1908-02"),
    ("1908-02-08", "1908-02-08"),
])
def test_event_date_normalized_to_reduced_precision_text(raw, expected):
    row = HistoricalNote(**_base(event_date=raw, event_date_status="observed"))
    assert row.event_date == expected


@pytest.mark.parametrize("bad_date", [
    "1900-02-29",  # impossible calendar date (common.parse_partial_date)
    "1908-13",     # month out of range
    "1908-02-31",  # day out of range for the month
    "1908-2",      # single-digit month part — rejected by common.parse_partial_date
    "1908-02-8",   # single-digit day part — rejected by common.parse_partial_date
    "not-a-date",
])
def test_bad_event_date_rejected(bad_date):
    with pytest.raises(ValidationError, match="invalid partial date"):
        HistoricalNote(**_base(event_date=bad_date, event_date_status="observed"))


# ---------------------------------------------------------------------------
# Uniform pair rule on event_date / event_season (§2 + validate_value_state)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("value_field", ["event_date", "event_season"])
def test_present_value_without_status_rejected(value_field):
    value = "1908-02-08" if value_field == "event_date" else "1907-08"
    with pytest.raises(ValidationError, match=f"{value_field}_status is required when {value_field} is present"):
        HistoricalNote(**_base(**{value_field: value}))


@pytest.mark.parametrize("value_field", ["event_date", "event_season"])
def test_observed_with_null_value_rejected(value_field):
    # validate_value_state layer: observed requires a present value.
    with pytest.raises(ValidationError, match="requires a present value"):
        HistoricalNote(**_base(**{f"{value_field}_status": "observed"}))


@pytest.mark.parametrize("state", ["unknown", "not_tracked", "not_applicable"])
def test_valueless_state_without_value_accepted(state):
    # Both sides may be absent or valueless with NULL (Optional columns).
    row = HistoricalNote(**_base(event_date_status=state, event_season_status=state))
    assert row.event_date is None
    assert row.event_season is None
    assert row.event_date_status is ValueStatus(state)


@pytest.mark.parametrize("value_field", ["event_date", "event_season"])
def test_valueless_state_with_present_value_rejected(value_field):
    value = "1908-02-08" if value_field == "event_date" else "1907-08"
    with pytest.raises(ValidationError, match="stores NULL only"):
        HistoricalNote(**_base(**{value_field: value, f"{value_field}_status": "unknown"}))


@pytest.mark.parametrize("value_field", ["event_date", "event_season"])
def test_disputed_with_value_accepted(value_field):
    value = "1908-02-08" if value_field == "event_date" else "1907-08"
    row = HistoricalNote(**_base(**{value_field: value, f"{value_field}_status": "disputed"}))
    assert getattr(row, value_field) is not None
    assert getattr(row, f"{value_field}_status") is ValueStatus.DISPUTED


# ---------------------------------------------------------------------------
# event_date_approximate (strict boolean) and extra="forbid"
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("raw, expected", [
    (True, True), (False, False), ("true", True), ("false", False)])
def test_event_date_approximate_accepted_values(raw, expected):
    assert HistoricalNote(**_base(event_date_approximate=raw)).event_date_approximate is expected


@pytest.mark.parametrize("bad", [1, 0, "yes"])
def test_event_date_approximate_rejects_ints_and_other_strings(bad):
    with pytest.raises(ValidationError):
        HistoricalNote(**_base(event_date_approximate=bad))


def test_extra_column_rejected():
    # P-3-16: provenance lives in sources.csv — a source column on the row must fail.
    with pytest.raises(ValidationError):
        HistoricalNote(**_base(source="some book"))
