# Manchester United Historical Dataset (MUFC)

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25138976.svg)](https://doi.org/10.5281/zenodo.25138976)

A historical dataset of Manchester United Football Club (MUFC), from Newton Heath LYR (1878) to the present: football (soccer) statistics for every match, player, manager and owner. It covers match results and line-ups in the Football League, Premier League, FA Cup, League Cup and European competition, player statistics, transfers, honours, ownership, finance and club history, packaged for sports analytics, machine learning and network analysis.

Historical data in this project is drawn with thanks from [MUFCInfo](https://www.mufcinfo.com), an independent archive of Newton Heath and Manchester United history. Crediting MUFCInfo is the condition of the site owner's permission, so please credit MUFCInfo whenever you use this dataset.

## About this project

My purpose in this project was to create the largest publicly available dataset on the history, players and ownership of Manchester United Football Club.

While studying Applied Data Science at MIT, I wanted to answer questions such as:

- *Who were the greatest players in the club's history?*
- *Which title winning squad was the best?*
- *Have certain ownership interests helped or hurt the club's performance on the pitch?*

Fans have anecdotal evidence to support their beliefs, but I wanted to see what the data said, using machine learning, network analysis and other data science methods. No comprehensive dataset existed, so I created my own with the help of many contributors and archives, credited in the datasheet.

**Share your work.** If you use this dataset, I'd love to hear how you used it and what insights you gained from your analysis. Please open an issue or discussion on this repository, and cite the dataset using the citation file. GGMU

— Jeff Gibson

## How to cite

Gibson, J. (2026). *Manchester United Historical Dataset (MUFC): Newton Heath and Manchester United football statistics, 1878 to present* (Version 1.0.0) [Data set]. Zenodo. https://doi.org/10.5281/zenodo.25138976

Please also credit [MUFCInfo](https://www.mufcinfo.com). The citation file [`CITATION.cff`](CITATION.cff) has the same details; GitHub's "Cite this repository" button reads it.

## Using the data

Start with [`release/`](release/README.md): the dataset in themed packages (matches, players, staff, ownership and finance, club history), each as CSV and Parquet, plus one SQLite file, a match modelling table and player network edge lists. Read [`release/DATASHEET.md`](release/DATASHEET.md) for sources, coverage gaps and leakage warnings, and cite the dataset with [`CITATION.cff`](CITATION.cff).

## Assists and future updates

Assists were not recorded for most of the club's history, and no source I'm allowed to use has a complete list. So I am building part of the assist data myself, by personally watching match videos (MUTV goal highlights and other match footage) and recording who set up each goal, using the written definition in [`tools/assists/GOAL_ASSISTS.md`](tools/assists/GOAL_ASSISTS.md). There are a lot of videos to watch, so assist coverage is incomplete: a goal without an assist row is unknown, not unassisted, and season or career assist totals are not given.

I'll update the dataset occasionally with more historical assist data and with current-season data. Each update is listed in [`CHANGELOG.md`](CHANGELOG.md) and published as a new release, so please cite the version you used.

## Status

6,637 matches (1880 to 2026), 1,059 players (988 official and 71 wartime-only guests), 72,932 line-up rows, staff, ownership and finance tables are built and merged. See [`PROJECT_STATE.md`](PROJECT_STATE.md) for open decisions.

## Layout

| Path | Contents |
|---|---|
| `docs/SPEC.md` | Requirements |
| `docs/EXECUTION_PLAN.md` | Stage definitions and working rules |
| `docs/DATA_DICTIONARY.md` | Field-level definitions for every table |
| `docs/INDEX.md` | Section-to-line map for the long documents |
| `src/schema/` | Pydantic models for each table |
| `tests/` | Schema tests (`pytest tests/`) |
| `release/` | Research release: themed packages (CSV, Parquet, SQLite), research extracts, datasheet |
| `data/published/` | Tables as the build scripts write them (the release copies these) |
| `tools/` | Build scripts for each part; `tools/release/build_release.py` builds `release/` |
| `data/inputs/` | Owner's seasonal titles workbook (unvalidated draft) |
| `CHANGELOG.md` | What changed in each version, and what later updates will add |
| `tools/kaggle/` | Script and metadata to publish the release on Kaggle |
| `AGENTS.md` | Standing instructions for AI agents working on the project |

## Sources

MUFCInfo.com, used with the site owner's permission, is the primary source; Wikipedia, mufc1878.com and Companies House fill gaps (see `release/DATASHEET.md` and `docs/SOURCES_PERMISSIONS.md`).

## Licence

- **Data and documentation** (`release/`, `data/`, `docs/`): [CC BY 4.0](LICENSE). Credit this dataset and MUFCInfo.
- **Code** (`tools/`, `src/`, `tests/`): [MIT](LICENSE-CODE).

## Running the tests

```
pip install -r requirements.txt
python tools/release/build_release.py   # after any change to data/published/
pytest tests/
```
