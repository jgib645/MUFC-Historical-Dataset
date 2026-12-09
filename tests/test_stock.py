"""Checks on the share, market value and dividend tables (Part 15, tools/stock/build.py)."""

import csv
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PUB = ROOT / "data" / "published"
TABLES = ["mufc_share_listings", "mufc_share_capital", "mufc_share_prices", "mufc_market_value",
          "mufc_dividends", "mufc_share_transactions", "mufc_owner_payouts", "mufc_fiscal_year_equity"]


def rows(name):
    with open(PUB / f"{name}.csv", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def test_rebuild_is_identical(tmp_path):
    import importlib.util
    import shutil
    import sys
    sys.path.insert(0, str(ROOT / "tools" / "stock"))
    spec = importlib.util.spec_from_file_location("stock_build", ROOT / "tools" / "stock" / "build.py")
    build = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(build)
    shutil.copyfile(PUB / "mufc_club_finances.csv", tmp_path / "mufc_club_finances.csv")
    build.build(tmp_path)
    for t in TABLES:
        assert (tmp_path / f"{t}.csv").read_bytes() == (PUB / f"{t}.csv").read_bytes(), t


@pytest.mark.parametrize("table", TABLES)
def test_every_row_is_sourced(table):
    for r in rows(table):
        if table != "mufc_fiscal_year_equity":
            assert r["source_url"].startswith("https://"), r


def test_usd_rows_carry_fx_and_gbp():
    for r in rows("mufc_share_prices"):
        if r["local_currency"] == "USD":
            assert r["fx_usd_per_gbp"] and r["price_gbp"] and r["fx_source"].startswith("FRED")
            assert abs(float(r["price_local"]) / float(r["fx_usd_per_gbp"]) - float(r["price_gbp"])) < 1e-3
    for r in rows("mufc_owner_payouts"):
        assert r["amount_gbp"], r
        if r["amount_usd"]:
            assert r["fx_usd_per_gbp"] and r["amount_gbp_status"] == "calculated"


def test_listing_eras_are_contiguous():
    ls = rows("mufc_share_listings")
    assert [r["listing_id"] for r in ls] == ["SL01", "SL02", "SL03"]
    assert ls[0]["end_date"] == ls[1]["start_date"] == "2005-06-22"
    assert ls[1]["end_date"] == ls[2]["start_date"] == "2012-08-10"
    assert ls[2]["ticker"] == "MANU"


def test_voting_split_matches_ten_votes_per_class_b_share():
    by_date = {}
    for r in rows("mufc_share_capital"):
        by_date.setdefault((r["listing_id"], r["obs_date"]), {})[r["share_class"]] = r
    for (lid, d), classes in by_date.items():
        assert abs(sum(float(c["voting_share_pct"]) for c in classes.values()) - 100) < 1e-3
        assert abs(sum(float(c["equity_share_pct"]) for c in classes.values()) - 100) < 1e-3
    ipo = by_date[("SL03", "2012-08-10")]
    assert ipo["A"]["shares_outstanding"] == "39685700" and ipo["B"]["shares_outstanding"] == "124000000"
    assert abs(float(ipo["B"]["voting_share_pct"]) - 96.9) < 0.05  # prospectus: 96.9% of votes


def test_lse_dividend_totals_match_shares_in_issue():
    shares = {r["obs_date"][:4]: int(r["shares_outstanding"]) for r in rows("mufc_share_capital")
              if r["listing_id"] == "SL01"}
    for r in rows("mufc_dividends"):
        if r["listing_id"] == "SL01" and float(r["per_share_amount"]) > 0:
            n = shares[r["period_end_date"][:4]]
            implied = float(r["per_share_amount"]) * n
            assert abs(implied - int(r["total_gbp"])) / int(r["total_gbp"]) < 0.03, r


def test_ratcliffe_figures_reconcile():
    t = {(r["txn_date"], r["txn_type"]): r for r in rows("mufc_share_transactions")}
    tender = int(t[("2024-02-20", "tender_offer")]["shares"])
    bought_b = int(t[("2024-02-20", "purchase_from_owner")]["shares"])
    assert tender * 33 + bought_b * 33 + 200_000_000 == 1_546_061_321


def test_fiscal_panel_covers_every_year_once():
    panel = rows("mufc_fiscal_year_equity")
    assert [r["fiscal_year_id"] for r in panel] == [f"FY{y}" for y in range(1991, 2027)]
    unlisted = [r for r in panel if r["listing_status"] == "unlisted"]
    assert [r["fiscal_year_id"] for r in unlisted] == [f"FY{y}" for y in range(2006, 2013)]
    assert all(not r["year_end_price_gbp"] for r in unlisted)


def test_unknown_is_not_zero():
    for r in rows("mufc_fiscal_year_equity"):
        if not r["year_end_market_value_gbp"]:
            assert r["year_end_market_value_status"] == "unknown"


def _fetch_module():
    import importlib.util
    spec = importlib.util.spec_from_file_location("stock_fetch", ROOT / "tools" / "stock" / "fetch_daily.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_output_folder_is_gitignored():
    assert "data/local/" in (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()


@pytest.mark.parametrize("source", ["tiingo", "twelvedata", "csv"])
def test_fetch_daily_builds_local_series(tmp_path, monkeypatch, source):
    mod = _fetch_module()
    monkeypatch.setattr(mod, "LOCAL", tmp_path)
    if source == "tiingo":
        monkeypatch.setattr(mod, "_get_json", lambda url: [
            {"date": "2021-03-10T00:00:00.000Z", "close": 19.94, "adjClose": 19.5, "volume": 100},
            {"date": "2021-03-11T00:00:00.000Z", "close": 19.50, "adjClose": 19.1, "volume": 200}])
    elif source == "twelvedata":
        monkeypatch.setattr(mod, "_get_json", lambda url: {"status": "ok", "values": [
            {"datetime": "2021-03-10", "close": "19.94", "volume": "100"},
            {"datetime": "2021-03-11", "close": "19.50", "volume": "200"}]})
    prices = tmp_path / "p.csv"
    prices.write_text("Date,Close,Volume\n2021-03-10,19.94,100\n2021-03-11,19.50,200\n", encoding="utf-8")
    fx = tmp_path / "fx.csv"
    fx.write_text("observation_date,DEXUSUK\n2021-03-10,1.3899\n2021-03-11,1.3980\n", encoding="utf-8")
    out = tmp_path / "daily.csv"
    argv = ["fetch_daily.py", "--source", source, "--fx", str(fx), "--out", str(out), "--api-key", "x"]
    if source == "csv":
        argv += ["--prices", str(prices)]
    monkeypatch.setattr("sys.argv", argv)
    mod.main()
    with open(out, encoding="utf-8", newline="") as f:
        got = list(csv.DictReader(f))
    assert [r["date"] for r in got] == ["2021-03-10", "2021-03-11"]
    assert got[0]["shares_outstanding"] == "162939193"
    assert abs(float(got[0]["close_gbp"]) - 19.94 / 1.3899) < 1e-3
    assert got[1]["match_on_day"] == "true"  # Europa League tie on 11 Mar 2021
