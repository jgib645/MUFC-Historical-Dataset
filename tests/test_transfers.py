"""Tests for the player movement, assist and wage models (DATA_DICTIONARY Part 12) and the published files."""

import csv
from pathlib import Path

import pytest
from pydantic import ValidationError

from src.schema.transfers import AssistObservation, PlayerTransfer, PlayerWage

PUB = Path(__file__).resolve().parents[1] / "data" / "published"


def _t(**kw):
    base = dict(transfer_id="TR00001", canonical_player_id="P00713", player_name="Eric Cantona",
                player_link_status="mufcinfo_player_page", spell_number="1", direction="in",
                movement_type="permanent_transfer", movement_date="1992-11-27", movement_date_precision="day",
                season_id="1992-93", counterparty_club="Leeds United", counterparty_opponent_id="OPP0100",
                loan_end_date="", fee_gbp="1200000", fee_status="reported", add_ons_gbp="", fee_note="",
                fee_source="mufcinfo", source="mufcinfo",
                source_url="https://www.mufcinfo.com/manupag/a-z_player_archive/a-z_player_archive_pages/cantona_eric.html",
                source_text="Transferred from: Leeds United, 27/11/1992, £1.2m", secondary_source="",
                secondary_source_url="", secondary_fee_text="", corroboration_status="primary_only",
                needs_review="false", review_note="")
    base.update(kw)
    return PlayerTransfer(**base)


def test_valid_transfer():
    assert _t().fee_gbp == 1200000


@pytest.mark.parametrize("kw", [
    dict(transfer_id="T00001"),
    dict(direction="out", movement_type="academy_trainee"),
    dict(movement_type="loan_out"),                               # loan out must be direction out
    dict(movement_date="1992-11", movement_date_precision="day"),
    dict(movement_date="1992-11-27", movement_date_precision="unknown"),
    dict(fee_gbp="", fee_status="reported"),
    dict(fee_gbp="100", fee_status="undisclosed"),
    dict(fee_gbp="5", fee_status="free"),
    dict(fee_gbp="1.2m"),
    dict(fee_source=""),
    dict(loan_end_date="1993-01-01"),                             # only loans have an end date
    dict(corroboration_status="corroborated"),                    # needs a secondary source
    dict(needs_review="true"),                                    # needs a note
    dict(player_link_status="not_in_players_table"),              # but has an id
    dict(source="wikipedia"),                                     # Wikipedia rows are not linked by a MUFCInfo page
])
def test_invalid_transfer(kw):
    with pytest.raises(ValidationError):
        _t(**kw)


def test_unlinked_wikipedia_row_is_allowed():
    r = _t(canonical_player_id="", player_name="Some Youngster", player_link_status="not_in_players_table",
           source="wikipedia", source_url="https://en.wikipedia.org/wiki/x", direction="out", movement_type="loan_out",
           loan_end_date="1996-01-01", fee_gbp="", fee_status="not_recorded", fee_source="",
           corroboration_status="secondary_only", spell_number="")
    assert r.canonical_player_id is None


def test_assist_and_wage_rules():
    a = dict(assist_observation_id="AO0001", canonical_player_id="P00500", player_name="x", observation_type="match",
             match_id="M01000", match_date="1971-09-25", season_id="1971-72", assists="2", assists_qualifier="exact",
             assisted_player_ids="P00001;P00002", assisted_player_names="A;B", source="mufcinfo", source_url="u",
             source_quote="q", link_note="")
    AssistObservation(**a)
    for bad in (dict(match_id=""), dict(assists="0"), dict(assisted_player_ids="P00001")):
        with pytest.raises(ValidationError):
            AssistObservation(**{**a, **bad})
    w = dict(wage_record_id="WG0001", canonical_player_id="P00895", player_name="x", wage_gbp_per_week="20000",
             wage_context="contract_extension", amount_status="reported", effective_date="2016-05-30",
             effective_date_precision="day", season_id="2015-16", source="wikipedia", source_url="u", source_quote="q")
    PlayerWage(**w)
    with pytest.raises(ValidationError):
        PlayerWage(**{**w, "effective_date": "2016"})


# ---- published files ----------------------------------------------------------------------
def _rows(name):
    path = PUB / name
    if not path.exists():
        pytest.skip(f"{name} not built")
    return list(csv.DictReader(open(path, encoding="utf-8")))


@pytest.mark.parametrize("name,model", [("mufc_player_transfers.csv", PlayerTransfer),
                                        ("mufc_assist_observations.csv", AssistObservation),
                                        ("mufc_player_wages.csv", PlayerWage)])
def test_published_rows_validate(name, model):
    for r in _rows(name):
        model(**r)


def test_published_keys_and_foreign_keys():
    players = {r["canonical_player_id"] for r in _rows("mufc_players.csv")}
    for name, key in (("mufc_player_transfers.csv", "transfer_id"), ("mufc_assist_observations.csv", "assist_observation_id"),
                      ("mufc_player_wages.csv", "wage_record_id")):
        rows = _rows(name)
        assert len({r[key] for r in rows}) == len(rows)
        assert {r["canonical_player_id"] for r in rows if r["canonical_player_id"]} <= players


def test_every_player_has_an_arrival():
    rows = _rows("mufc_player_transfers.csv")
    arrived = {r["canonical_player_id"] for r in rows if r["direction"] in ("in", "contract") and r["source"] == "mufcinfo"}
    players = {r["canonical_player_id"] for r in _rows("mufc_players.csv")}
    assert players == arrived
