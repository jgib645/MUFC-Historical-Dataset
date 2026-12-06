"""Build a daily MANU series on your own machine for event studies (not published).

    python tools/stock/fetch_daily.py --prices manu_prices.csv [--out data/local/manu_daily.csv]

Why local: daily share prices come from commercial feeds whose terms forbid
redistribution, so they cannot ship in the CC BY 4.0 release. Download MANU
daily prices yourself from a provider whose terms you accept, as a CSV with a
``Date`` column (YYYY-MM-DD) and a ``Close`` column (``Adj Close`` and
``Volume`` are used when present).

The script then:
- downloads the US dollar per pound rate (FRED series DEXUSUK, public domain)
  and converts each close to pounds at that day's rate (the last earlier rate
  when the Fed has none for that day);
- takes shares outstanding (both classes) from data/published/mufc_share_capital.csv
  as a step function (the latest count on or before each day) and computes
  market value in dollars and pounds;
- joins first-team matches from data/published/mufc_matches.csv: whether a
  match was played that calendar day, the most recent match on or before the
  day, and the trading-day return, so you can line up returns with results.

Output goes to data/local/, which git ignores. Standard library only.
"""

from __future__ import annotations

import argparse
import bisect
import csv
import io
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PUB = ROOT / "data" / "published"
FRED_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DEXUSUK"


def read_csv(path: Path) -> list[dict]:
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def load_fx(path: str | None) -> dict[str, float]:
    if path:
        text = Path(path).read_text(encoding="utf-8")
    else:
        with urllib.request.urlopen(FRED_URL, timeout=60) as r:
            text = r.read().decode("utf-8")
    fx = {}
    for row in csv.DictReader(io.StringIO(text)):
        date = row.get("observation_date") or row.get("DATE")
        val = row.get("DEXUSUK", "")
        if date and val not in ("", "."):
            fx[date] = float(val)
    return fx


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--prices", required=True, help="CSV with Date and Close columns (USD)")
    ap.add_argument("--fx", help="Optional saved FRED DEXUSUK CSV instead of downloading")
    ap.add_argument("--out", default=str(ROOT / "data" / "local" / "manu_daily.csv"))
    args = ap.parse_args()

    fx = load_fx(args.fx)
    fx_dates = sorted(fx)

    shares = {}
    for r in read_csv(PUB / "mufc_share_capital.csv"):
        if r["listing_id"] == "SL03":
            shares[r["obs_date"]] = int(r["total_shares_all_classes"])
    share_dates = sorted(shares)

    matches = sorted((r["match_date"], r["match_id"], r["competition_code"], r["result"],
                      r["counts_as_competitive"]) for r in read_csv(PUB / "mufc_matches.csv")
                     if r["match_date_granularity"] == "day" and r["match_date"] >= "2012-01-01")
    match_dates = [m[0] for m in matches]

    rows = sorted(read_csv(Path(args.prices)), key=lambda r: r["Date"])
    out, prev_close = [], None
    for r in rows:
        d = r["Date"][:10]
        close = float(r["Close"])
        adj = float(r["Adj Close"]) if r.get("Adj Close") else None
        i = bisect.bisect_right(fx_dates, d) - 1
        rate = fx[fx_dates[i]] if i >= 0 else None
        j = bisect.bisect_right(share_dates, d) - 1
        n = shares[share_dates[j]] if j >= 0 else None
        k = bisect.bisect_right(match_dates, d) - 1
        last = matches[k] if k >= 0 else None
        same_day = [m for m in matches if m[0] == d]
        out.append({
            "date": d, "close_usd": close, "adj_close_usd": adj, "volume": r.get("Volume", ""),
            "fx_usd_per_gbp": rate, "fx_date": fx_dates[i] if i >= 0 else "",
            "close_gbp": round(close / rate, 4) if rate else None,
            "return_close": round(close / prev_close - 1, 6) if prev_close else None,
            "shares_outstanding": n, "shares_as_of": share_dates[j] if j >= 0 else "",
            "market_value_usd": round(close * n) if n else None,
            "market_value_gbp": round(close * n / rate) if (n and rate) else None,
            "match_on_day": bool(same_day),
            "match_ids_on_day": ";".join(m[1] for m in same_day),
            "last_match_id": last[1] if last else "", "last_match_date": last[0] if last else "",
            "last_match_result": last[3] if last else "",
            "last_match_competition": last[2] if last else "",
            "last_match_official": last[4] if last else "",
        })
        prev_close = close

    path = Path(args.out)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]), lineterminator="\n")
        w.writeheader()
        for r in out:
            w.writerow({k: ("" if v is None else ("true" if v is True else "false" if v is False else v))
                        for k, v in r.items()})
    print(f"wrote {len(out)} rows to {path}")


if __name__ == "__main__":
    main()
