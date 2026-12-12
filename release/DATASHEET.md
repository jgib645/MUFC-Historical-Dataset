# Datasheet: MUFC Historical Dataset

This follows the structure of *Datasheets for Datasets* (Gebru et al., 2021). Figures are for the release built on 6 December 2026 from `main`.

## Motivation

**Why was it made?** To give researchers one linked, documented history of Newton Heath LYR and Manchester United F.C. for applied data science: match outcome prediction, network analysis of players and managers, and long-run studies of a club across 146 years of ownership, management and rule changes.

**Who made it?** Compiled by Jeff Gibson, with AI assistance (Claude) for collection, parsing and checks. Every value keeps the source page it came from.

**Credit to MUFCInfo.** Most match and player data comes from [MUFCInfo](https://www.mufcinfo.com), an independent archive of the club's history run by Mark Graham. MUFCInfo gave permission on 21 November 2026 to use its data freely, on one condition: that MUFCInfo is credited for the research work. Anyone who uses this dataset should credit MUFCInfo alongside it.

## Composition

| What | Count | Coverage |
|---|---:|---|
| Matches | 6,637 | 20 Nov 1880 to 2 Dec 2026; 6,203 official, 405 wartime, 18 friendly, 4 pre-season, 3 expunged, 3 void, 1 abandoned |
| Matches with a line-up | 6,070 | Every official match except 133 early ones; no wartime line-ups |
| Player line-up rows | 72,932 | 66,769 starts, 6,163 substitute appearances |
| Players | 1,059 | 988 with an official United record, plus 71 wartime-only guests (`player_scope` = `wartime_only`) |
| Player season and competition rows | 3,348 and 7,926 | |
| Staff, tenures, match-staff links | 87, 112, 9,002 | Manager in charge for 6,167 of 6,203 official matches |
| Ownership periods, owners, stakes | 12, 19, 29 | |
| Annual finance rows | 27 | FY2006 to FY2026 |
| Share and dividend tables | 8 tables | LSE listing 1991 to 2005, private years 2005 to 2012, NYSE (MANU) from 2012; fiscal-year panel FY1991 to FY2026 |
| Transfers and loans | 3,245 | Fees reported for 533; GBP nominal |
| Individual award records | 777 | 92 award types |
| Goal assists | 1,023 goals | Partial, see below |
| Source observations | 45,265 | One per sourced value, with URL |

**Instances.** Each table has one row type, listed with its key in `TABLES.md`. Keys are stable and never renumbered; new rows are appended.

**Missing values.** Unknown is never stored as zero. A blank value has a `_status` column beside it (`unknown`, `not_tracked`, `not_applicable`, `calculated`, `disputed` and so on, from the project's value-state vocabulary in `docs/DATA_DICTIONARY.md` Part 1), and lower bounds carry `_precision` = `at_least`.

**Money.** British pounds, nominal, no inflation adjustment.

**Sensitive data.** The data is about public sporting careers. Player records include date and place of birth and, where public, date and place of death. There is no data on health beyond what is part of the public record (for example the Munich air disaster), and no contact details.

## Collection

| Source | Used for | Basis |
|---|---|---|
| MUFCInfo.com | Matches, line-ups, scorers, managers, player records and season statistics | Owner's written permission, 21 Nov 2026; credit required |
| Wikipedia (`/wiki/` pages) | Early Newton Heath matches 1880 to 1902, wartime matches, transfers, awards, ownership, secondary player statistics | CC BY-SA; facts only, with page URLs |
| mufc1878.com | 20 matches MUFCInfo lacks (minor cups, expunged 1939-40 games) | robots.txt permits |
| Companies House | Red Football group accounts FY2006 to FY2025; Manchester United PLC annual reports 1991 to 2005 (shares, prices, dividends) | Public filings |
| Club results releases and SEC filings | Debt and finance FY2013 onward; shares by class, dividends, IPO and share sales | Public filings |
| FRED (series DEXUSUK) | US dollar to pound rates for converting NYSE figures | Federal Reserve data, public domain |
| Premier League and other award pages | Individual awards | Facts with URLs |
| Wyscout public event data set (Pappalardo et al. 2019, *Scientific Data*) | Assists for 47 United goals in the 2017-18 Premier League | CC BY 4.0; credit Wyscout and the paper |

**Authority rules.** MUFCInfo wins where sources disagree; Wikipedia fills fields MUFCInfo lacks and the disagreement is recorded in `sources.csv`. The club's trophy room is the authority for honours years. Transfermarkt was never used (its robots.txt bars the crawler).

**Timeframe.** Pages were collected between 4 and 6 December 2026. Raw page caches are kept by the project so nothing needs fetching twice.

## Preprocessing

- Scorer strings parsed into goals per player, with a fix for stoppage-time minutes (`90'+2'`) that were once read as two goals.
- Minutes are calculated from line-ups and substitution minutes, never observed. 17% of player-match rows are lower bounds (`at_least`) because extra and added time are not recorded.
- Opponents renamed over time share one `opponent_id` (for example Ardwick and Manchester City).
- Manager in charge is taken from MUFCInfo where it names one, otherwise from the tenure in force on the match date.
- Each match is assigned an ownership period by half-open date ranges.
- The research extracts are derived; see `docs/DATA_DICTIONARY.md` Part 14.

## Known gaps

From the analyst gap audit (`docs/ANALYST_GAP_AUDIT.md`), ranked by how much they affect analysis:

1. **Captains.** Only 104 matches have an observed captain; no source we can use marks the captain per match, MUFCInfo included. `derived_captain_player_id` (season captain who started) covers 4,026 official matches and is a proxy. Other match-day captains are left blank on purpose.
2. **Calculated goalkeeping, winning-goal and penalty fields.** `clean_sheets` and `goals_conceded` (goalkeepers only), `winning_goals`, and `penalties_missed` / `penalties_saved` / `penalties_taken` are calculated from line-ups, scores and MUFCInfo match notes (`tools/calculated_stats/README.md`). Penalty misses and saves are minimum counts (`at_least`).
3. **Assists are partial.** 1,023 goals have assist information, from under 1% of goals before 1970 to about 16% in 2004 to 2012. Season and career `assists` stay `not_tracked`; never sum the goal-level table into totals. The 2017-18 Premier League is the best-covered season (53 of 101 goals) because it uses the Wyscout public event data set (CC BY 4.0). Permission to use Premier League and UEFA assist data has been requested and is pending; nothing from those sources is included. The maintainer is adding assists by personally watching match videos (`source_type` = `video_review`, `evidence_status` = `observed`); that work is ongoing, so coverage will grow in later versions.
4. **No yellow cards or goal events per match.** Yellow cards exist only as season totals from Wikipedia, mainly from 1995.
5. **No opponent strength.** There is no opponent league position or rating; add one if you need it.
6. **Wartime matches have no line-ups.** Scorers only. 71 wartime-only guest players have records (28 identified, 3 probable, 40 known by name only); 40 of those records rest on a surname alone, and 9 wartime scorer rows are left unlinked as uncertain (see `notes/README_WARTIME.md`).
7. **`decided_by` unknown** for 1,186 cup matches, so older extra-time results can't always be told from 90-minute ones.
8. **Thin early coverage.** 164 early matches have no line-up; 1880s attendance is known for about half; 1960s substitutes are 10% recorded.
9. **Five early matches** (1892 to 1894) where player goals and the match score disagree.
10. **Ownership precision.** Percentages are unknown before 1964 and for the Glazer family 2012 to 2024.
11. **91 matches** name a manager outside his recorded tenure; flagged, not corrected.
12. **Player attributes.** Preferred foot is empty; primary position is filled for 38% and date of birth for 84%.
13. **Coaching staff before the Ferguson era is sparse**, which reflects how few staff clubs had.
14. **Debt figures start in FY2006.** Share and dividend data go back to the 1991 flotation.
15. **No daily share prices.** Price feeds forbid redistribution, and Tiingo and Twelve Data confirmed in December 2026 that a public file needs a paid licence. NYSE prices are given only on dated events from filings (IPO, share sales, the 2024 tender). `tools/stock/fetch_daily.py` builds the daily series on the user's own machine with their own free Tiingo or Twelve Data key; see `notes/README_STOCK.md`.

## Uses

**Suitable for:** match outcome modelling (use `research/match_model`), player and manager network analysis, survival or career-length studies, ownership-era comparisons, history and journalism.

**Leakage warning for prediction.** Use only pre-match fields. In `mufc_matches`, the scores, `result`, `decided_by`, shootout columns, scorers, `match_note`, `attendance` and review flags are known only after the match. All season-level tables (season and competition stats, squad membership, competition progress, honours, finals, awards, winning goals) summarise whole seasons. Season captain lists can reflect changes made mid-season. Player last-appearance and death fields, and opponent match counts, are post-hoc. `match_model` already excludes all of these except for its `target_` columns.

**Not suitable for:** betting or financial decisions, or as an authoritative record where sources disagree; check `sources.csv` and the review lists in `provenance/`.

## Distribution

Distributed from the GitHub repository under CC BY 4.0 (data and documentation; the build code is MIT), as CSV, Parquet and a gzipped SQLite file. Some text columns quote short passages from sources; those quotations remain under their sources' terms, and Wikipedia text is CC BY-SA.

## Maintenance

Maintained by the repository owner. The dataset is updated from time to time: more historical goal assists, recorded by the maintainer personally watching match videos (see `notes/README_ASSISTS.md`), and current-season matches and statistics. Each update is a new numbered release listed in `CHANGELOG.md`; cite the version you used. Corrections go in as pull requests to the part builders under `tools/`; `tools/release/build_release.py` regenerates the release, and `tests/` checks it. Match, player and staff ids are never renumbered, so analyses stay reproducible across versions.
