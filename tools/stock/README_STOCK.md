# Shares, market value and dividends (Part 15)

Built by `tools/stock/build.py` from the transcribed figures in `tools/stock/curated.py`. Requested by the owner on 2026-12-06: share price, shares outstanding and market value of Manchester United, plus dividends, including those the owners took while the club was private.

## Listing eras

| listing_id | Period | What exists |
|---|---|---|
| `SL01` | June 1991 to 22 Jun 2005, London Stock Exchange (Manchester United PLC, Companies House 02570509) | Shares in issue each year end, year-end price and the year's high and low (1995, 1998-2004), offer prices, dividends per share and in total |
| `SL02` | 22 Jun 2005 to 10 Aug 2012, unlisted (Glazer-owned Red Football group) | No share price. Dividends, management fees, consultancy fees, loans to Glazer directors and bond interest paid to the family, from the group accounts |
| `SL03` | 10 Aug 2012 onward, New York Stock Exchange, ticker MANU (Manchester United plc, Cayman Islands) | Class A and Class B shares each 30 June, votes per class, prices on dated events (IPO, Glazer share sales, Ratcliffe tender), dividends |

## Tables

| Table | One row is | Key |
|---|---|---|
| `mufc_share_listings` | a listing era | `listing_id` |
| `mufc_share_capital` | one share class on one date | `share_capital_id` |
| `mufc_share_prices` | one sourced price | `price_obs_id` |
| `mufc_market_value` | one market value, either price x shares (`calculated`) or a value a source states | `market_value_id` |
| `mufc_dividends` | one dividend (LSE era: interim, final, special) or one fiscal year's total (private and NYSE eras) | `dividend_id` |
| `mufc_share_transactions` | a share issue, split, offer, sale or subscription | `share_txn_id` |
| `mufc_owner_payouts` | money between the club and its owners: dividends, fees, loans, bond interest, and owners' share-sale proceeds | `payout_id` |
| `mufc_fiscal_year_equity` | one fiscal year: shares, votes, year-end price and market value, debt, dividends | `fiscal_year_id` |

## Rules

- **Pounds only, nominal.** Dollar figures keep the dollar original (`price_local`, `amount_usd`, `market_value_usd`) beside the pounds value, converted at that day's rate from FRED series DEXUSUK (Federal Reserve H.10 noon buying rate, US dollars per pound; public domain). `fx_usd_per_gbp` and `fx_source` are on every converted row.
- **Splits.** LSE prices and dividends are as printed at the time. `split_factor` says how many current shares one share then became (20 before the 4-for-1 bonus issue of 1 Dec 1994, 4 until the 3-for-1 capitalisation issue of 28 Nov 1997, then 1). Use the `_split_adjusted` columns for time series. NYSE shares are a different company's shares, so LSE and NYSE prices are not comparable per share; compare market values.
- **NYSE market value** counts both classes at the Class A price (Class B is unlisted).
- **Class B voting.** Each Class B share has 10 votes, each Class A share one. `voting_share_pct` in `mufc_share_capital` and `class_b_voting_pct` in the panel follow from that.
- **Glazer share of NYSE dividends** (`payout_type` = `dividend_share`) is calculated: dividends paid x the Class B share of all shares, a lower bound because Class A shares the family held are not counted.
- **Dividend totals.** LSE era: the amounts declared for the year. Private and NYSE eras: cash paid during the fiscal year. `total_basis` says which.
- **Debt to equity.** `mufc_fiscal_year_equity` takes gross and net debt from `mufc_club_finances` (Manchester United plc where it reports, else the Red Football Ltd group) and gives `net_debt_to_market_value` where a year-end market value exists.
- `needs_review` = true where the sources disagree or a figure looks odd (listed in the row note).

## Gaps

- **No daily prices.** Daily MANU prices come from commercial feeds whose terms forbid redistribution. In December 2026 Tiingo and Twelve Data were both asked for permission and both said a public file of MANU prices needs a paid commercial licence. So the dataset ships no daily prices and nothing derived from them. Prices published here come only from company filings and the other sources named on each row.
- **NYSE year-end prices** are therefore blank in the panel; dated event prices are filled. Join `data/local/manu_daily.csv` to `mufc_fiscal_year_equity` on the period end date to fill them locally.
- **LSE prices** for 1992-1994, 1996 and 1997 year ends are not in the annual reports read.
- **Buybacks:** none found. The plc holds treasury shares (£21.3m at cost in FY2025 and FY2026) dating from before the IPO.
- **Management fees** for FY2006-FY2008 are not in the group accounts read.

## Building daily prices yourself

Tiingo and Twelve Data both offer free personal API keys, and their terms allow you to download and analyse the data on your own machine. `tools/stock/fetch_daily.py` does that and joins the result to this dataset:

```
TIINGO_API_KEY=your_key      python tools/stock/fetch_daily.py --source tiingo
TWELVEDATA_API_KEY=your_key  python tools/stock/fetch_daily.py --source twelvedata
python tools/stock/fetch_daily.py --source csv --prices my_manu_prices.csv   # a file you downloaded
```

It writes `data/local/manu_daily.csv`: one row per trading day from the 10 Aug 2012 IPO with the dollar close (and adjusted close from Tiingo), volume, the day's FRED dollar-per-pound rate, close in pounds, daily return, shares outstanding and market value (both classes, in dollars and pounds), and match joins (`match_on_day`, `match_ids_on_day`, and the latest match's id, date, result, competition and whether it was official). It needs only the Python standard library. `data/local/` is git-ignored; keep it out of commits and anything you publish, because the providers' terms cover the prices.

## Sources

Companies House filings (UK public register; Manchester United PLC 02570509 and Red Football Shareholder Ltd 05321162; scanned PDFs read with OCR), SEC EDGAR filings of Manchester United plc (CIK 1549107; 20-F, 424B4, 424B7, 6-K), the FY2026 results release, Wikipedia (CC BY-SA) for the few figures the filings do not give, and FRED for exchange rates. Each row names its source.
