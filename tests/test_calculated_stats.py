"""Integrity checks for the values filled by tools/calculated_stats/fill_calculated.py."""
import csv
import pathlib

import pytest

D = pathlib.Path(__file__).resolve().parents[1] / "data" / "published"
pytestmark = pytest.mark.skipif(not (D / "mufc_competition_stats.csv").exists(), reason="stats not built")


def load(name):
    with open(D / name, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def test_goalkeeper_fields_only_for_goalkeepers():
    gk = {p["canonical_player_id"] for p in load("mufc_players.csv") if p["position_group"] == "goalkeeper"}
    for r in load("mufc_competition_stats.csv"):
        for f in ("clean_sheets", "goals_conceded", "penalties_saved"):
            if r["canonical_player_id"] not in gk:
                assert r[f + "_status"] == "not_applicable" and r[f] == ""


def test_penalty_trio_consistent():
    for name in ("mufc_competition_stats.csv", "mufc_seasonal_stats.csv"):
        for r in load(name):
            if r["penalties_taken"]:
                scored = int(r["penalties_scored"] or 0)
                missed = int(r["penalties_missed"] or 0)
                assert int(r["penalties_taken"]) == scored + missed
                assert r["penalties_taken_precision"] == "at_least"


def test_clean_sheets_not_more_than_appearances():
    for r in load("mufc_seasonal_stats.csv"):
        if r["clean_sheets"]:
            assert int(r["clean_sheets"]) <= int(r["appearances"])
            assert int(r["winning_goals"] or 0) <= int(r["goals"] or 0)
