# Player and club history build: review notes (2026-12-04)

Source: MUFCInfo (credit required). Build details: `tools/mufcinfo/README.md` in PR 4. Full conflict list: `build_report.json` beside this file.

## Decisions (owner, 2026-12-04)

1. Part 8 club history tables (P-8-1 to P-8-12): approved.
2. Player-match table `mufc_match_appearances.csv`: approved (data dictionary Part 9). Minutes played added, calculated from line-ups. Assists: no complete source found (see below).
3. Titles workbook: the trophy room is the authority. Workbook Shield, Super Cup, Club World Cup and Intercontinental years are read as the calendar year of the match; all 19 mismatches are resolved.
4. 1908 Charity Shield: 1908-09 (trophy room). Both matches moved to 1908-09 in the match register too.
5. Maguire co-captaincy: deferred.
6. Wikipedia and Companies House added to the network. Club identity dates now sourced: founded 5 March 1878, LYR dropped by 1892, renamed 24 April 1902, company incorporated 31 October 1907 (Companies House 00095489).

## Wikipedia cross-check (2026-12-05)

- New table `external_player_season_stats.csv` (22,464 rows): Wikipedia's per-season figures as printed, from 92 season pages and 742 player articles. Wikipedia has no assist tables, so assists are still missing.
- Agreement with MUFCInfo: 10,717 of 10,963 player-season-group comparisons on season pages (97.8%) and 7,497 of 7,771 on player pages (96.5%).
- 520 differences across 135 players are listed in `data/review/wiki_comparison.csv`. Notable: Alex and Sandy Robertson (1903-05) look swapped between the sources; some player articles label seasons a year off (e.g. William Anderson, Jimmy Ryan).
- International careers now use Wikipedia national-team totals: 249 rows (was 66), with goals for 216.
- Yellow cards: Wikipedia gives season totals for 872 player-seasons (in the new table only; not yet copied into the main stats).
- 49 early seasons (mostly before 1945) have no Wikipedia squad statistics table.

## Date and place of death (added 2026-12-05)

- `mufc_players.csv` now has `date_of_death` (+ status, approximate) and `place_of_death` (+ status). Dates come from MUFCInfo's "Passed Away" field, filled out to the full day from Wikipedia where the two agree; places come from the Wikipedia infobox.
- 450 players have a death date (27 of them `disputed`, where MUFCInfo and Wikipedia differ; MUFCInfo's date is kept and both are listed in `data/review/death_date_conflicts.csv`). 126 have a place of death.
- 390 players are marked `not_applicable` (alive: Wikipedia shows their current age). 148 stay `unknown`.
- MUFCInfo lists Reg Hunter and Wilfred Tranter as having died, but their Wikipedia pages still show them as living; MUFCInfo's dates are used.

## Captaincy gaps (added 2026-12-05)

- 12 captain-seasons missing from MUFCInfo's captains page were filled from the Wikipedia "List of Manchester United F.C. captains": 1890-91 Jack Powell, 1891-92 Bob McFarlane, 1894-96 James McNaught, 1903-04 John Willie Sutcliffe, 1919-22 Lal Hilditch, 1932-34 Jack Silcock, 1934-35 Bill McKay, 1945-46 Johnny Carey. 16 vice-captain seasons (2010 onwards) were also added.
- Still no captain: 1886-87 (Wikipedia names Sam Black, who has no MUFCInfo player page) and 1939-40 (abandoned season).
- 16 seasons where MUFCInfo and Wikipedia name different captains are listed in `data/review/captaincy_conflicts.csv`. MUFCInfo is kept. Most look like the two sources splitting a handover across different seasons.

## Known limits

- **Transfermarkt not used**: its robots.txt bans Claude's crawlers. So there are no transfer fees, market values or minutes played.
- **International careers**: caps and goals from Wikipedia national-team tables (biography caps kept where Wikipedia has none). No debuts or tournaments.
- **4 matches missing** from the match register (MUFCInfo pages returned 404: 1897-01-16, 1900-01-21, 1962-10-20, 1969-02-08). Player pages list some of these under a date one day earlier. Example effect: Bobby Charlton shows 756 apps, not 758.
- **Minutes** are calculated from line-ups without stoppage time. 893 of 72,840 appearances have unknown minutes (sent off, or no substitution minute in the source). Cup matches where extra time is not recorded are marked `at_least`.
- **Assists** stay `not_tracked`: MUFCInfo records them only in occasional match notes, and Transfermarkt (the usual source) bans Claude's crawlers.
- **Not collected** (status `not_tracked`): cards other than reds, shots and other detailed stats.
- **Squad membership** counts line-up entries only, so it is a lower bound (unused substitutes aren't listed).
- **Grounds**: names and home-ground periods come from home matches; locations, opening dates and capacities are `unknown`.

## Conflicts found and how they were handled

- 54 players: the debut date in the profile text differs from their first listed match. The first match is used.
- 220 matches: the player page credits more goals than the line-up shows (early line-ups lack goal minutes). The player page figure is used.
- Captains page links Stan Pearson to a page that doesn't exist; matched to his actual page.
- 2 own goal / penalty entries have no matching appearance (Quixall 1962-10-24 penalty, Heaven 2026-01-07 own goal).
- Shared Charity Shields: 1965-66, 1967-68, 1977-78, 1990-91 are flagged.
