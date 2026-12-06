"""Checks on the research release in release/ (built by tools/release/build_release.py).

Uses only the CSV copies and the standard library, so it runs without pandas or pyarrow.
"""

import csv
import hashlib
import sys
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
RELEASE = ROOT / "release"
sys.path.insert(0, str(ROOT / "tools" / "release"))
from packages import OPTIONAL_TABLES, PACKAGES  # noqa: E402

pytestmark = pytest.mark.skipif(not (RELEASE / "manifest.csv").exists(), reason="release not built")


def rows(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


@pytest.fixture(scope="module")
def manifest():
    return rows(RELEASE / "manifest.csv")


@pytest.fixture(scope="module")
def model():
    return rows(RELEASE / "research" / "csv" / "match_model.csv")


def test_every_published_csv_is_in_the_release(manifest):
    released = {m["table"] for m in manifest}
    published = {p.stem for p in (ROOT / "data" / "published").glob("*.csv")}
    published |= {p.stem for p in (ROOT / "data" / "review").glob("*.csv")}
    assert published <= released
    listed = {t for spec in PACKAGES.values() for t in spec["tables"]}
    assert published == listed - (OPTIONAL_TABLES - published)


def test_package_csvs_are_identical_to_published(manifest):
    for m in manifest:
        if m["package"] == "research":
            continue
        src = ROOT / "data" / ("review" if m["package"] == "provenance" and
                               not (ROOT / "data" / "published" / f"{m['table']}.csv").exists()
                               else "published") / f"{m['table']}.csv"
        assert hashlib.sha256(src.read_bytes()).hexdigest() == m["csv_sha256"], m["table"]


def test_manifest_counts_match_files(manifest):
    for m in manifest:
        path = RELEASE / m["csv_path"]
        assert (RELEASE / m["parquet_path"]).exists()
        assert len(rows(path)) == int(m["rows"]), m["table"]


def test_primary_keys_unique(manifest):
    for m in manifest:
        if not m["primary_key"]:
            continue
        key = m["primary_key"].split(" + ")
        data = rows(RELEASE / m["csv_path"])
        assert len({tuple(r[k] for k in key) for r in data}) == len(data), m["table"]


def test_sqlite_archive_present():
    assert (RELEASE / "mufc_dataset.sqlite.gz").stat().st_size > 1_000_000


def test_match_model_one_row_per_match(model):
    matches = rows(ROOT / "data" / "published" / "mufc_matches.csv")
    assert sorted(r["match_id"] for r in model) == sorted(r["match_id"] for r in matches)


LEAKY = {"mufc_goals", "opponent_goals", "result", "attendance", "mufc_scorers", "opponent_scorers",
         "match_note", "decided_by", "shootout_mufc", "shootout_opponent", "needs_review",
         "review_reason", "minutes", "goals"}


def test_match_model_has_no_post_match_columns(model):
    cols = set(model[0])
    assert not cols & LEAKY
    # Outcomes appear only under the target_ prefix.
    assert {c for c in cols if c.startswith("target_")} >= {"target_result", "target_mufc_goals"}


def test_form_uses_only_earlier_official_matches(model):
    """Recompute last-5 form for a sample of rows from the match register."""
    matches = rows(ROOT / "data" / "published" / "mufc_matches.csv")
    official = sorted(
        (r["match_date"], r["match_id"], r["result"]) for r in matches
        if r["counts_as_competitive"] == "true" and r["match_status"] == "played" and r["result"]
        and len(r["match_date"]) == 10)
    by_id = {r["match_id"]: r for r in model}
    for r in model[::97]:
        if len(r["match_date"]) != 10:
            continue
        d = date.fromisoformat(r["match_date"])
        earlier = [res for md, _, res in official if date.fromisoformat(md) < d][-5:]
        assert int(by_id[r["match_id"]]["form5_matches"]) == len(earlier)
        if earlier:
            assert int(by_id[r["match_id"]]["form5_wins"]) == earlier.count("win")


def test_first_match_has_no_history(model):
    first = min(model, key=lambda r: (r["match_date"] if len(r["match_date"]) == 10 else "9999", r["match_id"]))
    assert first["form5_matches"] == "0"
    assert first["days_since_last_match"] == ""


def test_edges_are_ordered_and_consistent():
    edges = rows(RELEASE / "research" / "csv" / "player_coappearance_edges.csv")
    assert edges
    for e in edges[::50]:
        assert e["player_id_a"] < e["player_id_b"]
        assert int(e["both_started"]) <= int(e["matches_together"])
        assert int(e["official_matches_together"]) <= int(e["matches_together"])
    players = {r["canonical_player_id"] for r in rows(ROOT / "data" / "published" / "mufc_players.csv")}
    pm = rows(RELEASE / "research" / "csv" / "player_manager_edges.csv")
    assert {r["canonical_player_id"] for r in pm} <= players
