# Player and club history build: review notes (2026-12-04)

Source: MUFCInfo (credit required). Build details: `tools/mufcinfo/README.md` in PR 4. Full conflict list: `build_report.json` beside this file.

## Questions for you

1. **Approve Part 8 (PR 1, proposals P-8-1 to P-8-12)**: club identities, grounds, home grounds, club events, seasons. The tables are built to that draft.
2. **Approve a new table, `mufc_match_appearances.csv`** (one row per player per match: starter or substitute, shirt, goals, sent off, minute on). It is not in the data dictionary yet.
3. **Your titles workbook**: Community Shield years look like calendar years and don't match the trophy room in 19 places; Premier League titles are listed under "Division One". Should the trophy room be treated as the authority?
4. **1908 Charity Shield**: the replay was on 1908-08-29. The match register puts it in 1907-08; the trophy room says 1908/09. Which season should it count in?
5. **Maguire co-captaincy** is footnoted on MUFCInfo without dates, so it is not encoded. Do you have dates?
6. **Club identities**: start and end dates of Newton Heath LYR / Newton Heath / Manchester United and the 1902 renaming need a second source (Wikipedia and Companies House are blocked here).

## Known limits

- **Transfermarkt not used**: its robots.txt bans Claude's crawlers. So there are no transfer fees, market values or minutes played.
- **International careers**: only caps stated in MUFCInfo biographies (66 rows, low confidence). No debuts, goals or tournaments.
- **4 matches missing** from the match register (MUFCInfo pages returned 404: 1897-01-16, 1900-01-21, 1962-10-20, 1969-02-08). Player pages list some of these under a date one day earlier. Example effect: Bobby Charlton shows 756 apps, not 758.
- **Not collected** (status `not_tracked`): minutes, assists, cards other than reds, shots and other detailed stats.
- **Squad membership** counts line-up entries only, so it is a lower bound (unused substitutes aren't listed).
- **Grounds**: names and home-ground periods come from home matches; locations, opening dates and capacities are `unknown`.

## Conflicts found and how they were handled

- 54 players: the debut date in the profile text differs from their first listed match. The first match is used.
- 220 matches: the player page credits more goals than the line-up shows (early line-ups lack goal minutes). The player page figure is used.
- Captains page links Stan Pearson to a page that doesn't exist; matched to his actual page.
- 2 own goal / penalty entries have no matching appearance (Quixall 1962-10-24 penalty, Heaven 2026-01-07 own goal).
- Shared Charity Shields: 1965-66, 1967-68, 1977-78, 1990-91 are flagged.
