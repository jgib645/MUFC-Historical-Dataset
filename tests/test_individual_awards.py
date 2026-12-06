"""Tests for the individual awards models (DATA_DICTIONARY Part 11) and the published files."""

import csv
from pathlib import Path

import pytest
from pydantic import ValidationError

from src.schema.individual_awards import AwardCoverage, AwardRecord, AwardType, PlayerOfTheMatch

PUB = Path(__file__).resolve().parents[1] / "data" / "published"


def _record(**kw):
    base = dict(award_record_id="AR00001", award_id="AW020", award_variant="", season_id="1988-89", season_id_status="observed",
                award_year="", award_month="", award_date="", match_id="", team_code="first_team", recipient_type="player",
                canonical_player_id="P00680", staff_id="", recipient_name="Mark Hughes", recipient_link_method="wiki_link",
                while_at_club="true", result="winner", placing_rank="", position_in_award="", stat_value="", stat_unit="",
                stat_value_status="not_applicable", club_text="Manchester United", source="wikipedia",
                source_url="https://en.wikipedia.org/wiki/PFA_Players%27_Player_of_the_Year", secondary_source="",
                secondary_source_url="", data_origin="raw_observation", verification_status="single_source",
                needs_review="false", review_reason="", notes="")
    base.update(kw)
    return AwardRecord(**base)


def test_valid_record():
    assert _record().canonical_player_id == "P00680"


@pytest.mark.parametrize("kw", [
    dict(award_record_id="A1"),
    dict(award_id="AW1"),
    dict(season_id="1988-1989"),
    dict(award_month="2008-13", season_id_status="calculated"),
    dict(match_id="X00001"),
    dict(staff_id="S00019"),                                  # player and staff both set
    dict(canonical_player_id="", needs_review="false"),       # unlinked first-team player must be flagged
    dict(stat_value_status="observed"),                             # observed stat without a value
    dict(stat_value="31", stat_unit="goals"),                 # value but status not_applicable
    dict(needs_review="true"),                                # no reason given
    dict(result="ranked"),                                    # ranked without a rank
    dict(award_month="2008-03", season_id_status="observed"),
    dict(needs_review="yes"),
])
def test_invalid_record(kw):
    with pytest.raises(ValidationError):
        _record(**kw)


def test_women_record_without_player_id_is_allowed():
    r = _record(team_code="women", canonical_player_id="", recipient_name="Mary Earps")
    assert r.canonical_player_id is None


def test_potm_rules():
    base = dict(potm_record_id="PM00001", match_id="M05041", match_date="2008-05-21", season_id="2007-08",
                competition_code="EUROPEAN_CUP", award_label="UEFA Man of the Match", awarded_by="UEFA",
                recipient_name="Edwin van der Sar", recipient_club="Manchester United", is_mufc_player="true",
                canonical_player_id="P00800", source="wikipedia", source_url="https://en.wikipedia.org/wiki/2008_UEFA_Champions_League_final",
                verification_status="single_source", needs_review="false", review_reason="")
    PlayerOfTheMatch(**base)
    with pytest.raises(ValidationError):
        PlayerOfTheMatch(**{**base, "is_mufc_player": "false"})
    with pytest.raises(ValidationError):
        PlayerOfTheMatch(**{**base, "canonical_player_id": ""})


def test_coverage_rules():
    AwardCoverage(award_id="AW001", season_id="1971-72", coverage_status="mufc_recipient", mufc_records=1, note="")
    with pytest.raises(ValidationError):
        AwardCoverage(award_id="AW001", season_id="1971-72", coverage_status="mufc_recipient", mufc_records=0, note="")
    with pytest.raises(ValidationError):
        AwardCoverage(award_id="AW001", season_id="1971-72", coverage_status="no_mufc_recipient", mufc_records=2, note="")


def test_award_type_gap_needs_note():
    base = dict(award_id="AW008", award_name="Goal of the Season", former_names="", awarding_body="Manchester United",
                award_level="club", award_category="goal_award", recipient_type="player", team_scope="first_team",
                award_period="season", first_awarded="", last_awarded="", records_placings="false", primary_source="",
                source_pages="", collection_status="not_collected", coverage_note="manutd.com only")
    AwardType(**base)
    with pytest.raises(ValidationError):
        AwardType(**{**base, "coverage_note": ""})
    with pytest.raises(ValidationError):
        AwardType(**{**base, "collection_status": "collected"})


# ---- published files ----------------------------------------------------------------------
FILES = [("mufc_award_types.csv", AwardType), ("mufc_individual_awards.csv", AwardRecord),
         ("mufc_player_of_the_match.csv", PlayerOfTheMatch), ("mufc_award_coverage.csv", AwardCoverage)]


def _rows(name):
    path = PUB / name
    if not path.exists():
        pytest.skip(f"{name} not built")
    return list(csv.DictReader(open(path, encoding="utf-8")))


@pytest.mark.parametrize("name,model", FILES)
def test_published_rows_validate(name, model):
    for r in _rows(name):
        model(**r)


def test_published_keys_and_foreign_keys():
    types = {r["award_id"] for r in _rows("mufc_award_types.csv")}
    awards = _rows("mufc_individual_awards.csv")
    assert len({r["award_record_id"] for r in awards}) == len(awards)
    assert {r["award_id"] for r in awards} <= types
    players = {r["canonical_player_id"] for r in _rows("mufc_players.csv")}
    assert {r["canonical_player_id"] for r in awards if r["canonical_player_id"]} <= players
    potm = _rows("mufc_player_of_the_match.csv")
    assert {r["canonical_player_id"] for r in potm if r["canonical_player_id"]} <= players
    cov = _rows("mufc_award_coverage.csv")
    assert len({(r["award_id"], r["season_id"]) for r in cov}) == len(cov)
    assert {r["award_id"] for r in cov} <= types


def test_busby_award_every_season_from_1971_72():
    seasons = {r["season_id"] for r in _rows("mufc_individual_awards.csv") if r["award_id"] == "AW001"}
    expected = {f"{y}-{(y + 1) % 100:02d}" for y in range(1971, 2026)}
    assert expected <= seasons
