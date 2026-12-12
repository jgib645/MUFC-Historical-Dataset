# Manchester United Historical Dataset (MUFC): research release

Newton Heath LYR and Manchester United F.C., from the first recorded match on 20 November 1880 to 2 December 2026, organised into themed packages for research use. Each table comes as CSV and Parquet. All tables are also in one SQLite database.

Historical data in this release is drawn, with thanks and with permission, from **[MUFCInfo](https://www.mufcinfo.com)** (Mark Graham), an independent archive of Newton Heath and Manchester United history. Crediting MUFCInfo is the condition of that permission, so please credit MUFCInfo as well as this dataset when you use it (see `CITATION.cff` at the repository root; DOI [10.5281/zenodo.25138976](https://doi.org/10.5281/zenodo.25138976)).

Read [`DATASHEET.md`](DATASHEET.md) before you analyse anything. It explains what is covered, what is missing, and which fields would leak the result into a prediction model.

**Version and updates.** This is version 1.0. Goal assists are partial: part of the assist data is being established by the maintainer personally watching match videos (`video_review`), and that work is ongoing (see `notes/README_ASSISTS.md`). The dataset will be updated periodically with more historical assists and current-season data; changes are listed in `CHANGELOG.md` at the repository root.

## Packages

| Folder | Contents |
|---|---|
| `matches/` | 6,637 matches (6,203 official), 72,932 player line-up rows, staff in charge, captains, winning goals, partial goal assists, opponents |
| `players/` | Player records, competition and season statistics, honours, finals, captaincy, international careers, transfers, wages, individual awards |
| `staff/` | Managers, coaches and executives with dated tenures |
| `ownership_finance/` | Ownership periods, owners, shareholdings, finance events, annual debt, share listings, share capital, prices, market value, dividends and payouts to owners (GBP, nominal) |
| `club_history/` | Seasons, club names, grounds, competition progress, dated club events |
| `reference/` | Competition, nation and team code lists |
| `provenance/` | Source observation register and open review lists |
| `research/` | Match modelling table and network edge lists (see below) |
| `mufc_dataset.sqlite.gz` | Every table above in one SQLite file (gunzip it first; about 58 MB unpacked) |
| `manifest.csv`, `TABLES.md` | Every table with its package, row count, primary key and CSV checksum |
| `notes/` | Build reports and the per-build READMEs for each part of the data |

Each package has `csv/` and `parquet/` subfolders with the same tables. The CSVs are exact copies of `data/published/`, where the project's build scripts write. Parquet and SQLite carry the same values with types: integers, decimals, true/false, and ISO dates where every value in a column is a full date.

## Shared keys

Tables join on stable identifiers that are never renumbered.

| Key | Format | Defined in |
|---|---|---|
| `match_id` | `M00001` | `matches/mufc_matches` |
| `canonical_player_id` | `P00001` | `players/mufc_players` |
| `season_id` | `1886-87` | `club_history/mufc_seasons` |
| `staff_id` | `S00001` | `staff/mufc_staff` |
| `ownership_period_id` | `OP01` | `ownership_finance/mufc_ownership_periods` |
| `opponent_id` | `OPP0001` | `matches/mufc_opponents` (one row per name; renamed clubs share one id) |
| `competition_code` | `FA_CUP` | `reference/competitions` |

Join on `match_id`, not on the date: two dates have two matches each.

## Official matches only, unless you choose otherwise

Only official matches count toward records. Every match carries `match_category` (official, wartime, friendly, preseason, expunged, void, abandoned) and `counts_as_competitive` (true only for official). Wartime, friendly and pre-season matches are kept so you can include them on purpose. The Charity or Community Shield and the UEFA Super Cup count as official. In SQLite, the views `official_matches` and `match_model_official` apply the filter for you.

`mufc_players.player_scope` separates the 988 `official` players from 71 `wartime_only` guests who appear only in wartime scorer records (`players/mufc_wartime_players` has their details). Filter on `player_scope = 'official'` for official player statistics.

## Research extracts (`research/`)

| Table | One row is | Notes |
|---|---|---|
| `match_model` | One match | Pre-match features only, plus outcome columns prefixed `target_` |
| `player_coappearance_edges` | One pair of players who appeared in the same match | Undirected, `player_id_a` < `player_id_b`; weights for all, official and both-started matches |
| `player_manager_edges` | One player and one manager in charge when he played | Appearances, starts and goals under that manager |
| `player_nodes`, `manager_nodes` | One player or manager | Node attributes for the two networks |

The match modelling table holds only what was known at kick-off: competition, round, venue, opponent, ownership period, the manager in charge and his record so far, rest days, form over the last 5 and 10 official matches, season record so far, head-to-head record, and starting XI experience and age. Form, head-to-head and manager records count official matches only. The `target_` columns are outcomes; never use them as features. Its column definitions are in `docs/DATA_DICTIONARY.md` Part 14.

## Quick start

```python
import pandas as pd

matches = pd.read_parquet("release/matches/parquet/mufc_matches.parquet")
official = matches[matches.counts_as_competitive]

model = pd.read_parquet("release/research/parquet/match_model.parquet")
features = model[model.counts_as_competitive].filter(regex="^(?!target_)")
```

```sql
-- gunzip release/mufc_dataset.sqlite.gz, then:
SELECT s.full_name, COUNT(*) AS matches
FROM official_matches m
JOIN mufc_match_staff ms ON ms.match_id = m.match_id AND ms.in_charge_of_team = 1
JOIN mufc_staff s ON s.staff_id = ms.staff_id
GROUP BY s.full_name ORDER BY matches DESC LIMIT 5;
```

## Rebuilding

The release is generated. Run the part builders under `tools/` first, in the order their READMEs give, then:

```
pip install -r requirements.txt
python tools/release/build_release.py
pytest tests/
```

The wartime guest-player build must run after the MUFCInfo players-table rebuild, or its player rows are dropped; the release build runs last and only reads `data/published/`. It stops if `data/published/` has a table that `tools/release/packages.py` does not assign to a package.

## Licence

Data and documentation: [Creative Commons Attribution 4.0 International](../LICENSE) (CC BY 4.0). The build code in `tools/`, `src/` and `tests/` is under the [MIT licence](../LICENSE-CODE). Attribution means citing this dataset and crediting MUFCInfo. Some text columns quote short passages from their sources (for example `source_quote`); those passages stay under their sources' own terms, and Wikipedia text is CC BY-SA.
