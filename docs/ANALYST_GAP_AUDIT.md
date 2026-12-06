# Analyst gap audit (5 Dec 2026)

A check of the whole dataset (Part 7 match tables on PR 3/7, player tables on PR 4/5, awards PR 5, winning goals PR 6)
for problems that would trouble someone using it for prediction, network analysis or win records.
Each item says whether it is **fixed** (and in which PR) or **open**, ranked by how much it would hurt an analysis.

## Fixed in these PRs

| # | Problem | Fix |
|---|---|---|
| 1 | **Stoppage-time goals counted twice.** A goal time written `90'+2'` was read as two goals, so six player-matches had one goal too many, including Solskjær and Sheringham in the 1999 Champions League final (Stapleton 1983, Giggs 2012, Valencia 2017, Pogba 2018). Player goal totals for those seasons were one too high. | Player-tables fix PR: parser fixed in `tools/mufcinfo/build.py`; the 6 appearance rows and the competition, season, breakdown and finals rows they feed are corrected. |
| 2 | **No ownership link per match.** | `ownership_period_id` on every match, `mufc_ownership_periods.csv` (12 periods, half-open dates). |
| 3 | **No captain per match.** | `mufc_match_captains.csv`: 104 observed captains, plus a separate derived season-captain field (4,026 matches). |
| 4 | **Renamed opponents split their records.** "Ardwick" and "Manchester City", "Small Heath" and "Birmingham City", "The Wednesday" and "Sheffield Wednesday" etc. were different strings. | `mufc_opponents.csv` and `opponent_id` (one id per club lineage, with country, reserve sides kept separate, Wimbledon/MK Dons kept separate as disputed). |
| 5 | **134 matches use competition codes missing from `competitions.csv`** (FOOTBALL_ALLIANCE, THE_COMBINATION, MANCHESTER_SENIOR_CUP, FRIENDLY), so a join drops them. | Player-tables fix PR adds the four codes. |
| 6 | **52 matches use seasons missing from `mufc_seasons.csv`** (1880-81, 1883-84 to 1885-86, 1887-88, 1888-89, 1942-43, 1943-44); the seasonal captaincy also uses 1887-88 and 1888-89. | Player-tables fix PR adds the eight seasons. |
| 7 | **Expunged and void matches counted as competitive.** | `match_category` on every match (official, wartime, friendly, preseason, expunged, void, abandoned); `counts_as_competitive` is true only for official, so the 3 expunged and 3 void matches no longer count (owner ruling: keep them, flagged). |
| 8 | **Wartime football missing.** | 403 wartime matches added (1915-19 and 1939-46, from Wikipedia), category `wartime`, not official; scorers linked to players where the name matches (`README_WARTIME.md`). Seasons and competition codes for them are in the player-tables fix PR. |
| 9 | **Out-of-date season notes.** 1886-87 to 1891-92 said "only FA Cup matches are recorded as competitive", which no longer holds after the Football Alliance and Combination were ruled official. | Notes and league codes corrected for 1888-89 to 1891-92. |

## Open, ranked by impact

1. **Captains are mostly derived, not observed.** Only 104 of 6,637 matches have an observed captain. MUFCInfo match pages do not mark the captain. The owner asked for manutd.com first, then MUFCInfo, but manutd.com is blocked by the build environment's network policy until it is added to the allowed domains; Transfermarkt is barred. The derived field is a fair proxy, but it is blank for 1,713 matches where the club captain did not play, 235 matches in seasons with two captains and no change date, and 42 matches with no recorded club captain. *Next step:* add manutd.com to the allowed domains, then fill captains from its match pages.
2. **No per-match assists, yellow cards or goal events.** Assists are `not_tracked` everywhere. Yellow cards exist only as season totals from Wikipedia, mainly 1995 onward (457 player-seasons). Scorers are free text in `mufc_scorers`, not a table with scorer, minute, penalty and own goal, so goal timing features need text parsing. A structured goal-events table could be built from the MUFCInfo line-ups and scorer strings.
3. **Minutes are all calculated, none observed.** 12,316 player-match rows (17%) are lower bounds (`at_least`), because extra time and stoppage time are not recorded; 893 rows have no minutes.
4. **No opponent strength.** There is no opponent league tier, league position or Elo for the date, which is the strongest single feature for outcome prediction. A per-season opponent division table would be cheap to add from the league tables.
5. **Wartime matches have no line-ups.** The 405 wartime matches have scorers but no appearances, and about 140 scorer rows are probably guest players with no player record.
6. **`decided_by` is unknown for 1,186 cup matches (19%)**, so extra time and shootouts can't be told apart from 90-minute results in older cup ties.
7. **Early-era coverage is thin.** 164 matches (mostly 1880s and 1890s) have no line-up; 1880s attendance is known for only 52% of matches; no early match has substitutes (there were none) but 1960s substitutes are only 10% recorded.
8. **Player goals do not add up in 5 early matches** (1892 to 1894), where a player page credits a goal the match page gives to someone else. 200 other matches differ only because of own goals, which is expected.
9. **Ownership precision.** 23 matches fall in a month where the period boundary is known only to the month. Percentages are unknown before 1964 and for the Glazer family between 2012 and 2024.
10. **Manager links.** 91 matches name a manager outside his recorded tenure (mostly 1886 to 1892 and 1900 to 1903) and are flagged but not corrected.
11. **Player attributes.** Preferred foot is empty for all players, primary position is filled for 38%, date of birth for 84%.
12. **Opponent names mix eras.** MUFCInfo uses modern names (for example "Arsenal" in 1894 rather than Woolwich Arsenal), while the 1880 to 1902 rows from Wikipedia use names at the time. `opponent_id` makes joins safe, but there is no "name at the time" column for MUFCInfo rows.
13. **Two dates have two matches** (1891-02-14, 1894-02-03), so `match_date` is not a key; always join on `match_id`.
14. **Finance coverage starts in FY2006.**

## Leakage risks for prediction

These fields are only known after kick-off or after the season, and must not be used as pre-match features:

- In `mufc_matches.csv`: scores, `result`, `decided_by`, shootout columns, scorers, `match_note` (often describes the result), `attendance`, `needs_review`/`review_reason`.
- Season-level tables: `mufc_seasonal_stats`, `mufc_competition_stats`, `mufc_seasonal_breakdown`, `mufc_squad_membership`, `mufc_competition_progress`, `mufc_honors`, `mufc_finals`, awards and winning-goal tables all summarise the whole season. Use earlier seasons, or rebuild rolling "as of" features from `mufc_match_appearances`.
- `mufc_seasonal_captaincy` and the derived captain field use the season's captain list, which may reflect a change made later in the season.
- `mufc_players`: last appearance, last season and death fields; `mufc_opponents`: first/last match dates and match counts.
- `mufc_match_appearances.minutes` depends on substitutions made during the match.

Safe pre-match features include the ownership period, manager in charge (from tenures), home/away, ground, competition and round, and anything computed from earlier matches.

## Owner rulings (5 Dec 2026)

1. Expunged, void and wartime matches are kept and flagged, not counted as official (`match_category`).
2. Match captains: manutd.com first, then MUFCInfo. manutd.com needs adding to the allowed network domains.
