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
- 298 differences are listed in `data/review/wiki_comparison.csv` (was 520 before the 4 missing matches were added on 2026-12-05). Notable: Alex and Sandy Robertson (1903-05) look swapped between the sources; some player articles label seasons a year off (e.g. William Anderson, Jimmy Ryan).
- International careers now use Wikipedia national-team totals: 249 rows (was 66), with goals for 216.
- Yellow cards: copied into `mufc_seasonal_stats.csv` for 666 player-seasons (see below).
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

## Matches added from mufc1878.com and MUFCInfo (added 2026-12-05)

- mufc1878.com lists 6,091 matches; the register had 6,063. 27 matches were added as M06064 to M06090 (existing ids unchanged). The 28th is the Coventry fixture on 5 December 2026, not yet played.
- 7 are MUFCInfo matches: 4 that MUFCInfo files under a different date from its sitemap (1897-01-15, 1900-01-20, 1962-10-24, 1969-02-11) and 3 Premier League matches the first crawl missed (2025-01-26, 2025-03-16, 2026-01-07). Their line-ups are now in the player stats (92 appearances; Bobby Charlton now 758).
- 20 come from mufc1878.com because MUFCInfo does not cover them: 3 First Division matches of the abandoned 1939-40 season (`expunged`, so they don't count), 2 wartime Lancashire Cup matches in 1943 (`counts_as_competitive` = false), Watney Cup 1970 and 1971 (4), Anglo-Italian Cup 1973 (4), Football League Super Cup 1985-86 (4) and Football League Centenary Trophy 1988 (3). Round, attendance and extra time come from the Wikipedia season pages. There are no line-ups for these, so they add no player appearances.
- New competitions: Watney Cup (pre-season trophy, domestic; its 4 matches do not count toward official games, owner ruling 2026-12-05), Football League Super Cup, Centenary Trophy and Lancashire Cup (cup, domestic), Anglo-Italian Cup (cup, European; not run by UEFA, scope confirmed by the owner 2026-12-05).
- 15 date conflicts are in `data/review/match_date_conflicts.csv`: 14 where mufc1878 dates a MUFCInfo match differently (MUFCInfo kept), and the Anglo-Italian home match with Fiorentina, which mufc1878 dates 2 April 1973 and Wikipedia 21 February 1973 (marked `disputed`).

## Wikipedia as a secondary source (owner ruling 2026-12-05)

- MUFCInfo stays the authority; no MUFCInfo value was changed.
- Yellow cards: season totals from Wikipedia for 666 player-seasons in `mufc_seasonal_stats.csv`. Competition-level yellow cards stay `not_tracked`.
- 2,262 player-seasons where Wikipedia's season totals match MUFCInfo are marked `corroborated` in `sources.csv`. 139 player-seasons with differences have a Wikipedia row marked `conflict_status` = `resolved` (MUFCInfo kept).
- Captaincy: in the 16 seasons where Wikipedia names a different captain, MUFCInfo's captain is kept and Wikipedia's choice is noted in `captaincy_notes`.
- Wikipedia doesn't break out the minor cups per player (they sit inside "Other" or aren't listed), so it can't supply player stats for them.

## Calculated statistics (added 2026-12-06)

- Owner request: fill the gap with calculated values. `tools/calculated_stats/fill_calculated.py` fills six fields in the competition and season stats; MUFCInfo values are unchanged.
- Goalkeepers: clean sheets and goals conceded from line-ups and scores (e.g. Schmeichel 178 clean sheets in 398 games, De Gea 189 in 545). 5 matches can't be assigned (no or two goalkeepers in the line-up, a keeper sent off, a change with goal minutes missing).
- Winning goals per player and season from the winning-goal table (Rooney 82, Charlton 65).
- Penalties missed and saved: 179 events read from MUFCInfo match notes (Rooney 10 missed, matching the note that calls his 93rd-minute miss in 2015 his 10th). These are minimum counts.
- Outfield players are now `not_applicable` for clean sheets, goals conceded and penalties saved.

## Known limits

- **Transfermarkt not used**: its robots.txt bans Claude's crawlers. So there are no transfer fees, market values or minutes played.
- **International careers**: caps and goals from Wikipedia national-team tables (biography caps kept where Wikipedia has none). No debuts or tournaments.
- **Minutes** are calculated from line-ups without stoppage time. 893 of 72,840 appearances have unknown minutes (sent off, or no substitution minute in the source). Cup matches where extra time is not recorded are marked `at_least`.
- **Assists**: player totals stay `not_tracked`. A separate goal-level table, `mufc_goal_assists.csv` (see `tools/assists/GOAL_ASSISTS.md`), holds 303 assist rows and 93 goals scored direct from a free kick or corner, from MUFCInfo notes and Wikipedia, plus 581 penalties marked unassisted. Coverage is partial: about 16% of goals in 2004-2012 have a known assist, under 3% before 2004.
- **Not collected** (status `not_tracked`): yellow cards by competition (season totals come from Wikipedia), shots and other detailed stats.
- **Squad membership** counts line-up entries only, so it is a lower bound (unused substitutes aren't listed).
- **Grounds**: names and home-ground periods come from home matches; locations, opening dates and capacities are `unknown`.

## Conflicts found and how they were handled

- 54 players: the debut date in the profile text differs from their first listed match. The first match is used.
- 220 matches: the player page credits more goals than the line-up shows (early line-ups lack goal minutes). The player page figure is used.
- Captains page links Stan Pearson to a page that doesn't exist; matched to his actual page.
- Shared Charity Shields: 1965-66, 1967-68, 1977-78, 1990-91 are flagged.
