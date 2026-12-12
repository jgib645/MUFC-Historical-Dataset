"""Build the share, market value and dividend tables (Part 15) from curated.py.

    python tools/stock/build.py [out_dir]          # default: data/published

Writes eight CSVs plus stock_build_report.json and copies README_STOCK.md. The
fiscal-year panel reads data/published/mufc_club_finances.csv for debt, so run
this after the Part 7 build and before tools/release/build_release.py.
"""

from __future__ import annotations

import csv
import json
import shutil
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import curated as C  # noqa: E402

RETRIEVED = "2026-12-06"
FX_SOURCE = "FRED DEXUSUK (Federal Reserve H.10 noon buying rate, USD per GBP)"


def fmt(v):
    if v is None:
        return ""
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, float):
        if v == int(v) and abs(v) >= 1000:
            return str(int(v))
        return f"{v:.6f}".rstrip("0").rstrip(".")
    return str(v)


def write(path: Path, header: list[str], rows: list[dict]) -> None:
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        for r in rows:
            w.writerow([fmt(r.get(h)) for h in header])


def to_gbp(amount, currency, fx_date):
    """Return (gbp, fx_rate, fx_source, status)."""
    if amount is None:
        return None, None, "", "unknown"
    if currency in ("GBP", ""):
        return amount, None, "", "observed"
    rate = C.FX.get(fx_date)
    if rate is None:
        return None, None, "", "unknown"
    return round(amount / rate, 4), rate, FX_SOURCE, "calculated"


def build(out: Path) -> dict:
    out.mkdir(parents=True, exist_ok=True)

    # ---------------------------------------------------------- listings
    listings = []
    for (lid, ent, reg, exch, tick, classes, cur, start, prec, end, reason, note, src) in C.LISTINGS:
        listings.append(dict(
            listing_id=lid, listed_entity=ent, entity_register_id=reg, exchange=exch, ticker=tick,
            share_classes=classes, quote_currency=cur, start_date=start, start_date_precision=prec,
            end_date=end, end_date_status="observed" if end else "not_applicable", end_reason=reason,
            listing_note=note, source_url=src, retrieved_at=RETRIEVED))
    write(out / "mufc_share_listings.csv", list(listings[0]), listings)

    # ---------------------------------------------------------- share capital
    by_date = defaultdict(dict)
    for (d, lid, cls, n, basis, rev, note, src) in C.SHARE_CAPITAL:
        by_date[(lid, d)][cls] = n
    capital = []
    for (d, lid, cls, n, basis, rev, note, src) in sorted(C.SHARE_CAPITAL, key=lambda r: (r[0], r[2])):
        classes = by_date[(lid, d)]
        total = sum(classes.values())
        votes = {c: k * C.VOTES_PER_SHARE[c] for c, k in classes.items()}
        capital.append(dict(
            share_capital_id=f"{lid}-{d}-{cls}", obs_date=d, listing_id=lid, share_class=cls,
            shares_outstanding=n, shares_outstanding_status="observed", votes_per_share=C.VOTES_PER_SHARE[cls],
            total_shares_all_classes=total,
            equity_share_pct=round(100 * n / total, 4),
            voting_share_pct=round(100 * votes[cls] / sum(votes.values()), 4),
            count_basis=basis, needs_review=rev, capital_note=note, source_url=src, retrieved_at=RETRIEVED))
    write(out / "mufc_share_capital.csv", list(capital[0]), capital)
    totals = {k: sum(v.values()) for k, v in by_date.items()}

    def shares_at(lid, d):
        """Total shares on the latest observation on or before d (else the first after)."""
        dates = sorted(k[1] for k in totals if k[0] == lid)
        prior = [x for x in dates if x <= d]
        use = prior[-1] if prior else (dates[0] if dates else None)
        return (totals[(lid, use)], use) if use else (None, "")

    # ---------------------------------------------------------- prices
    prices = []
    for i, (d, start, lid, cls, ptype, price, cur, factor, note, src) in enumerate(C.PRICES, 1):
        gbp, rate, fxsrc, status = to_gbp(price, cur, d)
        prices.append(dict(
            price_obs_id=f"PX{i:04d}", obs_date=d, period_start=start, listing_id=lid, share_class=cls,
            price_type=ptype, price_local=price, local_currency=cur, fx_usd_per_gbp=rate, fx_source=fxsrc,
            price_gbp=gbp, price_gbp_status=status, split_factor=factor,
            price_gbp_split_adjusted=round(gbp / factor, 6) if gbp is not None else None,
            price_note=note, source_url=src, retrieved_at=RETRIEVED))
    write(out / "mufc_share_prices.csv", list(prices[0]), prices)

    # ---------------------------------------------------------- market value
    valued_types = {"year_end_price", "close", "last_reported_sale", "market_price_on_date",
                    "takeover_offer_price", "tender_offer_price", "flotation_offer_price",
                    "ipo_offer_price", "placing_price"}
    mv = []
    for p in prices:
        if p["price_type"] not in valued_types or p["price_gbp"] is None:
            continue
        n, asof = shares_at(p["listing_id"], p["obs_date"])
        if n is None:
            continue
        mv.append(dict(
            obs_date=p["obs_date"], obs_date_precision="day", listing_id=p["listing_id"],
            value_type="price_x_shares", price_basis=p["price_type"], price_obs_id=p["price_obs_id"],
            shares_used=n, shares_as_of=asof,
            market_value_gbp=round(p["price_gbp"] * n), market_value_gbp_status="calculated",
            market_value_usd=round(p["price_local"] * n) if p["local_currency"] == "USD" else None,
            fx_usd_per_gbp=p["fx_usd_per_gbp"],
            value_note=("All share classes valued at the Class A price" if p["listing_id"] == "SL03" else "")
            + ("" if asof == p["obs_date"] else f"{'; ' if p['listing_id'] == 'SL03' else ''}"
               f"Shares as of {asof}"),
            needs_review=False, source_url=p["source_url"]))
    for (d, prec, lid, gbp, usd, vtype, note, src) in C.REPORTED_VALUES:
        rate = C.FX.get(d)
        gbp_val = gbp if gbp is not None else (round(usd / rate) if (usd and rate) else None)
        mv.append(dict(
            obs_date=d, obs_date_precision=prec, listing_id=lid, value_type=vtype, price_basis="",
            price_obs_id="", shares_used=None, shares_as_of="", market_value_gbp=gbp_val,
            market_value_gbp_status="observed" if gbp is not None else "calculated",
            market_value_usd=usd, fx_usd_per_gbp=rate if gbp is None else None, value_note=note,
            needs_review=vtype == "flotation_valuation", source_url=src))
    mv.sort(key=lambda r: (r["obs_date"], r["value_type"]))
    for i, r in enumerate(mv, 1):
        r["market_value_id"] = f"MV{i:04d}"
        r["retrieved_at"] = RETRIEVED
    mv_header = ["market_value_id", "obs_date", "obs_date_precision", "listing_id", "value_type",
                 "price_basis", "price_obs_id", "shares_used", "shares_as_of", "market_value_gbp",
                 "market_value_gbp_status", "market_value_usd", "fx_usd_per_gbp", "value_note",
                 "needs_review", "source_url", "retrieved_at"]
    write(out / "mufc_market_value.csv", mv_header, mv)

    # ---------------------------------------------------------- dividends
    divs = []
    for i, (fy, end, lid, ent, kind, ps, cur, ps_gbp_rep, factor, total, basis, pay, note, src) in \
            enumerate(C.DIVIDENDS, 1):
        if cur == "GBP":
            ps_gbp, ps_status = ps, "observed"
        elif ps == 0:
            ps_gbp, ps_status = 0.0, "observed"
        else:
            ps_gbp, ps_status = ps_gbp_rep, "observed_issuer_conversion"
        divs.append(dict(
            dividend_id=f"DV{i:04d}", fiscal_year_id=fy, period_end_date=end, listing_id=lid,
            paying_entity=ent, dividend_type=kind, per_share_amount=ps, per_share_currency=cur,
            per_share_gbp=ps_gbp, per_share_gbp_status=ps_status, split_factor=factor,
            per_share_gbp_split_adjusted=round(ps_gbp / factor, 6) if ps_gbp is not None else None,
            total_gbp=total, total_gbp_status="observed", total_basis=basis, payment_date=pay,
            dividend_note=note, source_url=src, retrieved_at=RETRIEVED))
    write(out / "mufc_dividends.csv", list(divs[0]), divs)

    # ---------------------------------------------------------- share transactions
    txns = []
    for i, (d, prec, lid, ttype, cls, n, price, cur, val, vcur, buyer, seller, owner, note, src) in \
            enumerate(sorted(C.TRANSACTIONS, key=lambda r: r[0]), 1):
        price_gbp, rate, fxsrc, pstatus = to_gbp(price, cur, d)
        val_gbp, vrate, vfxsrc, vstatus = to_gbp(val, vcur, d)
        if val is None and price is not None and n is not None:
            val_gbp = round(price_gbp * n) if price_gbp is not None else None
            vstatus = "calculated" if val_gbp is not None else "unknown"
        txns.append(dict(
            share_txn_id=f"ST{i:04d}", txn_date=d, txn_date_precision=prec, listing_id=lid,
            txn_type=ttype, share_class=cls, shares=n, price_local=price, local_currency=cur,
            price_gbp=price_gbp, value_reported=val, value_reported_currency=vcur,
            value_gbp=round(val_gbp) if val_gbp is not None else None, value_gbp_status=vstatus,
            fx_usd_per_gbp=rate or vrate, fx_source=fxsrc or vfxsrc, buyer=buyer, seller=seller,
            owner_id=owner, txn_note=note, source_url=src, retrieved_at=RETRIEVED))
    write(out / "mufc_share_transactions.csv", list(txns[0]), txns)

    # ---------------------------------------------------------- owner payouts
    payouts = []
    for (d, prec, fy, owner, rec, payer, ptype, direction, gbp, usd, fxd, rev, note, src) in C.PAYOUTS:
        if gbp is None:
            gbp, rate, fxsrc, status = to_gbp(usd, "USD", fxd)
            gbp = round(gbp) if gbp is not None else None
        else:
            rate, fxsrc, status = None, "", "observed"
        payouts.append(dict(
            payout_date=d, payout_date_precision=prec, fiscal_year_id=fy, owner_id=owner,
            recipient=rec, payer=payer, payout_type=ptype, direction=direction, amount_gbp=gbp,
            amount_gbp_status=status, amount_usd=usd, fx_usd_per_gbp=rate, fx_source=fxsrc,
            needs_review=rev, payout_note=note, source_url=src))
    # Glazer share of NYSE dividends: Class B fraction of all shares (all Class B was
    # Glazer-held until Feb 2024), averaged over the start and end of the year.
    covers = C.NYSE_COVERS
    for d in divs:
        if d["listing_id"] != "SL03" or not d["total_gbp"]:
            continue
        fy = int(d["fiscal_year_id"][2:])
        fracs = [b / (a + b) for (a, b) in (covers.get(fy - 1), covers.get(fy)) if a]
        frac = sum(fracs) / len(fracs)
        payouts.append(dict(
            payout_date=d["period_end_date"], payout_date_precision="year", fiscal_year_id=d["fiscal_year_id"],
            owner_id="OW00013", recipient="Glazer family (Class B holders)", payer="Manchester United plc",
            payout_type="dividend_share", direction="club_to_owner", amount_gbp=round(d["total_gbp"] * frac),
            amount_gbp_status="calculated", amount_usd=None, fx_usd_per_gbp=None, fx_source="",
            needs_review=False,
            payout_note=f"Dividends paid £{d['total_gbp']:,} x Class B share of all shares "
            f"({100 * frac:.2f}%, mean of start and end of year). Lower bound: Class A shares the "
            "family held are not counted",
            source_url=d["source_url"] + " ; " + " ; ".join(C.F20[y] for y in (fy - 1, fy) if y in C.F20)))
    payouts.sort(key=lambda r: (r["payout_date"], r["payout_type"]))
    for i, r in enumerate(payouts, 1):
        r["payout_id"] = f"PO{i:04d}"
        r["retrieved_at"] = RETRIEVED
    po_header = ["payout_id", "payout_date", "payout_date_precision", "fiscal_year_id", "owner_id",
                 "recipient", "payer", "payout_type", "direction", "amount_gbp", "amount_gbp_status",
                 "amount_usd", "fx_usd_per_gbp", "fx_source", "needs_review", "payout_note", "source_url",
                 "retrieved_at"]
    write(out / "mufc_owner_payouts.csv", po_header, payouts)

    # ---------------------------------------------------------- fiscal-year panel
    fin = {}
    fin_path = out / "mufc_club_finances.csv"
    if fin_path.exists():
        with open(fin_path, encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                rank = 0 if r["reporting_entity"].startswith("Manchester United plc") else (
                    1 if r["reporting_entity"].startswith("Red Football Limited") else 2)
                if r["fiscal_year_id"] not in fin or rank < fin[r["fiscal_year_id"]][0]:
                    fin[r["fiscal_year_id"]] = (rank, r)
    year_end_px = {p["obs_date"]: p for p in prices if p["price_type"] == "year_end_price"}
    div_by_fy = defaultdict(list)
    for d in divs:
        div_by_fy[d["fiscal_year_id"]].append(d)
    panel = []
    for fy in range(1991, 2027):
        fid = f"FY{fy}"
        end = "2005-06-30" if fy == 2005 else (f"{fy}-07-31" if fy < 2005 else f"{fy}-06-30")
        lid = "SL01" if fy <= 2005 else ("SL02" if fy <= 2012 else "SL03")
        classes = by_date.get((lid, end), {})
        total = sum(classes.values()) if classes else None
        px = year_end_px.get(end)
        mcap = round(px["price_gbp"] * total) if (px and total) else None
        f = fin.get(fid, (None, {}))[1]
        net = int(f["net_debt"]) if f.get("net_debt") else None
        gross = int(f["gross_debt"]) if f.get("gross_debt") else None
        dl = div_by_fy.get(fid, [])
        dtotal = sum(d["total_gbp"] for d in dl) if dl else None
        b_votes = classes.get("B", 0) * 10
        votes = sum(k * C.VOTES_PER_SHARE[c] for c, k in classes.items()) if classes else 0
        panel.append(dict(
            fiscal_year_id=fid, period_end_date=end, listing_id=lid,
            listing_status={"SL01": "listed_lse", "SL02": "unlisted", "SL03": "listed_nyse"}[lid],
            shares_outstanding_total=total, class_a_shares=classes.get("A"), class_b_shares=classes.get("B"),
            class_b_voting_pct=round(100 * b_votes / votes, 4) if (lid == "SL03" and votes) else None,
            year_end_price_gbp=px["price_gbp"] if px else None,
            year_end_market_value_gbp=mcap,
            year_end_market_value_status="calculated" if mcap else "unknown",
            gross_debt_gbp=gross, net_debt_gbp=net, debt_reporting_entity=f.get("reporting_entity", ""),
            net_debt_to_market_value=round(net / mcap, 4) if (net is not None and mcap) else None,
            dividends_gbp=dtotal, dividends_basis=dl[0]["total_basis"] if dl else "",
            panel_note=("Unlisted: no market price" if lid == "SL02" else
                        "No year-end price in the sources used; run tools/stock/fetch_daily.py locally"
                        if (lid == "SL03" and not mcap) else "")))
    write(out / "mufc_fiscal_year_equity.csv", list(panel[0]), panel)

    shutil.copyfile(HERE / "README_STOCK.md", out / "README_STOCK.md")
    report = {
        "built_from": "tools/stock/curated.py",
        "tables": {
            "mufc_share_listings": len(listings), "mufc_share_capital": len(capital),
            "mufc_share_prices": len(prices), "mufc_market_value": len(mv),
            "mufc_dividends": len(divs), "mufc_share_transactions": len(txns),
            "mufc_owner_payouts": len(payouts), "mufc_fiscal_year_equity": len(panel),
        },
        "fx_source": FX_SOURCE,
        "needs_review_rows": sum(1 for t in (capital, mv, payouts) for r in t if r.get("needs_review")),
    }
    (out / "stock_build_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data" / "published"
    print(json.dumps(build(target), indent=2))
