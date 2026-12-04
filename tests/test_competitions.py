"""Tests for ``src/schema/competitions.py`` — the typed model for
``competitions.csv``.

Authority: ``docs/DATA_DICTIONARY.md`` Part 2a (rows 238–247) including the
scope cross-rule and row 246 ("a row without a known start is not yet
creatable"). All fixture data is synthetic — invented names, codes and seasons
only.
"""

import pytest
from pydantic import ValidationError

from src.schema.competitions import Competition


def _base(**overrides):
    """A minimal valid competition row; tests override fields as needed."""
    data = {
        "competition_code": "FIXTURE_CUP",
        "raw_competition_name": ["Fixture Cup"],
        "normalized_competition_name": "Fixture Cup",
        "competition_scope": "domestic",
        "participant_type": "club",
        "valid_from": "1900-01",
    }
    data.update(overrides)
    return data


# ---------------------------------------------------------------------------
# Field names and shape (dictionary rows 238–247 order)
# ---------------------------------------------------------------------------

def test_field_names_match_dictionary_order():
    expected = (
        "competition_code", "raw_competition_name",
        "normalized_competition_name",
        "competition_category", "competition_category_status",
        "competition_scope", "participant_type",
        "edition_title", "edition_title_status",
        "governing_body", "governing_body_status",
        "valid_from", "valid_to",
    )
    assert tuple(Competition.model_fields) == expected


def test_valid_minimal_row():
    row = Competition(**_base())
    assert row.competition_code == "FIXTURE_CUP"
    assert row.raw_competition_name == ["Fixture Cup"]
    assert row.competition_category is None
    assert row.edition_title is None
    assert row.governing_body is None
    assert row.valid_to is None


# ---------------------------------------------------------------------------
# Required keys, extra keys, frozen model
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("missing", [
    "competition_code", "raw_competition_name",
    "normalized_competition_name", "competition_scope",
    "participant_type", "valid_from",
])
def test_required_field_omissions(missing):
    data = _base()
    del data[missing]
    with pytest.raises(ValidationError):
        Competition(**data)


def test_unknown_field_rejected():
    with pytest.raises(ValidationError):
        Competition(**_base(invented_column="x"))


def test_frozen_assignment_raises():
    row = Competition(**_base())
    with pytest.raises(ValidationError):
        row.competition_code = "RENAMED"


# ---------------------------------------------------------------------------
# competition_code (row 238) and names (rows 239–240)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("bad", ["ab", "AB", "1ABC", "a_b_c", "", "A B"])
def test_competition_code_format(bad):
    with pytest.raises(ValidationError):
        Competition(**_base(competition_code=bad))


@pytest.mark.parametrize("good", ["FA_CUP", "A9_Z", "X" + "Y" * 39])
def test_competition_code_variants(good):
    assert Competition(**_base(competition_code=good)).competition_code == good


def test_raw_name_pipe_string_split():
    row = Competition(**_base(raw_competition_name="Fixture Cup|Second Fixture Cup"))
    assert row.raw_competition_name == ["Fixture Cup", "Second Fixture Cup"]


@pytest.mark.parametrize("raw", ["", None])
def test_raw_name_blank_or_null_rejected(raw):
    with pytest.raises(ValidationError):
        Competition(**_base(raw_competition_name=raw))


@pytest.mark.parametrize("raw", [
    "Fixture Cup||Second",   # empty item in the middle
    "|Fixture Cup",          # leading empty item
    ["", "Fixture Cup"],     # blank list item
])
def test_raw_name_empty_item_rejected(raw):
    with pytest.raises(ValidationError):
        Competition(**_base(raw_competition_name=raw))


@pytest.mark.parametrize("raw", [["A Cup", "A Cup"], "B Cup|B Cup"])
def test_raw_name_within_row_duplicate_rejected(raw):
    with pytest.raises(ValidationError):
        Competition(**_base(raw_competition_name=raw))


@pytest.mark.parametrize("blank", ["", "   ", None])
def test_normalized_name_must_be_nonempty(blank):
    with pytest.raises(ValidationError):
        Competition(**_base(normalized_competition_name=blank))


# ---------------------------------------------------------------------------
# Value-state pairs: category / edition_title / governing_body
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("token", ["league", "cup", "preseason_trophy", "other"])
def test_category_tokens(token):
    row = Competition(**_base(competition_category=token,
                              competition_category_status="observed"))
    assert row.competition_category.value == token


def test_category_invalid_token_rejected():
    with pytest.raises(ValidationError):
        Competition(**_base(competition_category="championship",
                            competition_category_status="observed"))


@pytest.mark.parametrize("field", [
    "competition_category", "edition_title", "governing_body",
])
def test_pair_value_without_status_rejected(field):
    value = "cup" if field == "competition_category" else "Fixture Cup 1900"
    with pytest.raises(ValidationError):
        Competition(**_base(**{field: value}))


@pytest.mark.parametrize(("field", "status_field"), [
    ("edition_title", "edition_title_status"),
    ("governing_body", "governing_body_status"),
])
def test_pair_blank_plus_unknown_passes(field, status_field):
    row = Competition(**_base(**{field: "", status_field: "unknown"}))
    assert getattr(row, field) is None


@pytest.mark.parametrize("status", ["observed", "calculated", "zero"])
def test_category_null_value_with_persistent_status_rejected(status):
    # observed/calculated require a present value; zero requires numeric zero.
    with pytest.raises(ValidationError):
        Competition(**_base(competition_category=None,
                            competition_category_status=status))


# ---------------------------------------------------------------------------
# Scope cross-rule (category x scope) and participant_type
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(("category", "scope", "ok"), [
    ("league", "domestic", True),
    ("league", "european", False),
    ("league", "international", False),
    ("cup", "domestic", True),
    ("cup", "european", True),
    ("cup", "international", True),
    ("preseason_trophy", "domestic", True),
    ("preseason_trophy", "european", True),
    ("preseason_trophy", "international", False),
    ("other", "domestic", True),
    # Absent category: permissive (accepted as-is).
    (None, "domestic", True),
])
def test_scope_cross_rule(category, scope, ok):
    data = _base(competition_scope=scope)
    if category is not None:
        data["competition_category"] = category
        data["competition_category_status"] = "observed"
    if ok:
        row = Competition(**data)
        assert row.competition_scope.value == scope
    else:
        with pytest.raises(ValidationError):
            Competition(**data)


@pytest.mark.parametrize("token", ["club", "national_team"])
def test_participant_type_tokens(token):
    assert Competition(**_base(participant_type=token)).participant_type.value == token


def test_participant_type_invalid_rejected():
    with pytest.raises(ValidationError):
        Competition(**_base(participant_type="individual"))


# ---------------------------------------------------------------------------
# valid_from / valid_to (rows 246–247)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("bad", ["", "   ", None, "1900", "1900-02", "abcd"])
def test_valid_from_rejected(bad):
    with pytest.raises(ValidationError):
        Competition(**_base(valid_from=bad))


def test_valid_from_accepted_and_stored():
    assert Competition(**_base(valid_from=" 1892-93 ")).valid_from == "1892-93"


@pytest.mark.parametrize(("from_s", "to_s"), [
    ("1892-93", "1892-93"),   # identical season passes
    ("1892-93", "1893-94"),   # next start year passes
    ("1892-93", "1905-06"),   # later start year
])
def test_valid_to_ordering_passes(from_s, to_s):
    row = Competition(**_base(valid_from=from_s, valid_to=to_s))
    assert row.valid_to == to_s


@pytest.mark.parametrize("bad", ["1890-91", "junk"])
def test_valid_to_rejected(bad):
    with pytest.raises(ValidationError):
        Competition(**_base(valid_to=bad))
