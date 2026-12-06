"""Checks on the goal-assist tables built by tools/assists/build_assists.py."""

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PUB = ROOT / "data" / "published"
TOOL = ROOT / "tools" / "assists"

STATUSES = {"assisted", "unassisted_direct_free_kick", "unassisted_direct_corner", "unassisted_penalty"}
EVIDENCE = {"reported", "inferred_from_description", "deduced_from_count", "by_definition"}


def _rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def test_claims_have_sources_and_quotes():
    for c in _rows(TOOL / "assist_claims.csv"):
        assert c["source_url"].startswith(("https://www.mufcinfo.com/", "https://en.wikipedia.org/wiki/")), c["claim_id"]
        assert c["source_quote"].strip(), c["claim_id"]
        assert c["evidence_status"] in EVIDENCE - {"by_definition"}, c["claim_id"]
        assert c["goal_assist_status"] in STATUSES - {"unassisted_penalty"}, c["claim_id"]
        if c["goal_assist_status"] == "assisted":
            assert c["assister_name"], c["claim_id"]
        else:
            assert not c["assister_name"], c["claim_id"]


def test_goal_assist_rows():
    rows = _rows(PUB / "mufc_goal_assists.csv")
    ids = [r["goal_assist_id"] for r in rows]
    assert len(ids) == len(set(ids))
    goals = set()
    for r in rows:
        assert r["goal_assist_status"] in STATUSES
        assert r["evidence_status"] in EVIDENCE
        assert r["source_urls"]
        if r["goal_assist_status"] == "assisted":
            assert r["assister_name"] and int(r["assist_count"]) >= 1
            assert r["assister_player_id"] != r["scorer_player_id"] or not r["scorer_player_id"]
        else:
            assert not r["assister_player_id"] and not r["assister_name"]
        if r["goal_assist_status"] == "unassisted_penalty":
            assert r["evidence_status"] == "by_definition"
        if r["goal_link_status"] == "match_level_count":
            assert not r["goal_list_position"] and not r["scorer_name"]
        if r["goal_list_position"]:
            key = (r["match_id"], r["goal_list_position"])
            assert key not in goals, f"goal described twice: {key}"
            goals.add(key)


def test_known_assists():
    rows = {(r["match_date"], r["scorer_name"], r["assister_name"]) for r in _rows(PUB / "mufc_goal_assists.csv")}
    assert ("1999-05-26", "Ole-Gunnar Solskjær", "Teddy Sheringham") in rows
    assert ("1968-05-29", "Bobby Charlton", "David Sadler") in rows
    assert ("1968-05-29", "George Best", "Brian Kidd") in rows


def test_report_has_no_problems():
    rep = json.loads((PUB / "assists_build_report.json").read_text(encoding="utf-8"))
    assert rep["problems"] == []
    assert rep["disputed"] == 0


def test_reported_totals():
    for t in _rows(PUB / "mufc_assist_totals_reported.csv"):
        assert t["canonical_player_id"].startswith("P"), t["claim_id"]
        assert int(t["assists"]) > 0
        assert t["assists_precision"] in {"exact", "at_least"}


def test_coverage_never_exceeds_goals():
    for s in _rows(PUB / "mufc_assist_coverage.csv"):
        assert int(s["goals_with_assist_information"]) <= int(s["united_goals"]), s["season_id"]
