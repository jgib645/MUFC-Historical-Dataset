# MUFC Historical Dataset

A historical dataset of Manchester United players and club history, from Newton Heath LYR (1878) to the present.

## Status

Design stage. The schema and data dictionary (Stage 1) are owner-approved; no player or match data has been collected yet. See [`PROJECT_STATE.md`](PROJECT_STATE.md) for the current stage and open decisions.

## Layout

| Path | Contents |
|---|---|
| `docs/SPEC.md` | Requirements |
| `docs/EXECUTION_PLAN.md` | Stage definitions and working rules |
| `docs/DATA_DICTIONARY.md` | Field-level definitions for every table |
| `docs/INDEX.md` | Section-to-line map for the long documents |
| `src/schema/` | Pydantic models for each table |
| `tests/` | Schema tests (`pytest tests/`) |
| `data/inputs/` | Owner's seasonal titles workbook (unvalidated draft) |
| `AGENTS.md` | Standing instructions for AI agents working on the project |

## Sources

MUFCInfo.com (with the site owner's permission) is the planned primary source for historical data. Historical data in this project is drawn with thanks from [MUFCInfo](https://www.mufcinfo.com), an independent archive of Newton Heath and Manchester United history; crediting MUFCInfo is the condition of that permission (see `docs/SOURCES_PERMISSIONS.md`).

## Running the tests

```
pip install -r requirements.txt
pytest tests/
```
