"""Tests for ``src/schema/players.py`` — the typed model for ``mufc_players.csv``.

Authority: ``docs/DATA_DICTIONARY.md`` Part 1b (field table, P-1b-3 matrix,
P-1b-4 date states, P-1b-5 position vocabulary) and Pass 3-3 (academy fields).
All fixture data is synthetic — invented names, IDs and dates only. Value-state
pair failures at the raw helper level (e.g. ``("", disputed)``) are covered in
``tests/test_common.py``; here pairs are exercised through the row validator.
"""

import pytest
from pydantic import ValidationError

from src.schema.players import MufcPlayer


def _base(**overrides):
    """A minimal valid player row; tests override fields as needed."""
    data = {
        "canonical_player_id": "P00001",
        "display_name": "Fixture Player One",
        # position_group / primary_position are Required columns: their status
        # siblings must be present on every row (value absent here → unknown).
        "position_group_status": "unknown",
        "primary_position_status": "unknown",
        "mufc_academy_graduate": False,
        "identity_verification_status": "unverified",
        "academy_needs_review": False,
    }
    data.update(overrides)
    return data


# ---------------------------------------------------------------------------
# Field names and shape (DATA_DICTIONARY Part 1b + Pass 3-3 column order)
# ---------------------------------------------------------------------------

def test_field_names_match_dictionary_order():
    expected = (
        "canonical_player_id", "merged_into_player_id", "display_name",
        "full_name", "full_name_status",
        "date_of_birth", "date_of_birth_status", "date_of_birth_approximate",
        "place_of_birth", "place_of_birth_status",
        "date_of_death", "date_of_death_status", "date_of_death_approximate",
        "place_of_death", "place_of_death_status",
        "nationality", "nationality_status",
        "position_group", "position_group_status",
        "primary_position", "primary_position_status",
        "secondary_positions",
        "preferred_foot", "preferred_foot_status",
        "height_cm", "height_cm_status",
        "mufc_debut_date", "mufc_debut_date_status", "mufc_debut_date_approximate",
        "mufc_last_appearance_date", "mufc_last_appearance_date_status",
        "mufc_last_appearance_date_approximate",
        "mufc_first_season", "mufc_first_season_status",
        "mufc_last_season", "mufc_last_season_status",
        "mufc_academy_graduate",
        "identity_verification_status",
        "player_record_status",
        "aliases",
        "identity_notes",
        "academy_start_date", "academy_start_date_status",
        "academy_start_date_approximate",
        "academy_end_date", "academy_end_date_status",
        "academy_end_date_approximate",
        "academy_note",
        "academy_needs_review",
        "player_scope",
    )
    assert tuple(MufcPlayer.model_fields) == expected


def test_player_scope_defaults_to_official_and_accepts_wartime_only():
    assert MufcPlayer(**_base()).player_scope.value == "official"
    assert MufcPlayer(**_base(player_scope="wartime_only")).player_scope.value == "wartime_only"
    with pytest.raises(ValidationError):
        MufcPlayer(**_base(player_scope="guest"))


def test_valid_minimal_row():
    player = MufcPlayer(**_base())
    assert player.canonical_player_id == "P00001"
    assert player.mufc_academy_graduate is False
    assert player.player_record_status.value == "candidate"
    assert player.full_name is None


# ---------------------------------------------------------------------------
# Required keys, extra keys, frozen model
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("missing", [
    "canonical_player_id", "display_name", "mufc_academy_graduate",
    "identity_verification_status", "academy_needs_review",
])
def test_required_key_omissions(missing):
    data = _base()
    del data[missing]
    with pytest.raises(ValidationError):
        MufcPlayer(**data)


def test_unknown_field_rejected():
    with pytest.raises(ValidationError):
        MufcPlayer(**_base(invented_column="x"))


def test_frozen_assignment_raises():
    player = MufcPlayer(**_base())
    with pytest.raises(ValidationError):
        player.display_name = "Renamed"


# ---------------------------------------------------------------------------
# Identifiers and free text
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("bad", ["P123", "p00001", "P0000 1", "", "N00001"])
def test_canonical_player_id_format(bad):
    with pytest.raises(ValidationError):
        MufcPlayer(**_base(canonical_player_id=bad))


@pytest.mark.parametrize("blank", ["", "   "])
def test_display_name_must_be_nonempty(blank):
    with pytest.raises(ValidationError):
        MufcPlayer(**_base(display_name=blank))


# ---------------------------------------------------------------------------
# Value-state pairs (row level, §2 uniform pair rule)
# ---------------------------------------------------------------------------

def test_full_name_without_status_rejected():
    with pytest.raises(ValidationError):
        MufcPlayer(**_base(full_name="Fixture Player One"))


def test_nationality_without_status_rejected():
    with pytest.raises(ValidationError):
        MufcPlayer(**_base(nationality=["England"]))


def test_position_group_without_status_rejected():
    # Status explicitly absent: required-column rule (and the pair rule).
    with pytest.raises(ValidationError):
        MufcPlayer(**_base(position_group="forward", position_group_status=None))


@pytest.mark.parametrize("status_field", [
    "position_group_status", "primary_position_status",
])
def test_required_position_statuses_rejected_when_absent(status_field):
    # Required columns: the status must be present even when the value is None.
    data = _base()
    del data[status_field]
    with pytest.raises(ValidationError):
        MufcPlayer(**data)


def test_position_none_with_unknown_accepted():
    player = MufcPlayer(**_base(position_group=None, position_group_status="unknown",
                                primary_position=None, primary_position_status="unknown"))
    assert player.position_group is None and player.primary_position is None


def test_position_values_with_observed_accepted():
    player = MufcPlayer(**_base(position_group="forward", position_group_status="observed",
                                primary_position="winger", primary_position_status="observed"))
    assert player.position_group.value == "forward"
    assert player.primary_position.value == "winger"


def test_observed_with_null_value_rejected():
    # validate_value_state layer: observed requires a present value.
    with pytest.raises(ValidationError):
        MufcPlayer(**_base(full_name=None, full_name_status="observed"))


def test_disputed_allows_null_at_model_level():
    player = MufcPlayer(**_base(full_name=None, full_name_status="disputed"))
    assert player.full_name is None


def test_blank_normalized_to_none_passes_with_unknown():
    # Raw ("", disputed) fails at the helper level (tests/test_common.py);
    # the model normalizes blanks to NULL first, so blank + unknown passes.
    player = MufcPlayer(**_base(full_name="", full_name_status="unknown"))
    assert player.full_name is None


def test_both_absent_ok_on_required_columns():
    player = MufcPlayer(**_base())  # no full_name / date_of_birth pairs at all
    assert player.date_of_birth is None and player.place_of_birth is None


# ---------------------------------------------------------------------------
# Dates, seasons, lists, heights, booleans
# ---------------------------------------------------------------------------

def test_partial_date_normalization():
    player = MufcPlayer(**_base(
        date_of_birth=" 1897-05 ", date_of_birth_status="observed",
        mufc_debut_date="1900", mufc_debut_date_status="observed",
    ))
    assert player.date_of_birth == "1897-05"
    assert player.mufc_debut_date == "1900"


@pytest.mark.parametrize("bad", ["1897-5", "1897-13", "1897-02-30", "abc"])
def test_invalid_partial_dates_rejected(bad):
    with pytest.raises(ValidationError):
        MufcPlayer(**_base(date_of_birth=bad, date_of_birth_status="observed"))


def test_season_normalization():
    player = MufcPlayer(**_base(
        mufc_first_season="1894-95", mufc_first_season_status="observed"))
    assert player.mufc_first_season == "1894-95"


@pytest.mark.parametrize("bad", ["1894", "1894-96", "abcd-e"])
def test_invalid_seasons_rejected(bad):
    with pytest.raises(ValidationError):
        MufcPlayer(**_base(mufc_first_season=bad, mufc_first_season_status="observed"))


def test_nationality_pipe_list_from_string():
    player = MufcPlayer(**_base(nationality="England|Scotland", nationality_status="observed"))
    assert player.nationality == ["England", "Scotland"]


def test_nationality_list_input_accepted():
    player = MufcPlayer(**_base(nationality=["England"], nationality_status="observed"))
    assert player.nationality == ["England"]


@pytest.mark.parametrize("raw", ["England||Scotland", "|England"])
def test_pipe_list_empty_item_rejected(raw):
    with pytest.raises(ValidationError):
        MufcPlayer(**_base(nationality=raw, nationality_status="observed"))


def test_aliases_blank_to_none():
    player = MufcPlayer(**_base(aliases="  "))
    assert player.aliases is None


def test_secondary_positions_vocab_ok_and_rejected():
    player = MufcPlayer(**_base(secondary_positions="centre_half|wing_back"))
    assert player.secondary_positions == ["centre_half", "wing_back"]
    with pytest.raises(ValidationError):
        MufcPlayer(**_base(secondary_positions=["striker"]))


@pytest.mark.parametrize("field,value", [
    ("position_group", "striker"),
    ("primary_position", "centre-half"),
    ("preferred_foot", "both"),
])
def test_enum_tokens_rejected(field, value):
    with pytest.raises(ValidationError):
        MufcPlayer(**_base(**{field: value}, **{field + "_status": "observed"}))


def test_height_cm_coercions():
    player = MufcPlayer(**_base(height_cm="180", height_cm_status="observed"))
    assert player.height_cm == 180
    player2 = MufcPlayer(**_base(height_cm=181, height_cm_status="observed"))
    assert player2.height_cm == 181


@pytest.mark.parametrize("bad", [True, False, "180cm", "17.5"])
def test_height_cm_rejections(bad):
    with pytest.raises(ValidationError):
        MufcPlayer(**_base(height_cm=bad, height_cm_status="observed"))


def test_academy_graduate_tri_state():
    assert MufcPlayer(**_base(mufc_academy_graduate=None)).mufc_academy_graduate is None
    assert MufcPlayer(**_base(mufc_academy_graduate="true")).mufc_academy_graduate is True
    with pytest.raises(ValidationError):
        MufcPlayer(**_base(mufc_academy_graduate="yes"))


@pytest.mark.parametrize("field", [
    "academy_needs_review",
    "date_of_birth_approximate",
    "date_of_death_approximate",
    "mufc_debut_date_approximate",
    "mufc_last_appearance_date_approximate",
    "academy_start_date_approximate",
    "academy_end_date_approximate",
])
@pytest.mark.parametrize("bad", [1, 0, "maybe"])
def test_strict_bool_rejects_ints_and_other_strings(field, bad):
    with pytest.raises(ValidationError):
        MufcPlayer(**_base(**{field: bad}))


# ---------------------------------------------------------------------------
# P-1b-4 date states; merged_into rules (row 166); identity_notes (row 185)
# ---------------------------------------------------------------------------

def test_debut_date_calculated_rejected():
    with pytest.raises(ValidationError):
        MufcPlayer(**_base(mufc_debut_date="1900", mufc_debut_date_status="calculated"))


def test_season_calculated_allowed():
    player = MufcPlayer(**_base(mufc_first_season="1894-95", mufc_first_season_status="calculated"))
    assert player.mufc_first_season == "1894-95"


def test_merged_requires_merged_into():
    with pytest.raises(ValidationError):
        MufcPlayer(**_base(player_record_status="merged",
                           identity_verification_status="verified",
                           identity_notes="note"))


def test_non_merged_must_be_blank():
    with pytest.raises(ValidationError):
        MufcPlayer(**_base(merged_into_player_id="P00002"))


def test_self_reference_rejected():
    with pytest.raises(ValidationError):
        MufcPlayer(**_base(player_record_status="merged",
                           merged_into_player_id="P00001",
                           identity_verification_status="verified",
                           identity_notes="note"))


def test_merged_valid_row():
    player = MufcPlayer(**_base(player_record_status="merged",
                                merged_into_player_id="P00002",
                                identity_verification_status="verified",
                                identity_notes="redirect"))
    assert player.merged_into_player_id == "P00002"


@pytest.mark.parametrize(("record", "verification"), [
    ("excluded", "unverified"),
    ("merged", "verified"),
    ("candidate", "pending_review"),
])
def test_identity_notes_required(record, verification):
    data = _base(player_record_status=record, identity_verification_status=verification)
    if record == "merged":
        data["merged_into_player_id"] = "P00002"
    with pytest.raises(ValidationError):
        MufcPlayer(**data)


def test_blank_identity_notes_treated_as_missing():
    with pytest.raises(ValidationError):
        MufcPlayer(**_base(player_record_status="excluded",
                           identity_verification_status="unverified",
                           identity_notes="   "))


# ---------------------------------------------------------------------------
# Ordering rules (rows 177-180, 687)
# ---------------------------------------------------------------------------

def test_debut_after_last_rejected():
    with pytest.raises(ValidationError):
        MufcPlayer(**_base(mufc_debut_date="1901-01", mufc_debut_date_status="observed",
                           mufc_last_appearance_date="1900-12",
                           mufc_last_appearance_date_status="observed"))


def test_equal_at_shared_precision_passes():
    player = MufcPlayer(**_base(mufc_debut_date="1897", mufc_debut_date_status="observed",
                                mufc_last_appearance_date="1897",
                                mufc_last_appearance_date_status="observed"))
    assert player.mufc_debut_date == "1897"


def test_mixed_precision_lenient_pass():
    # Only shared components are compared; the extra component on the debut
    # date cannot be verified — accepted by documented implementation choice.
    MufcPlayer(**_base(mufc_debut_date="1897-06", mufc_debut_date_status="observed",
                       mufc_last_appearance_date="1897",
                       mufc_last_appearance_date_status="observed"))


def test_year_ordering_rejects():
    with pytest.raises(ValidationError):
        MufcPlayer(**_base(mufc_debut_date="1897", mufc_debut_date_status="observed",
                           mufc_last_appearance_date="1896-12",
                           mufc_last_appearance_date_status="observed"))


def test_first_season_after_last_rejected():
    with pytest.raises(ValidationError):
        MufcPlayer(**_base(mufc_first_season="1901-02", mufc_first_season_status="observed",
                           mufc_last_season="1899-00", mufc_last_season_status="observed"))


def test_same_season_passes():
    MufcPlayer(**_base(mufc_first_season="1894-95", mufc_first_season_status="observed",
                       mufc_last_season="1894-95", mufc_last_season_status="observed"))


def test_academy_start_after_end_rejected():
    with pytest.raises(ValidationError):
        MufcPlayer(**_base(academy_start_date="1897-06", academy_start_date_status="observed",
                           academy_end_date="1897-05", academy_end_date_status="observed"))


def test_academy_order_passes():
    MufcPlayer(**_base(academy_start_date="1895", academy_start_date_status="observed",
                       academy_end_date="1897-06", academy_end_date_status="observed"))


@pytest.mark.parametrize(("first_field", "second_field"), [
    ("mufc_debut_date", "mufc_last_appearance_date"),
    ("academy_start_date", "academy_end_date"),
])
@pytest.mark.parametrize(("first", "second", "ok"), [
    # Earlier year must win even when the later date's month/day are smaller.
    ("1890-12-05", "1891-01-10", True),
    ("1891-01-10", "1890-12-05", False),
    ("1890", "1891-03", True),
    ("1891", "1890-12", False),
    ("1891", "1891", True),
    ("1891-05", "1891-05-20", True),
    # Equal at shared precision: the extra day on the first date cannot be checked.
    ("1891-05-20", "1891-05", True),
    # Later month must win even when its day is smaller.
    ("1891-06", "1891-05-20", False),
])
def test_partial_date_ordering_lexicographic(first_field, second_field, first, second, ok):
    data = _base(**{first_field: first, f"{first_field}_status": "observed",
                    second_field: second, f"{second_field}_status": "observed"})
    if ok:
        MufcPlayer(**data)
    else:
        with pytest.raises(ValidationError):
            MufcPlayer(**data)


# ---------------------------------------------------------------------------
# P-1b-3 record x verification matrix (rows 193-200)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(("record", "verification", "ok"), [
    ("candidate", "unverified", True),
    ("candidate", "pending_review", True),
    ("candidate", "verified", True),
    ("confirmed", "unverified", True),
    ("confirmed", "pending_review", False),
    ("confirmed", "verified", True),
    # Dash cells are accepted (reported as ambiguous in the completion report).
    ("merged", "unverified", True),
    ("merged", "pending_review", True),
    ("merged", "verified", True),
    ("excluded", "unverified", True),
    ("excluded", "pending_review", True),
    ("excluded", "verified", False),
])
def test_record_verification_matrix(record, verification, ok):
    data = _base(player_record_status=record, identity_verification_status=verification)
    if record == "merged":
        data["merged_into_player_id"] = "P00002"
    if record in ("merged", "excluded") or verification == "pending_review":
        data["identity_notes"] = "fixture note"
    if ok:
        player = MufcPlayer(**data)
        assert player.player_record_status.value == record
    else:
        with pytest.raises(ValidationError):
            MufcPlayer(**data)


# ---------------------------------------------------------------------------
# P-1b-5 / P-1b-7 position_group_mismatch flag (never an error)
# ---------------------------------------------------------------------------

def _position_row(position, group, first_season=None):
    data = _base(primary_position=position, primary_position_status="observed",
                 position_group=group, position_group_status="observed")
    if first_season is not None:
        data["mufc_first_season"] = first_season
        data["mufc_first_season_status"] = "observed"
    return MufcPlayer(**data)


def test_mismatch_flag_mapping():
    assert _position_row("full_back", "defender").position_group_mismatch() is False
    assert _position_row("full_back", "midfielder").position_group_mismatch() is True
    assert _position_row("winger", "forward").position_group_mismatch() is False
    assert _position_row("centre_forward", "forward").position_group_mismatch() is False


def test_mismatch_flag_centre_half_era_rule():
    # Midfielder through 1924-25; defender from 1925-26 (P-1b-7).
    assert _position_row("centre_half", "midfielder", "1924-25").position_group_mismatch() is False
    assert _position_row("centre_half", "defender", "1924-25").position_group_mismatch() is True
    assert _position_row("centre_half", "midfielder", "1925-26").position_group_mismatch() is True
    assert _position_row("centre_half", "defender", "1925-26").position_group_mismatch() is False


def test_mismatch_flag_inconclusive_returns_false():
    # No first season: era undetermined. Either side absent: nothing to compare.
    assert _position_row("centre_half", "forward").position_group_mismatch() is False
    player = MufcPlayer(**_base(position_group="forward", position_group_status="observed"))
    assert player.position_group_mismatch() is False


def test_death_fields_valid_and_ordered():
    p = MufcPlayer(**_base(date_of_birth="1900-01-01", date_of_birth_status="observed",
                           date_of_death="1975-05-25", date_of_death_status="observed", date_of_death_approximate=False,
                           place_of_death="Fixture Town", place_of_death_status="observed"))
    assert p.date_of_death == "1975-05-25"
    with pytest.raises(ValidationError, match="date_of_death"):
        MufcPlayer(**_base(date_of_birth="1900", date_of_birth_status="observed",
                           date_of_death="1899", date_of_death_status="observed"))


def test_living_player_death_not_applicable():
    p = MufcPlayer(**_base(date_of_death=None, date_of_death_status="not_applicable",
                           place_of_death=None, place_of_death_status="not_applicable"))
    assert p.date_of_death is None
    with pytest.raises(ValidationError):
        MufcPlayer(**_base(date_of_death="1999", date_of_death_status="not_applicable"))
