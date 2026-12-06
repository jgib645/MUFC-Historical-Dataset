"""Tests for ``tools/supplementary_matches/build_supplement.py`` helpers and the published competitions list.

Fixture data is synthetic, not sourced records.
"""
import csv
import importlib.util
import pathlib

import pytest

from src.schema.competitions import Competition

ROOT = pathlib.Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("build_supplement", ROOT / "tools/supplementary_matches/build_supplement.py")
bs = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bs)


def test_season_of_uses_july_boundary():
    assert bs.season_of("1971-07-31") == "1971-72"
    assert bs.season_of("1973-05-02") == "1972-73"
    assert bs.season_of("1999-12-31") == "1999-00"


def test_scorer_text_merges_repeat_scorers_and_skips_none():
    entries = [["Fixture Player", ["10'"]], ["Other Player", []], ["Fixture Player", ["56'"]]]
    assert bs.scorer_text(entries) == "Fixture Player 10', 56', Other Player"
    assert bs.scorer_text([["None recorded.", []]]) == ""


def test_wiki_rows_reads_section_table(tmp_path):
    page = tmp_path / "1970.html"
    page.write_text('<h2 id="Fixture_Cup">Fixture Cup</h2><table><tr><th>Date</th><th>Round</th><th>Opponents</th></tr>'
                    '<tr><td>1 August 1970</td><td>Round 1</td><td>Fixture Town</td></tr></table><h2 id="Next">x</h2>',
                    encoding="utf-8")
    rows = bs.wiki_rows(str(page), "Fixture_Cup")
    assert rows == [{"Date": "1 August 1970", "Round": "Round 1", "Opponents": "Fixture Town", "iso": "1970-08-01"}]
    assert bs.wiki_rows(str(page), "Missing") == []


PUB = ROOT / "data/published/competitions.csv"


@pytest.mark.skipif(not PUB.exists(), reason="competitions.csv not built")
def test_published_competitions_validate_and_include_minor_cups():
    with open(PUB, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        Competition(**{k: (v or None) for k, v in r.items()})
    by = {r["competition_code"]: r for r in rows}
    assert by["ANGLO_ITALIAN_CUP"]["competition_scope"] == "european"
    assert by["WATNEY_CUP"]["competition_category"] == "preseason_trophy"
    for code in ("FOOTBALL_LEAGUE_SUPER_CUP", "CENTENARY_TROPHY", "LANCASHIRE_CUP"):
        assert by[code]["competition_scope"] == "domestic"
