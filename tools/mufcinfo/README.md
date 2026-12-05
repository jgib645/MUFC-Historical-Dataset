# MUFCInfo build scripts

Scripts that build the published CSVs in `data/published/` from MUFCInfo pages.
MUFCInfo (https://www.mufcinfo.com/) gave permission on 2026-11-21 to use its data,
on condition that it is credited (see `docs/SOURCES_PERMISSIONS.md`).

| Step | Script | What it does |
|---|---|---|
| 1 | `fetch_players.sh` | Fetches every A–Z player archive page listed on the 26 letter pages, one at a time with a 3–4 second pause. Skips pages already cached. Paths excluded by MUFCInfo's robots.txt are not requested. |
| 2 | `parse_players.py RAW_DIR OUT_JSONL` | Turns each cached player page into one JSON record (profile fields, season table, match list, finals, penalties, own goals, red cards). |
| 3 | `build.py REPO_DIR WORK_DIR OUT_DIR` | Builds every table, validates each row against the pydantic models in `src/schema/`, writes `sources.csv` and a `_build_report.json` of conflicts for review. |
| 4 | `make_view.py MINE_DIR MATCH_DIR OUT_JSON` | Collects the first 10 rows of each table for the sample view. |

Environment variables for `build.py`:

- `MUFC_RAW_DIR`: the cached pages (letter pages, player pages, misc pages).
- `MUFC_MATCH_DIR`: the match register CSVs (`mufc_matches.csv` etc.) from the Part 7 build.
- `MUFC_LINEUPS`: the match line-up file (`mufcinfo_matches.jsonl`) from the Part 7 build. Several files can be given, separated by `:` (for example the base file plus `mufcinfo_matches_supplement.jsonl` from `tools/supplementary_matches/`).

Only matches that are `played` or `awarded` and `counts_as_competitive` count toward club records (competition progress, home grounds).

## Derivation rules (rule ids in `sources.csv`)

- `LINEUP_SUM_v1`: per player, season and competition, appearances / starts / substitute appearances / goals / red cards are summed from match line-ups. Where a player page records more goals in a match than the line-up shows (early line-ups lack goal minutes), the player page's figure is used.
- `SEASON_FROM_COMPETITION_SUM_v1`: season rows sum the competition rows.
- `SQUAD_FROM_LINEUPS_v1`: matchday squad inclusions = line-up entries (a lower bound; unused substitutes are not listed).
- `PROGRESS_FROM_LAST_MATCH_ROUND_v1`: cup stage reached = the round of the club's last match in that competition and season.
- `HONOR_FROM_TITLE_AND_APPEARANCE_v1`: a player gets an honours row when the trophy room lists the title and the player appeared in that competition that season.
- `HOME_GROUND_FROM_MATCH_RUNS_v1`, `GROUND_NAME_FIRST_HOME_MATCH_v1`: home-ground periods and names from runs of home matches.
- `LEAGUE_PARTICIPANTS_FROM_GAMES_v1`: league size = games played / 2 + 1.

## Wikipedia cross-check (owner request 2026-12-05)

| Step | Script | What it does |
|---|---|---|
| 5 | `fetch_wiki_seasons.sh`, `fetch_wiki_players.sh` | Fetch the Manchester United season pages and every player article they link to, from `/wiki/` only (robots.txt disallows `/w/` and `/api/`), one request a second. |
| 6 | `parse_wiki.py WIKI_DIR OUT_JSONL` | Reads season "Squad statistics" tables, player club-career tables (Manchester United first-team rows only) and national-team tables. |
| 7 | `build_wiki.py REPO_DIR WIKI_JSONL OUT_DIR` | Run after `build.py`. Writes `external_player_season_stats.csv` (dataset 32), `data/review/wiki_comparison.csv` (every player-season-group where Wikipedia and MUFCInfo differ), and replaces biography caps with Wikipedia national-team totals (`INTL_FROM_WIKIPEDIA_YEAR_TABLE_v1`). |

`build_wiki.py` also uses Wikipedia as a secondary source in the main tables (owner ruling 2026-12-05: MUFCInfo stays the authority). It never overwrites a MUFCInfo value. It fills season yellow cards in `mufc_seasonal_stats.csv`, marks MUFCInfo player-seasons `corroborated` in `sources.csv` where Wikipedia's season totals agree, and records `conflict_status` = `resolved` (MUFCInfo kept) where they differ. Where Wikipedia names a different club captain, the note goes in `captaincy_notes`.

Wikipedia text is CC BY-SA; figures are credited to Wikipedia in `sources.csv`.

Not used: Transfermarkt (its robots.txt disallows Claude's crawlers).
