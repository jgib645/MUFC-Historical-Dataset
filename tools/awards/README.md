# Individual awards build (Part 11, datasets 33–36)

Builds `mufc_award_types.csv`, `mufc_individual_awards.csv`, `mufc_player_of_the_match.csv` and
`mufc_award_coverage.csv` in `data/published/`. Field definitions: `docs/DATA_DICTIONARY.md` Part 11.

| Step | Script | What it does |
|---|---|---|
| 1 | `fetch_wiki_pages.sh wiki_pages.txt` | Fetches each award list page from `https://en.wikipedia.org/wiki/` (robots.txt allows `/wiki/`; `/w/` and `/api/` are not used), one a second. Titles that 404 are skipped (several guessed titles do not exist). |
| 2 | `list_finals.py MATCHES_CSV finals.json` | Lists every United final in `mufc_matches.csv` with candidate Wikipedia article titles. |
| 3 | `fetch_finals.py finals.json DIR`, `parse_finals.py finals.json DIR` | Fetches each final's article and reads the infobox "Man of the Match" rows. |
| 4 | MUFCInfo | `player_of_the_year.html` (Sir Matt Busby Player of the Year) and `ballon-dor-winners.htm` fetched once from mufcinfo.com. |
| 5 | `build_awards.py REPO WIKI_DIR FINALS_DIR POTY_HTML MATCHES_CSV LINEUPS_JSONL FINALS_JSON OUT_DIR` | Builds and writes the four CSVs plus `awards_build_report.json`. No network. |

`catalogue.py` lists every award (dataset 33). `specs.py` says which Wikipedia table holds each award and which
columns to read. `wikitables.py` expands row and column spans.

Rules used:

- External awards: a row is kept when the source's club column names Manchester United. Career honours
  (halls of fame, PFA Merit, FWA Tribute, BBC Lifetime) are kept for anyone in `mufc_players.csv` or
  `mufc_staff.csv`, with `while_at_club` set from their United seasons or staff tenures.
- Players are linked by the Wikipedia article title (via `external_player_season_stats.csv`), then by name.
- Calendar-year awards take the season ending in that year (`AWARD_YEAR_TO_SEASON_ENDING_v1`).
- MUFCInfo match notes: a "MOTM" sentence is linked to the United line-up player named next to it;
  when the note only says "… & is MOTM", the nearest United player named before it is used and the row is flagged.

Raw pages used for the 2026-12-05 build: `/mnt/project-files/raw_cache/awards_pages_2026-12-05.tar.gz`.
Credit: MUFCInfo (permission 2026-11-21) and Wikipedia (CC BY-SA).
