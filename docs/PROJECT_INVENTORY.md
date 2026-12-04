# Project Inventory — Stage 0

Date: 2026-10-25 (America/Chicago). Prepared per `EXECUTION_PLAN.md` Stage 0 (L192–239) and `INDEX.md`.
Method: full recursive directory listing (Step A), followed by targeted reads of every file described below. Every entry in this document either appears in the Step A listing or was opened directly; prior-session notes were treated as untrusted and checked against disk (see Discrepancy Ledger).

Git state at start of stage: repository present, HEAD `19f1795` ("Add agent docs, archive old docs, quarantine diagnostic scripts"), parent commit `262b603` ("Snapshot: state before foundation repair", 2026-10-25), working tree clean. No files were moved, renamed, or deleted during this stage; the only file created is this one.

## 1. Top-level layout

| Path | Type | Role |
|---|---|---|
| `.git/` | dir | Version control (in place since 2026-10-25) |
| `.gitignore` | file | Ignores `__pycache__/`, `.pytest_cache/`, `*.pyc`, `.venv/`, `logs/*.log`. `data/` is tracked. |
| `AGENTS.md` | file | Standing agent rules (~45 lines). L40: commit after each completed step once VC exists; L41: run tests as `pytest tests/` from repo root, never bare `pytest`. |
| `PROJECT_STATE.md` | file | State notes seeded from the pre-repair audit. Several claims are stale (see Discrepancy Ledger). |
| `schema.py` | file | **Orphaned legacy schema** (95 lines) — superseded by `src/schema/models.py`; not imported anywhere in the repo. |
| `tools/make_index.py` | file | Regenerates `docs/INDEX.md` after document edits (per `REVIEW_NOTES.md` §2). |
| `config/` | dir | Single file: `settings.yaml`. |
| `data/` | dir | Raw captures, checkpoints; no processed output yet. |
| `docs/` | dir | Authoritative spec, execution plan, index, review notes, this inventory. |
| `logs/` | dir | Three plain-text logs from earlier scraper runs (gitignored). |
| `src/` | dir | Package: `schema/` populated; `scrapers/` prototype scripts; four empty placeholder subdirs. |
| `tests/` | dir | One test module (`test_schema.py`) + path-setup files. |
| `_archive/` | dir | Pre-repair originals of the spec and plan. |
| `_diagnostics/` | dir | 10 quarantined diagnostic scripts (not part of the package). |
| `__pycache__/`, `.pytest_cache/` | dirs | Stale bytecode / pytest cache artifacts (gitignored). |

## 2. File inventory by area

### Root

- **AGENTS.md** — read in full. Process rules for all stages: staged execution, commit cadence, test invocation, cleanup recommendations only ("do not move, rename, or delete any file" without authorization).
- **PROJECT_STATE.md** — read in full. Pre-repair state notes. Verified claims marked in the Discrepancy Ledger below; its known-defect note on the minutes parser is confirmed (see §6).
- **schema.py** (95 lines) — legacy Pydantic models: `PlayerProfile`, `SeasonalStatRecord` (raw `total_mins` string with digit-strip validator, computed `total_red_cards`/`calculated_starts`), `CareerSummary`. Uses pydantic v2 `ConfigDict` plus deprecated `@validator`/`root_validator` imports. **No code or test imports it** (grep for `import schema` / `from schema import`: zero matches). Disposition is a later-stage decision; recommended: archive to `_archive/` once the Stage 1B schema consolidation lands.
- **tools/make_index.py** — listed in Step A; role established by `REVIEW_NOTES.md` §2 (regenerates INDEX.md). Not executed during this stage.

### src/

- **src/__init__.py**, **src/schema/__init__.py** — package markers; `schema/__init__.py` is an empty file.
- **src/schema/models.py** — the current typed schema module. Exports (proven by test imports): `SeasonStatRecord`, `StatValue`, `DataStatus`, `Precision`. Behavior verified by running the suite: minutes parsing handles `"1h 23m"` → 83 EXACT, `"90+"` → LOWER_BOUND, invalid strings (`abc`, `12x`, `-5`) → DISPUTED; red-card aggregation sums second-yellow + straight-red with UNKNOWN when inputs missing. **Known defect (confirmed by test run):** raw minutes `"0"` yields `DataStatus.DERIVED`; the spec's missing-vs-zero semantics and the test expect `KNOWN_ZERO`. This is the single failing test (`test_minutes_parsing[0-0-known_zero-exact]`) and matches the defect flagged in PROJECT_STATE; REVIEW_NOTES §5 schedules its fix for Stage 1 Part 1B.
- **src/scrapers/** (no `__init__.py`):
  - `transfermarkt_scraper.py` — prototype scraper underpinning the connection tests below.
  - `simple_test.py` — homepage smoke test; produced `logs/simple_test.log` and `data/raw/homepage.html`.
  - `test_connection.py` — team-page probe; produced `logs/test_connection.log` and `data/raw/test_page.html` (the Transfermarkt 404 error page).
- **Empty placeholder subdirs:** `src/models/`, `src/parsers/`, `src/pipeline/`, `src/utils/` — no files at all. Recommended for removal or population as their domains arrive in Stage 1; no action taken now.

### data/

- **data/checkpoints/player_index.json** — opened: content is exactly `[]`. No players have ever been collected (consistent with `scraping.log` "Successfully scraped 0 players").
- **data/raw/homepage.html** (~3,915 lines) — genuine Transfermarkt Manchester United homepage HTML captured by the simple test; real page content.
- **data/raw/test_page.html** (~783 lines) — "Error | Transfermarkt" 404 page saved by `test_connection.py` when probing a team URL.
- **data/processed/** — empty directory (no processed output exists yet).
- **Seasonal titles dataset: FOUND, owner-built draft, unvalidated.** `data/inputs/seasonal_titles_original.xlsx` (~113 KB; content last modified 2026-10-22 per the Step A listing). Owner ruling (2026-10-25): this is the SPEC §2.3 existing seasonal titles dataset — the owner's own in-progress workbook, so it is treated as an unvalidated draft. `REVIEW_NOTES.md` Q8-1 ("Where is the existing seasonal titles dataset?") resolves to FOUND; content validation against SPEC §2.3 is deferred (open decision 1). Read-only inspection on 2026-10-25 with openpyxl 3.1.5 from the bundled runtime (nothing installed); the file was not modified, converted, or copied.
  - **Sheets:** `Titles`, `Academy_Grads`, `Players`.
  - **`Titles` sheet** — the §2.3 input; header row is row 1. Only columns A–C carry names: `Weight`, `Titles`, `Years`; the remaining 20 columns (D–W) are unnamed and hold further winning years, so each data row is one competition/era plus a list of winning seasons (years stored as text). Row count: max_row 19; 17 non-blank data rows (rows 2–19); row 14 entirely blank; trailing empty cells terminate each year list; no merged ranges; no fully-blank columns. Competitions in rows 2–13: Football League Division One, UEFA Champions League, FA Cup, League Cup, FA Community Shield, UEFA Europa League, UEFA Super Cup, FIFA Club World Cup, Intercontinental Cup, UEFA Cup Winners' Cup, Football League Division Two, FA Youth Cup; era labels in rows 15–19 (Pre-WWII Era … Post SAF Era). First five data rows: `100 | FOOTBALL LEAGUE DIVISION ONE | 1908, 1911, 1952, 1956, …` (continuing through 2013); `100 | UEFA Champions League | 1968, 1999, 2008`; `80 | FA Cup | 1909, 1948, 1963, 1977, …` (through 2024); `60 | League Cup | 1992, 2006, 2009, 2010, 2017, 2023`; `20 | FA COMMUNITY SHIELD | 1908, 1911, …` (through 2016). Seasons present across all 81 year cells: **first 1908** (Division One row), **last 2024** (FA Cup row).
  - **`Academy_Grads` sheet** — header row 1: `No.`, `Player`, `Debut date`, `Opponents`, `Age at debut`, `Total appearances` (headers padded with no-break spaces). Row count: max_row 259; 258 data rows (rows 2–259), numbered descending from 258. Values are mostly text with `\xa0` padding; some debut dates stored as real datetimes — all 258 parse as `d Month YYYY`. Debut span: **1931-12-05** (row 259) to **2026-02-07** (row 2). Rows 2–6 show `Total appearances` = `TBC`. No blank rows within the data span; no merged ranges.
  - **`Players` sheet** — row 1 is a single-cell note ("Man Utd have played 11 games so far and achieved a points average of 0.91 points per game."); rows 2–3 are view labels `Compact` / `Detailed`; the actual column headers sit on row 4: `#`, `Image`, `Player`, `Age`, `Nat.`, `In squad`, `Apps`, `Goals`, `Assists`, `YC`, `2YC=RC`, `RC`, `Sub-on`, `Sub-off`, `%PG`, `Total_Mins`. Row count: max_row 81; 78 non-blank data rows; a current-squad table grouped by position (column A merged vertically); 434 merged ranges in total; blank rows at 46 and 80. This sheet is a squad-stats snapshot, not a seasonal-titles input.

Audit trail: the original owner filename search under C:\Users\JHG\Solstice_Lab (patterns *title*, *honor*, *honour*, *trophy*, *champion* over csv/xlsx/xls/json/parquet) found only unrelated Jupyter and ComfyUI files — that search preceded the owner's ruling naming this file.

### config/

- **config/settings.yaml** (25 lines) — scraper/data-path/logging/api placeholder settings (`transfermarkt.co.uk` base URL, delay 3–7 s, `logs/dataset.log`, empty fallback list). **No code reads this file** (grep across all `.py`: zero consumers), and some values are stale relative to disk (e.g., `logs/dataset.log` does not exist; actual logs are `scraping.log`, `simple_test.log`, `test_connection.log`).

### docs/

- **docs/SPEC.md** (1,237 lines) — authoritative spec. Stage 0 read the sections listed by PLAN: §1 scope (NH LYR → present; ≥ 1 competitive senior appearance; missing stats ≠ exclusion), §2.3 Titles Won (existing seasonal titles dataset is a reusable project input; distinguish member / recorded appearance / final appearance / final goal-assist; no invented eligibility rules; flag uncertain associations), §2.7 captaincy (field list for `mufc_seasonal_captaincy.csv`, incl. `was_club_captain` Yes/No/Unknown, acting-captain fields and scope rules), §5.4 inventory existing data before re-collecting.
- **docs/EXECUTION_PLAN.md** (1,024 lines) — staged gates; Stage 0 spec read in full (L192–239); §8 completion-report format (L919–966).
- **docs/INDEX.md** — section → line-range index for SPEC and PLAN; used to scope all document reads.
- **docs/REVIEW_NOTES.md** (69 lines) — records the foundation repair: renames into `docs/`, formatting fixes, substantive spec edits (captaincy added to §4.1, §13, §15, §16), and 3 questions for the owner; Q8-1 (titles dataset) has since been resolved by the owner's ruling of 2026-10-25 — found at `data/inputs/seasonal_titles_original.xlsx`. Confirms the KNOWN_ZERO fix is scheduled for Stage 1 Part 1B.
- **docs/PROJECT_INVENTORY.md** — this file (created by Stage 0).

### tests/

- **tests/conftest.py** — inserts `os.getcwd()` into `sys.path` (hence tests must run from repo root, per AGENTS.md L41).
- **tests/sitecustomize.py** — duplicate path hack with a hard-coded absolute repo path; redundant given conftest. Cleanup candidate only.
- **tests/test_schema.py** (61 lines) — 10 tests: minutes parsing (5 parametrized cases), invalid minutes (3), red-card aggregation (2). See §6 for the verified run result.

### logs/

- **logs/scraping.log** — 2026-10-22 run; "Successfully scraped 0 players" — consistent with empty `player_index.json`.
- **logs/simple_test.log** — homepage fetch OK (HTTP 200), saved to `data/raw/homepage.html`.
- **logs/test_connection.log** — team-page URL returned 404, title "Error | Transfermarkt", HTML (~61.5 KB) saved to `data/raw/test_page.html`.

### _archive/ and _diagnostics/

- **_archive/Spec.md**, **_archive/OPENCODE_EXECUTION_PLAN.md** — pre-repair originals (renamed/archived by commit `19f1795` per REVIEW_NOTES §2).
- **_diagnostics/** — 10 quarantined scripts: `check_site.py`, `import_site.py`, `sitecustomize.py`, `test_import*.py`, `tmp_*.py`, plus a `__pycache__/` whose pyc files are tagged `pytest-9.1.1` (evidence these were run under pytest at some point). Kept in place; recommend retention until Stage 2 source-reconnaissance decides, no deletion without approval.

### Caches and generated artifacts

- **__pycache__/** (root) — stale bytecode, gitignored.
- **.pytest_cache/** — contains a pre-existing anomaly: `.pytest_cache/v/cache` exists as a regular file instead of the expected directory, so pytest emits WinError 183 cache warnings on every run. Warnings only; no effect on test results. Safe to clear the whole gitignored directory if desired (recommendation only).

## 3. Captaincy inspection result (Stage 0 requirement)

Repo-wide search for captaincy-related strings (`captain`, `armband`) across all files: matches exist **only** in `docs/SPEC.md` (§2.7 design and related sections) and `PROJECT_STATE.md` (audit references). No code, schema field, adapter, dataset record, test, or log equates armband with season-level captaincy.

| Existing work | Classification |
|---|---|
| SPEC §2.7 captaincy design (`mufc_seasonal_captaincy.csv`, `was_club_captain` Yes/No/Unknown, acting ≤ captain scope, missing ≠ zero) | **REUSE** — authoritative target design for Stage 1 |
| Existing implementation (models, adapters, records, tests) | None exists in the repo — nothing to ADAPT or REPLACE; implementation status **UNASSESSED** by absence, with no conflicting prior assumptions found anywhere |

## 4. Discrepancy ledger (notes vs disk)

| # | Claim / note | Disk evidence | Status |
|---|---|---|---|
| 1 | PROJECT_STATE: stray scripts sit "in repo root" | They are quarantined under `_diagnostics/` (commit `19f1795`) | Stale — resolved by the repair commit |
| 2 | PROJECT_STATE: "no version control at time of audit" | Git repo exists with commits `262b603`, `19f1795`; tree clean | Stale — VC added after the audit (REVIEW_NOTES §7 step 1) |
| 3 | Prior-session notes: `src/models.py`, `tests/test_models.py`, `tests/test_scrapers.py`, `config/source_config.json`, `data/mufc_players.csv` | None of these exist anywhere in the Step A listing | Stale — pre-repair state, superseded by current disk |
| 4 | PROJECT_STATE: "`player_index.json` is empty" | Opened file; content exactly `[]` | **Confirmed** |
| 5 | PROJECT_STATE: root `schema.py` (old) and `src/schema/models.py` (new) both exist | Both present; root copy orphaned (no importers) | **Confirmed**, with the orphan detail added |
| 6 | SPEC §2.3: an existing seasonal titles dataset is available as reusable input | Located after inventory close-out, per owner ruling of 2026-10-25: `data/inputs/seasonal_titles_original.xlsx` (owner-built draft) | **Superseded — FOUND**; unvalidated draft pending §2.3 validation; REVIEW_NOTES Q8-1 resolved |

## 5. Cleanup candidates (recommend only — nothing moved, renamed, or deleted)

1. Root `schema.py` → archive to `_archive/` after Stage 1B schema consolidation (it is imported nowhere).
2. Empty dirs `src/models/`, `src/parsers/`, `src/pipeline/`, `src/utils/` → remove or populate as their domains arrive in Stage 1.
3. `tests/sitecustomize.py` → redundant duplicate of `conftest.py`'s path setup; removable.
4. `.pytest_cache/v/cache` regular-file anomaly → clear the gitignored `.pytest_cache/` directory if desired (warnings only).
5. `_diagnostics/` scripts → keep quarantined; decide retention during Stage 2 source reconnaissance.

## 6. Test and runtime evidence

- Suite run from repo root: `pytest tests/ -v` — Python 3.14.0, pytest 9.1.1 — **10 collected, 9 passed, 1 failed** in 0.21 s.
- Sole failure: `test_minutes_parsing[0-0-known_zero-exact]` — model returns `DataStatus.DERIVED` for raw minutes `"0"` where the test (and SPEC missing-vs-zero semantics) expect `KNOWN_ZERO`. Consistent with the known defect flagged in PROJECT_STATE and scheduled for Stage 1 Part 1B (REVIEW_NOTES §5).
- All other tests pass: exact integer, `1h 23m` → 83 EXACT, `90+` LOWER_BOUND, None → UNKNOWN, invalid inputs → DISPUTED, red-card aggregation present/missing.

## 7. Readiness assessment and recommended next actions

**Ready for Stage 1.** The repo is clean under version control; documents are repaired, indexed, and stage-scoped; one typed schema module exists with a verified 9/10 test pass rate; the §2.3 titles input is now located (`data/inputs/seasonal_titles_original.xlsx`, owner draft); connection diagnostics (200 homepage capture + documented 404 probe) establish the scraping baseline evidence. Outstanding owner decisions are tracked in PROJECT_STATE (titles-workbook validation, scraping-terms review). Nothing blocks starting Stage 1 Pass 1 (data dictionary).

Recommended next actions:
1. **Before any later titles pass (Stage 11):** validate `data/inputs/seasonal_titles_original.xlsx` against SPEC §2.3 — the workbook is an owner-built draft, unvalidated (PROJECT_STATE open decision 1).
2. **Owner approval to begin Stage 1** (data dictionary, Passes 1–4 per EXECUTION_PLAN), with Pass 1B covering the schema consolidation: fix the KNOWN_ZERO minutes defect, retire/archive root `schema.py`, pin dependencies.
3. No scraping, dataset modification, or file moves occur until Stage 2 is separately authorized after review of scraping terms (REVIEW_NOTES §7 step 5).
