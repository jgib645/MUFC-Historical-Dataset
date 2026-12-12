"""Build a daily MANU series on your own machine for event studies (not published).

    # with your own free API key (Tiingo or Twelve Data):
    TIINGO_API_KEY=...      python tools/stock/fetch_daily.py --source tiingo
    TWELVEDATA_API_KEY=...  python tools/stock/fetch_daily.py --source twelvedata
    # or with a price file you downloaded yourself:
    python tools/stock/fetch_daily.py --source csv --prices manu_prices.csv

Why local: daily share prices come from commercial feeds whose terms forbid
redistribution (Tiingo and Twelve Data both confirmed in Dec 2026 that a
public file of MANU prices needs a commercial licence). Their free personal
plans do allow you to download and analyse the data yourself, so this script
fetches it with your own key and keeps the result on your machine.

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

Output goes to data/local/ (git-ignored): manu_prices_raw.csv as downloaded and
manu_daily.csv as built. Do not commit or publish either file. Standard
library only. A CSV for --source csv needs ``Date`` (YYYY-MM-DD) and ``Close``
columns; ``Adj Close`` and ``Volume`` are used when present.
"""

from __future__ import annotations

import argparse
import bisect
import csv
import io
import json
import os
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PUB = ROOT / "data" / "published"
FRED_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DEXUSUK"
LOCAL = ROOT / "data" / "local"
IPO_DATE = "2012-08-10"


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


def _get_json(url: str):
    req = urllib.request.Request(url, headers={"User-Agent": "mufc-dataset-fetch/1.0"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read().decode("utf-8"))


def fetch_tiingo(key: str) -> list[dict]:
    data = _get_json("https://api.tiingo.com/tiingo/daily/MANU/prices?"
                     + urllib.parse.urlencode({"startDate": IPO_DATE, "token": key}))
    if not isinstance(data, list):
        raise SystemExit(f"Tiingo did not return prices: {data}")
    return [{"Date": d["date"][:10], "Close": d["close"], "Adj Close": d.get("adjClose", ""),
             "Volume": d.get("volume", "")} for d in data]


def fetch_twelvedata(key: str) -> list[dict]:
    data = _get_json("https://api.twelvedata.com/time_series?" + urllib.parse.urlencode({
        "symbol": "MANU", "interval": "1day", "start_date": IPO_DATE, "outputsize": 5000,
        "order": "asc", "apikey": key}))
    if data.get("status") != "ok":
        raise SystemExit(f"Twelve Data did not return prices: {data.get('message', data)}")
    return [{"Date": v["datetime"][:10], "Close": v["close"], "Adj Close": "",
             "Volume": v.get("volume", "")} for v in data["values"]]


def load_prices(args) -> list[dict]:
    if args.source == "csv":
        if not args.prices:
            raise SystemExit("--source csv needs --prices FILE")
        return read_csv(Path(args.prices))
    env = {"tiingo": "TIINGO_API_KEY", "twelvedata": "TWELVEDATA_API_KEY"}[args.source]
    key = args.api_key or os.environ.get(env)
    if not key:
        raise SystemExit(f"Set {env} (your own free key) or pass --api-key")
    rows = fetch_tiingo(key) if args.source == "tiingo" else fetch_twelvedata(key)
    LOCAL.mkdir(parents=True, exist_ok=True)
    raw = LOCAL / "manu_prices_raw.csv"
    with open(raw, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["Date", "Close", "Adj Close", "Volume"], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"downloaded {len(rows)} days from {args.source} to {raw}")
    return rows


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--source", choices=["tiingo", "twelvedata", "csv"], default="csv",
                    help="where prices come from (default csv)")
    ap.add_argument("--prices", help="for --source csv: CSV with Date and Close columns (USD)")
    ap.add_argument("--api-key", help="your own key; defaults to TIINGO_API_KEY or TWELVEDATA_API_KEY")
    ap.add_argument("--fx", help="Optional saved FRED DEXUSUK CSV instead of downloading")
    ap.add_argument("--out", default=str(LOCAL / "manu_daily.csv"))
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

    rows = sorted(load_prices(args), key=lambda r: r["Date"])
    out, prev_close = [], None
    for r in rows:
        d = r["Date"][:10]
        close = float(r["Close"])
        adj = float(r["Adj Close"]) if r.get("Adj Close") not in (None, "") else None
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
