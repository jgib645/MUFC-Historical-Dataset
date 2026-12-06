# PROJECT_STATE.md

**Last updated:** 2026-11-13 - Stage 1 Pass 4 (club captaincy) complete and owner-approved on 2026-11-13 — captaincy decisions commit `e2471b1`; SPEC §10.3 alignment commit `e4a85d9` (details in the Part status lines of docs/DATA_DICTIONARY.md). Pass 3 (international career, academy, historical notes) owner-approved on 2026-11-13 (commit `c39079f`; P-3-6 and P-3-7 amended, U-30 resolved). Passes 1, 1b, 2, 3, 4, 5 and 6 (competition progress and squad membership, added 2026-11-13) complete and owner-approved. Next action: awaiting owner direction.
**Note:** 2026-10-27 — MUFCInfo.com registered by the owner as a candidate source for historical data (documentation edit only; terms/robots.txt review remains UNVERIFIED). Update 2026-11-20: contact verified live from the site — operated by Mark Graham (About page: "conceived by Mark Graham… copyright © Mark Graham"); published contact `mufcinfo@sky.com`; no web contact form. robots.txt read: `Allow: /` plus Disallow for `*match_reports/`, both results-archive query variants, and 14 `player_profile_*` subpages; A–Z player archive pages, `club_captains.html` (captains index confirmed present), and other stat pages are not disallowed. Owner's permission-request letter to Mark Graham drafted 2026-11-20 — awaiting owner dispatch and reply. No MUFCInfo data pages accessed: no player/match content extracted; only robots.txt, homepage navigation, and the About page were consulted for contact verification.
**Current stage:** 1 - Schema and Data Dictionary. Passes 1, 1b, 2 (2a, 2b, 2c), 3, 4, 5 and 6 complete and OWNER-APPROVED (Passes 3 to 6 on 2026-11-13).
**Approved next (owner, 2026-12-04):** (a) Stage 2 Source Reconnaissance; (b) Part 8 club history tables (`docs/DATA_DICTIONARY.md` Part 8, models in `src/schema/club_history.py`; P-8-1 to P-8-12 OWNER-APPROVED 2026-12-04); (c) Stage 3 Canonical Player Inventory (built 2026-12-04 from MUFCInfo, PR #4). Owner rulings 2026-12-04: MUFCInfo trophy room is the authority for title seasons (1908 Charity Shield = 1908-09; workbook Shield / Super Cup / Club World Cup / Intercontinental years read as the calendar year the match was played); player-match appearances table approved; add minutes and assists where found or calculable.
**Merge 2026-12-06:** PRs #1 to #11 merged into `main` (owner approval 2026-12-06), including Part 7 (owner-approved 2026-12-06), the Stage 3 player and club tables, awards, transfers, assists, early and wartime matches, match links and winning goals. Winning goals were rebuilt on the combined match register; match links, the player-table fixes and assists were re-run and reproduced unchanged. Known limitation accepted by the owner: coaching staff before the Ferguson era is sparse.
**Research release 2026-12-06 (owner-approved):** `release/` holds themed packages (matches, players, staff, ownership_finance, club_history, reference, provenance) as CSV and Parquet, a gzipped SQLite file, `research/` extracts (match modelling table, player co-appearance and player-manager edge lists), `DATASHEET.md` and `manifest.csv`; CC BY 4.0 `LICENSE` and `CITATION.cff` at the root; dictionary Part 14. Built by `python tools/release/build_release.py`, which only reads `data/published/` and must run after every part builder (the wartime guest-player build runs after the MUFCInfo players rebuild). Repo stays private; making it public, tagging v1.0 and a Zenodo DOI await the owner.
**Update 2026-12-04:** MUFCInfo granted permission on 2026-11-21 to use its data for this project, on condition that MUFCInfo is credited. Recorded in `docs/SOURCES_PERMISSIONS.md`.

Statuses were set by a read-only audit on 2026-10-25 and re-verified against disk during Stage 0 execution (discrepancy ledger in `docs/PROJECT_INVENTORY.md`). Status values are defined in `docs/EXECUTION_PLAN.md` §7.

## Stage status 

| Stage | Name | Status | Evidence |
|---|---|---|---|
| 0 | Project Inventory and Readiness | COMPLETE — ratified by owner 2026-10-25 | Executed 2026-10-25, closed out at commit `f560e91`. File created: `docs/PROJECT_INVENTORY.md` (committed). Pytest result recorded below; discrepancies vs audit notes in the inventory. Owner sign-off given 2026-10-25. |
| 1 | Schema and Data Dictionary | IN_PROGRESS | Passes 1, 1b, 2 (2a, 2b, 2c), 3, 4, 5 and 6 APPROVED by owner — Pass 4 on 2026-11-13 (captaincy decisions commit `e2471b1`; SPEC §10.3 alignment commit `e4a85d9`); see the Part status lines in docs/DATA_DICTIONARY.md. Pass 3 approved 2026-11-13 (decisions commit `c39079f`). See pre-existing work below. |
| 2 | Source Reconnaissance | IN_PROGRESS | First pass 2026-12-04: `docs/SOURCE_RECONNAISSANCE.md`. MUFCInfo assessed; StretfordEnd is Flash-only; Transfermarkt blocked the fetch tool. Raw-HTML recheck pending until the environment allows the hosts. |
| 3-17 | Inventory through Final Release Review | NOT_STARTED | `data/checkpoints/player_index.json` is empty |

## Pre-existing work (unvalidated, preserved, not counted as stage completion) 

- Two draft schema modules: root `schema.py` (older) and `src/schema/models.py` (newer). Neither covers international career, honors, academy policy, or captaincy.
- `src/schema/models.py` minutes parser: raw `"0"` maps to `DataStatus.DERIVED` instead of the required `KNOWN_ZERO`. Verified by running the suite on 2026-10-25 (Python 3.14.0, pytest 9.1.1): **10 collected, 9 passed, 1 failed** — sole failure `test_minutes_parsing[0-0-known_zero-exact]`. Fix scheduled for Stage 1 Part 1B (`REVIEW_NOTES.md` §5).
- Playwright scraper for Transfermarkt in `src/scrapers/`. Its one observed run hit a 404 and found no players. `data/raw/test_page.html` is a saved 404 page, not data.
- `config/settings.yaml` is not read by any code.
- Stray debugging scripts (~10, including a `sitecustomize.py`) are now quarantined under `_diagnostics/` since commit `19f1795`; one redundant duplicate remains at `tests/sitecustomize.py`. Cleanup recommended only; do not delete without approval.
- No dependency manifest. Version control is now in place: git repository initialized 2026-10-25 (`262b603` baseline snapshot, `19f1795` foundation repair; Stage 0 deliverables committed on top); working tree clean at close-out.
- `data/inputs/seasonal_titles_original.xlsx` contains three sheets: `Titles`, `Academy_Grads`, and `Players`. The **`Academy_Grads` sheet is an additional unvalidated input for Stage 13** (academy classification); it has not been checked against `SPEC.md` §2.5 and must not be used until that stage's validation pass.

## Open decisions (need user input) 

1. Validate `data/inputs/seasonal_titles_original.xlsx` against `SPEC.md` §2.3 before any titles pass (Stage 11). Per owner ruling of 2026-10-25 this is the existing seasonal titles dataset — the owner's own in-progress workbook, treated as an unvalidated draft (see `docs/PROJECT_INVENTORY.md`).
2. Have scraping terms and `robots.txt` been reviewed for Transfermarkt, StretfordEnd.co.uk, and MUFCInfo.com? Treat as unverified. This blocks any network stage. MUFCInfo.com was confirmed by the owner on 2026-10-27 as a candidate source for historical data. Status: MUFCInfo PERMISSION GRANTED 2026-11-21 (credit required; `docs/SOURCES_PERMISSIONS.md`). Transfermarkt and StretfordEnd: terms/robots.txt review still UNVERIFIED; covered by the approved Stage 2.
3. From the earlier proposal: VC initialization and quarantining stray scripts into `_diagnostics/` are **done**. Remaining open item: archive root `schema.py` (recommendation only; pending Stage 1B schema consolidation).
4. Academy graduate classification policy (`SPEC.md` §2.5) is still to be defined in Stage 1.
5. Stage 1 Pass 1 is **APPROVED** (owner ruling recorded 2026-10-25; decisions D-01–D-05 approved, with the `data_origin`/`verification_status`/`confidence` enumerations remaining provisional per U-2/U-3). Stage 0 is now **COMPLETE — ratified by owner 2026-10-25**. Any Pass 1b / Passes 2–4 work requires its own authorization.
6. Stage 1 Pass 1b is **APPROVED** by owner 2026-10-25 (drafted 2026-10-25; revised after owner review on 2026-10-25; second revision of 2026-10-25 — position and date wording fixes): `mufc_players.csv` field definitions in `docs/DATA_DICTIONARY.md` Part 1b. P-1b-1 through P-1b-7 are **OWNER-APPROVED 2026-10-25** (as amended; P-1b-7 now covers `centre_half` only). Next action: Pass 2, which requires separate authorization.

## Known blockers 

- No Stage 1 blocker remains: all dictionary passes (1, 1b, 2, 3, 4, 5, 6) are owner-approved (Passes 3 to 6 on 2026-11-13); the next action awaits owner direction.
- Any network stage remains blocked until scraping terms / `robots.txt` are reviewed (open decision 2).
