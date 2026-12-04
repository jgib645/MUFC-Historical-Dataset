"""Tests for ``src/schema/sources.py`` — the typed model for ``sources.csv``.

Authority: ``docs/DATA_DICTIONARY.md`` §3 (provenance fields) and dataset 10.
All fixture data is synthetic — invented source names, URLs and timestamps only.
"""

import pytest
from pydantic import ValidationError

from src.schema.sources import SourceObservation


def _base(**overrides):
    """A minimal valid observation row; tests override fields as needed."""
    data = {
        "observation_id": "O00001",
        "source": "Eldoria Registry",
        "source_url": "https://example.com/fixture/player-1",
        "retrieved_at": "2026-11-17T10:30:00Z",
        "data_origin": "raw_observation",
    }
    data.update(overrides)
    return data


# ---------------------------------------------------------------------------
# Field names and shape (dataset 10 + §3 column order)
# ---------------------------------------------------------------------------

def test_field_names_match_dictionary_order():
    expected = (
        "observation_id", "canonical_player_id", "target_dataset",
        "target_row_key", "source", "source_url", "source_player_id",
        "source_record_id", "retrieved_at", "source_last_checked",
        "data_origin", "verification_status", "confidence",
        "derivation_rule", "conflict_status",
    )
    assert tuple(SourceObservation.model_fields) == expected


def test_valid_minimal_row():
    row = SourceObservation(**_base())
    assert row.observation_id == "O00001"
    assert row.verification_status.value == "single_source"
    assert row.conflict_status.value == "none"
    assert row.canonical_player_id is None


# ---------------------------------------------------------------------------
# Required keys, extra keys, frozen model
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("missing", [
    "observation_id", "source", "source_url", "retrieved_at", "data_origin",
])
def test_required_field_omissions(missing):
    data = _base()
    del data[missing]
    with pytest.raises(ValidationError):
        SourceObservation(**data)


def test_unknown_field_rejected():
    with pytest.raises(ValidationError):
        SourceObservation(**_base(invented_column="x"))


def test_frozen_assignment_raises():
    row = SourceObservation(**_base())
    with pytest.raises(ValidationError):
        row.source = "Renamed"


# ---------------------------------------------------------------------------
# Identifiers and free text
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("bad", ["O123", "o00001", "P00001", ""])
def test_observation_id_format(bad):
    with pytest.raises(ValidationError):
        SourceObservation(**_base(observation_id=bad))


@pytest.mark.parametrize("good", ["O00001", "O123456"])
def test_observation_id_variants(good):
    assert SourceObservation(**_base(observation_id=good)).observation_id == good


@pytest.mark.parametrize(("raw", "expected"), [("P00002", "P00002"), ("", None), (None, None)])
def test_canonical_player_id_blank_to_none(raw, expected):
    assert SourceObservation(**_base(canonical_player_id=raw)).canonical_player_id == expected


@pytest.mark.parametrize("bad", ["P123", "N00001"])
def test_canonical_player_id_format(bad):
    with pytest.raises(ValidationError):
        SourceObservation(**_base(canonical_player_id=bad))


@pytest.mark.parametrize(("field", "blank"), [
    ("source", ""), ("source", "   "),
    ("source_url", ""), ("source_url", "   "),
])
def test_required_free_text_must_be_nonempty(field, blank):
    with pytest.raises(ValidationError):
        SourceObservation(**_base(**{field: blank}))


def test_optional_keys_blank_to_none():
    row = SourceObservation(**_base(target_dataset="  ", source_player_id="", source_record_id=None))
    assert row.target_dataset is None and row.source_player_id is None
    assert row.source_record_id is None


def test_free_text_keys_accepted_as_is():
    row = SourceObservation(
        **_base(target_dataset="mufc_players", target_row_key="P00001",
                source_url="provenance/fixture.xlsx + Sheet1"))
    assert row.target_dataset == "mufc_players"
    assert row.source_url == "provenance/fixture.xlsx + Sheet1"


# ---------------------------------------------------------------------------
# Timestamps (UTC-aware ISO 8601, original text stored)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("stamp", ["2026-11-17T10:30:00Z", "2026-11-17T10:30:00+00:00"])
def test_retrieved_at_utc_forms_accepted_and_stored_verbatim(stamp):
    row = SourceObservation(**_base(retrieved_at=stamp))
    assert row.retrieved_at == stamp


@pytest.mark.parametrize("bad", [
    "2026-11-17T10:30:00",        # naive — no offset
    "2026-11-17T10:30:00+02:00",  # nonzero offset
    "yesterday", "", None,
])
def test_retrieved_at_invalid(bad):
    with pytest.raises(ValidationError):
        SourceObservation(**_base(retrieved_at=bad))


@pytest.mark.parametrize(("last_checked", "ok"), [
    (None, True),
    ("2026-11-17T10:30:00Z", True),       # equal passes
    ("2026-11-18T09:00:00+00:00", True),  # later passes
    ("2026-11-17T09:00:00Z", False),      # earlier than retrieved_at
])
def test_source_last_checked_ordering(last_checked, ok):
    data = _base(source_last_checked=last_checked)
    if ok:
        row = SourceObservation(**data)
        assert row.source_last_checked == last_checked
    else:
        with pytest.raises(ValidationError):
            SourceObservation(**data)


@pytest.mark.parametrize("bad", ["2026-11-18T09:00:00", "2026-11-18T09:00:00+05:30"])
def test_source_last_checked_must_be_utc(bad):
    with pytest.raises(ValidationError):
        SourceObservation(**_base(source_last_checked=bad))


# ---------------------------------------------------------------------------
# Enum fields (data_origin, verification_status, confidence, conflict_status)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("token", ["raw_observation", "normalized", "reconciled"])
def test_data_origin_tokens(token):
    assert SourceObservation(**_base(data_origin=token)).data_origin.value == token


def test_data_origin_invalid_token_rejected():
    with pytest.raises(ValidationError):
        SourceObservation(**_base(data_origin="scraped"))


@pytest.mark.parametrize("token", ["single_source", "corroborated", "verified"])
def test_verification_status_tokens(token):
    assert SourceObservation(**_base(verification_status=token)).verification_status.value == token


def test_verification_status_invalid_token_rejected():
    with pytest.raises(ValidationError):
        SourceObservation(**_base(verification_status="proven"))


@pytest.mark.parametrize("token", ["low", "medium", "high"])
def test_confidence_tokens(token):
    assert SourceObservation(**_base(confidence=token)).confidence.value == token


def test_confidence_invalid_token_rejected():
    with pytest.raises(ValidationError):
        SourceObservation(**_base(confidence="certain"))


@pytest.mark.parametrize("token", ["none", "open", "resolved", "published_qualified"])
def test_conflict_status_tokens(token):
    assert SourceObservation(**_base(conflict_status=token)).conflict_status.value == token


def test_conflict_status_invalid_token_rejected():
    with pytest.raises(ValidationError):
        SourceObservation(**_base(conflict_status="settled"))


# ---------------------------------------------------------------------------
# derivation_rule conditional requiredness (row 101)
# ---------------------------------------------------------------------------

def test_derivation_rule_required_for_derived():
    row = SourceObservation(
        **_base(data_origin="derived", derivation_rule="sum of per-season appearances"))
    assert row.derivation_rule == "sum of per-season appearances"


def test_derivation_rule_missing_for_derived_rejected():
    with pytest.raises(ValidationError):
        SourceObservation(**_base(data_origin="derived"))


@pytest.mark.parametrize("origin", ["raw_observation", "normalized", "reconciled"])
def test_derivation_rule_blank_only_outside_derived(origin):
    with pytest.raises(ValidationError):
        SourceObservation(**_base(data_origin=origin, derivation_rule="rule text"))


def test_derivation_rule_blank_normalized_to_none():
    row = SourceObservation(**_base(derivation_rule="  "))
    assert row.derivation_rule is None
