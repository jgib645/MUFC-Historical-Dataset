# Player and club history build: review notes (2026-12-04)

Source: MUFCInfo (credit required). Build details: `tools/mufcinfo/README.md` in PR 4. Full conflict list: `build_report.json` beside this file.

## Decisions (owner, 2026-12-04)

1. Part 8 club history tables (P-8-1 to P-8-12): approved.
2. Player-match table `mufc_match_appearances.csv`: approved (data dictionary Part 9). Minutes played added, calculated from line-ups. Assists: no complete source found (see below).
3. Titles workbook: the trophy room is the authority. Workbook Shield, Super Cup, Club World Cup and Intercontinental years are read as the calendar year of the match; all 19 mismatches are resolved.
4. 1908 Charity Shield: 1908-09 (trophy room). Both matches moved to 1908-09 in the match register too.
5. Maguire co-captaincy: deferred.
6. Wikipedia and Companies House added to the network. Club identity dates now sourced: founded 5 March 1878, LYR dropped by 1892, renamed 24 April 1902, company incorporated 31 October 1907 (Companies House 00095489).

## Known limits

- **Transfermarkt not used**: its robots.txt bans Claude's crawlers. So there are no transfer fees, market values or minutes played.
- **International careers**: only caps stated in MUFCInfo biographies (66 rows, low confidence). No debuts, goals or tournaments.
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
