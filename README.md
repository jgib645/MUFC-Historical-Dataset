# MUFC Historical Dataset

A historical dataset of Manchester United players and club history, from Newton Heath LYR (1878) to the present.

Historical data in this project is drawn with thanks from [MUFCInfo](https://www.mufcinfo.com), an independent archive of Newton Heath and Manchester United history. Crediting MUFCInfo is the condition of the site owner's permission, so please credit MUFCInfo whenever you use this dataset.

## Using the data

Start with [`release/`](release/README.md): the dataset in themed packages (matches, players, staff, ownership and finance, club history), each as CSV and Parquet, plus one SQLite file, a match modelling table and player network edge lists. Read [`release/DATASHEET.md`](release/DATASHEET.md) for sources, coverage gaps and leakage warnings, and cite the dataset with [`CITATION.cff`](CITATION.cff).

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
