# DATA DICTIONARY

**Status:** Stage 1, Pass 1 (shared conventions) — drafted 2026-10-25; revision batches B, A1, and A2 applied 2026-10-25. APPROVED (owner approval recorded 2026-10-25). Pass 1b (`mufc_players.csv` identity/metadata fields) drafted 2026-10-25; revised after owner review on 2026-10-25 (P-1b-1 through P-1b-7 OWNER-APPROVED 2026-10-25); second revision of 2026-10-25 — position and date wording fixes — APPROVED (owner approval recorded 2026-10-25).
Per `EXECUTION_PLAN.md` Stage 1 "working in parts", this dictionary is built in passes (a fifth, on competition progress, was added by the owner on 2026-11-13); each pass appends and stops for review:

| Pass | Scope (Spec sections) | Status |
|---|---|---|
| 1 — Shared conventions | §3 identifiers, §4 grain/datasets, §6.5 provenance, §7 missing values, §8.1 normalization codes | APPROVED (owner approval recorded 2026-10-25; this document) |
| 1b — `mufc_players.csv` identity/metadata fields | SPEC §3 incl. Identity Resolution and the `identity_verification_status` / record-status value sets | APPROVED — drafted and revised 2026-10-25 (Part 1b below); P-1b-1 through P-1b-7 OWNER-APPROVED 2026-10-25 |
| 2a — reference + competition-level fields | `competitions.csv` (SPEC §8.1), then `mufc_competition_stats.csv` (§2.1–§2.2); sub-passes 2a-1/2a-2/2a-3 | APPROVED (P-2a-1 to P-2a-30); P-2a-1 to P-2a-9 and P-2a-11 to P-2a-30 OWNER-APPROVED; P-2a-10 OWNER-APPROVED 2026-10-29 (satisfied by P-2b-6 to P-2b-8) |
| 2b — seasonal stats and breakdown | `mufc_seasonal_stats.csv`, `mufc_seasonal_breakdown.csv` (SPEC §2.1–2.2) | APPROVED (P-2b-1 to P-2b-8; P-2a-10 satisfied) |
| 2c — finals and honors | `mufc_finals.csv`, `mufc_honors.csv` (SPEC §2.3) | APPROVED (P-2c-1 to P-2c-9); U-27 and U-29 open (U-28 resolved by P-5-7) |
| 3 — International career, academy, historical notes | §2.4–§2.6 | OWNER DECISIONS RECORDED 2026-11-13 — P-3-1 through P-3-5 and P-3-8 through P-3-16 approved; P-3-6 and P-3-7 amended per owner ruling (multi-award honors key; title status derived from team placement); U-30 resolved to option 1 |
| 4 — Club captaincy | §2.7, incl. `mufc_seasonal_captaincy.csv` fields | APPROVED (P-4-1 to P-4-7, 2026-11-13); U-36 to U-38 open |
| 5 — Club competition progress | `mufc_competition_progress.csv` (owner addition; extends SPEC §2.3 and §4.1) | APPROVED (P-5-1 to P-5-8, 2026-11-13); U-40 and U-41 open |

Section numbers cited below refer to `SPEC.md`; "plan" refers to `EXECUTION_PLAN.md`. Per-domain field definitions are in Parts 2a to 6. Logical schema (Stage 1 deliverable): this dictionary is the logical schema documentation. Part 1 section 4 gives the datasets, their grain, keys and relationships, and Parts 1b to 6 give the fields of each dataset; Appendix A lists the open decisions.

---

## Part 1 — Shared conventions

### 1. Identifiers

#### canonical_player_id

- **Proposed format:** `P` + zero-padded five-digit sequence: `P00001`, `P00002`, …
- **Why** (SPEC §3): the spec requires a stable canonical identifier independent of any external website's player ID, stable even when sources change URLs or display names. A project-assigned surrogate key satisfies this: human-readable, fixed-width for CSV alignment, lexicographically sortable, no collision with source IDs, and immune to source-side renumbering.
- **Assignment policy (proposed):** assigned in sequence when the player enters `mufc_players.csv`; never reused or reassigned; assignment order is documented in that file. Ambiguous candidates awaiting identity resolution (§3 Identity Resolution) get their own IDs until merged with evidence — never merged on name similarity alone.
- **Retired IDs (merged candidates):** when two candidate records merge into one canonical person, the losing `canonical_player_id` is retired and kept as a redirect row pointing at the surviving ID (`retired_player_id → canonical_player_id`). Retired IDs are never reused or reassigned; records still referencing a retired ID resolve through the redirect.

#### season_id

- **Proposed format:** `YYYY-YY` — the start calendar year and two-digit end year of one competitive season, e.g. `1907-08`, `2013-14`. Fixed-width for every club season in scope (four-digit start year), so lexicographic sort equals chronological order without padding.
- **Why:** unambiguous single-season key for all seasonal grains (§4), sortable without parsing, and consistent across eras. It also represents the notation actually found in the existing titles workbook: a read-only check of `data/inputs/seasonal_titles_original.xlsx`, sheet "Titles" (19 rows total; first-30-row check covered the whole sheet) shows seasons written as **bare four-digit integer years** (e.g. 1908, 2013), not dashed season ranges. The `YYYY-YY` form can represent that notation via the owner-ruling mapping below, and it also covers early Newton Heath-era seasons, which are absent from that workbook (earliest year present: 1908).
- **Mapping of bare years → `season_id` (owner ruling 2026-10-25; resolves U-1):** the bare years in `data/inputs/seasonal_titles_original.xlsx` are the END year of the season in which the trophy was won or played, for all competitions. Rule: bare year `Y` → `(Y-1)-YY` (e.g., 1908 = 1907-08). The Community Shield and UEFA Super Cup are played in August, so they are attributed to the season in which the match was played — a Shield won in August 1993 appears as **1994**, meaning `1993-94`. Stage 11 must also store the actual competition date for each title so calendar-year labels stay recoverable.

#### competition_code

- **Proposed format:** stable short code per normalized competition identity (illustrative: `FA_CUP`, `FIRST_DIV`). One row in reference table `competitions.csv` per distinct era-scoped competition entity; key is `competition_code`.
- **Rules** (SPEC §8.1): preserve the original name alongside a standardized competition identity, and record raw name, normalized name, category, edition/era-specific title, governing body, and season/year as applicable. Historical names must not be rewritten as though the modern structure existed throughout — so an era change in a competition gets its own row with its own validity period rather than retroactive relabeling of one row.
- **Reference table `competitions.csv`** (proposed; additional reference dataset permitted by §4.1): one row = one distinct era-scoped competition entity; key `competition_code`; fields mirror the SPEC §8.1 list above (raw name, normalized name, category, edition/era title, governing body, validity period). Referenced by datasets 3–5 and by international grains where used.

#### nation_code

- **Proposed format:** stable short code per national team entity as it existed at the time (illustrative: `ENG`, `NIR`). One row in reference table `nations.csv` per historical team entity; key is `nation_code`.
- **Rules** (SPEC §8.1 applied to national teams): same principle — do not rewrite history as though the modern structure existed throughout it. Historical teams are identified by era-scoped rows rather than retroactive relabeling: e.g., pre-1922 "Ireland" (Irish FA) is its own `nation_code` row, distinct from its post-1922 successors; records before 1922 belong to the pre-split entity.
- **Reference table `nations.csv`** (proposed): one row = one historical national team entity as it existed at the time; key `nation_code`; fields include original name, short/normalized name, governing body, era validity period. Referenced by datasets 7–8.

### 2. Value-state vocabulary

Canonical rule: **unknown never becomes zero.** Missing, unrecorded, and inapplicable values must not be stored as `0` for convenience (SPEC §7 rules 1–3, 6).

**Internal storage convention (proposed):** every metric is stored as a pair — the value field plus a `<metric>_status` enum with exactly seven tokens:

| State | Meaning (per SPEC §7) | Internal storage | Published CSV representation | Example (all illustrative, not real records) |
|---|---|---|---|---|
| Observed (`observed`) | An ordinary non-zero value observed from source evidence that needs no other state; the default state for plain numbers. | Value = number, status `observed`. | Number + status column `observed`. | 23 goals in a season reported by at least one credible source → observed. |
| Observed zero (`zero`) | Evidence supports a value of zero. | Value `0`, status `zero`. | Literal `0` + status column `zero`. | A player's appearances in one season recorded as 0 by sources that tracked the statistic. |
| Unknown (`unknown`) | The value cannot be established from available evidence. | Value NULL, status `unknown`. **Never stored or published as 0.** | Empty cell + status column `unknown`. | Goal count for a 1930s season documented by no surviving source → unknown, blank, not zero. |
| Not tracked (`not_tracked`) | The statistic was not recorded by the source / historically unavailable. | Value NULL, status `not_tracked`. | Empty cell + status column `not_tracked`. | Assists in an era whose sources never recorded assists at all → not tracked, not a verified zero. |
| Not applicable (`not_applicable`) | The metric does not apply to that record. | Value NULL, status `not_applicable`. | Empty cell + status column `not_applicable`. | Clean sheets for an outfield (non-goalkeeper) player → not applicable. |
| Calculated (`calculated`) | Derived from other data; must be identifiable as such (§7 rule 5). | Value = result, status `calculated`; provenance carries `derivation_rule` (§4.2 rule 8). | Number + status column `calculated`. | Career total appearances computed as the sum of validated season totals (rule ID recorded in provenance). |
| Disputed (`disputed`) | Credible sources provide conflicting values. | Status `disputed`; value = documented consensus choice if one exists, else NULL; candidate values live in conflict records referenced via `conflict_status` (§9 reconciliation deferred to later stage). | Blank or consensus number + status column `disputed`. | Two credible sources giving different debut dates → disputed until reconciled. |

Published files may collapse some states into empty cells (SPEC §7), so the sibling `<metric>_status` text column is the documented encoding that keeps every state distinguishable in public CSVs (§7 rule 7). Status tokens are lowercase snake_case: `observed`, `zero`, `unknown`, `not_tracked`, `not_applicable`, `calculated`, `disputed`.

#### State precedence: `disputed` vs `calculated` vs `conflict_status` (SPEC §9)

- **`disputed` outranks all other value states** on a stored observation: when credible sources conflict, status is `disputed` even if a majority or derived figure exists — the project must not silently overwrite conflicting observations (SPEC §9). Candidate values and source references stay in conflict records.
- **`calculated` requires clean inputs:** a derived value may be marked `calculated` only when every input feeding its `derivation_rule` is non-disputed (§4.2 rule 8). If any input is disputed, the output inherits `disputed`; the derivation stays documented but is not published as authoritative.
- **`conflict_status` tracks the conflict lifecycle separately** from value state; proposed tokens: `none`, `open`, `resolved`, `published_qualified`. A row can carry status=`disputed` with conflict_status=`open` while awaiting review (review queue per U-5).
- **After resolution, a value takes whatever state its evidence supports**, following SPEC §9's three outcomes:
  - *Resolved* → the stored value reverts to its evidence-based state — normally `observed` (or `zero`) — with conflict_status=`resolved`; the selected value and rationale remain in provenance. A multi-source consensus does not create a new "verified" state.
  - *Unresolved, awaiting review* → status stays `disputed`, conflict_status=`open`.
  - *Unresolved but published with documented qualification* → the value keeps its best-evidence state, conflict_status=`published_qualified`; the qualification must remain visible in provenance/notes and in the published row.

#### Lower-bound values and partial counts (SPEC §2.7)

The status enum stays closed at seven tokens; precision is expressed with a **separate qualifier column** rather than extra states — this is the recommendation, recorded as decision D-05:

- Each numeric metric gets an optional `<metric>_precision` column alongside value + status, token set `exact` (default), `at_least`, `partial`. Example: raw minutes `"90+"` → value `90`, status `observed`, precision `at_least`; the published row shows 90 with a documented lower-bound qualification.
- Partial counts follow SPEC §2.7's completeness vocabulary (`complete` / `partial` / `unknown` / `not tracked`): a count verified over only part of the scope stores the verified number with precision `partial` and must not be presented as a season total; no established figure at all stays state `unknown`; an era whose sources never tracked the statistic stays `not_tracked`. Precision therefore covers *how complete a known value is* (`exact`, `at_least`, `partial`) while status continues to cover *whether any value exists*.
- Alternative considered and not recommended: adding `lower_bound` / `partial` as extra status tokens — it would bloat the enum, force near-empty qualifier columns on every metric, and blur the distinction between "no value" (status) and "incomplete value" (precision).

### 3. Provenance fields (SPEC §6.5)

The spec requires these capabilities; names below are proposed and "required" reflects §6.5's "where applicable". Provenance rows live in `sources.csv`; published records reference them (see dataset 10).

| Field | Proposed type | Meaning | Required |
|---|---|---|---|
| `source` | text (registry id) | Which source system, file, or page supplied the observation (e.g. transfermarkt; `seasonal_titles_original.xlsx`). | Yes — for every observation and published value that carries provenance. |
| `source_url` | URI, or stable local reference (`path + sheet`) for project files | Exact captured page/record location, so an observation can be re-fetched and audited. | Yes (every source in this project is a URL or a local file). |
| `source_player_id` | text | The identifier the source itself uses for the player; bridge to external IDs (§3 additional fields). | Conditional — required when the observed record is keyed on a player in that source. |
| `source_record_id` | text / URI fragment | Identifies the exact row, match, or record inside the source (e.g. match id). | Yes for per-record and match-level observations; not needed for pure derived records (`derivation_rule` covers them). |
| `retrieved_at` | timestamp, ISO 8601 UTC | When the content was first captured. | Yes. |
| `source_last_checked` | timestamp, ISO 8601 UTC | Most recent re-verification of this record against the live source, if any. | Optional — only when a re-check has actually occurred. |
| `data_origin` | enum (provisional: `raw_observation`, `normalized`, `reconciled`, `derived`) | The processing layer at which the value was produced, matching the §6 layer names; confirmed against SPEC §6.1–§6.4 on 2026-11-13 (U-2 resolved). | Yes — for every stored value. |
| `verification_status` | enum (provisional: `single_source`, `corroborated`, `verified`; U-3) | How independently supported the record is. | Required on reconciled and published values; defaults to `single_source` at first capture. |
| `confidence` | ordinal (`low`, `medium`, `high`; provisional, U-3) | Qualitative reliability assessment of the value/record. | Optional for raw observations; required on published derived/reconciled values. |
| `derivation_rule` | text rule id + version | The documented rule that produced this derived value (§4.2 rule 8). | Required when status is `calculated` / origin `derived`; blank otherwise. |
| `conflict_status` | enum (`none`, `open`, `resolved`) + pointer to conflict record | Whether the record participates in a known source conflict; resolution semantics deferred to §9 (later stage). | Yes on reconciled/published values (`none` when unconflicted). |

### 4. Datasets and relationships (SPEC §4.1, plus captaincy per plan Stage 1)

Purpose, row grain, proposed primary key, and foreign-key/relationship notes for each required published dataset. Field definitions are deferred to the domain passes.

| # | Dataset | Purpose | Row grain — one row represents… | Proposed primary key | Relationships / FKs |
|---|---|---|---|---|---|
| 1 | `mufc_players.csv` | Canonical player identity and metadata (SPEC §3). | One distinct individual (canonical person), plus retired-ID redirect rows (`player_record_status` = `merged` or `excluded`). Counts of people must filter to `candidate` and `confirmed` rows. Official player counts also filter to `player_scope` = `official` (wartime-only records, added 2026-12-06, are `wartime_only`). Ambiguous candidates await resolution (§3: flagged, not merged). | `canonical_player_id` | None outgoing; parent table for all player-keyed datasets. |
| 2 | `mufc_seasonal_stats.csv` | MUFC playing time and performance by player-season, all competitions combined (§2.1–§2.2). | One player × one MUFC season. | Composite `(canonical_player_id, season_id)` | FK → dataset 1. **Derived from** dataset 3 (§4.2 rules 4–5): seasonal rows must be reproducible from competition-level validated records; this is a derived-from relationship, not an ordinary FK — never hand-edited independently of the finer grain. |
| 3 | `mufc_competition_stats.csv` | MUFC statistics by player, season, and normalized competition (§2.1–§2.2). | One player × one MUFC season × one normalized competition. | Composite `(canonical_player_id, season_id, competition_code)` | FK → dataset 1; parent grain of dataset 2 on join key `(canonical_player_id, season_id)`. No double-counting across overlapping source tables (§4.2 rule 5). |
| 4 | `mufc_finals.csv` | Documented MUFC final appearances and final-specific events (titles domain §2.3; fields in Pass 2). | One player's participation in one specific match of one final event (finals may consist of multiple matches: legs or replays). | Composite `(canonical_player_id, competition_code, season_id, final_match_marker)` (P-2c-7), where `final_match_marker` identifies which match of the final it is (`single_match`, `first_leg`, `second_leg`, `replay_1`, …; ordinal for multiple replays). Key set in Part 2c (P-2c-7; U-4 resolved). | FK → dataset 1; shares join keys with datasets 2 and 5 on `(player, season)`. |
| 5 | `mufc_honors.csv` | MUFC title and honor associations (§2.3; §4 grain "Player-title association"). | One player's association with one specific title win identified by (competition, season). | Composite `(canonical_player_id, competition_code, season_id)` (P-2c-2; U-4 resolved); association/eligibility semantics defined in Part 2c. | FK → dataset 1; membership context joins dataset 2 on `(player, season)`. |
| 6 | `mufc_seasonal_captaincy.csv` | Recognized club captaincy by player-season (§2.7; required by plan Stage 1). | One player × one MUFC season (three independent seasonal role fields - captain, co-captain, vice-captain - each Yes/No/Unknown, plus a match-level acting-captain count; Part 4). | Composite `(canonical_player_id, season_id)` | FK → dataset 1 only; **0..1** captaincy record per `(canonical_player_id, season_id)` — no requirement that a `mufc_seasonal_stats.csv` row exists (and vice versa); a missing captaincy record is not evidence of non-captaincy. Fields in Part 4. |
| 7 | `international_careers.csv` | Complete senior international career statistics (§2.4). | One player's complete senior international career for one national team (career-level aggregate; finer grains belong to optional datasets, U-5). | Composite `(canonical_player_id, nation_code)` | FK → dataset 1 only. Must remain distinguishable from MUFC club records (§4.2 rule 7): separate file prefix and its own competition identifiers; no joins into MUFC rows. |
| 8 | `international_honors.csv` | International tournament honors and achievements (§2.4). | One player's association with one specific national-team honor (competition + edition, nation). | Composite `(canonical_player_id, nation_code, competition_code, edition_year, honor_code)` (P-3-6, OWNER-APPROVED 2026-11-13). International tournaments do not map to club seasons; `edition_year` identifies the tournament edition (SPEC §8.1 "competition edition"), defined in Pass 3 (`honor_code` distinguishes team placements from individual awards). | FK → dataset 1; relates to dataset 7 on `(player, nation)`. |
| 9 | `mufc_historical_notes.csv` | Historically significant player events and notes (§2.6). | One documented event/note about one player (§4 grain "Player-historical note"). | Surrogate `note_id` (`N00001`, …) — several notes can share date/season, so a composite key cannot guarantee uniqueness. | FK → dataset 1; optional season/match references defined in Pass 3. |
| 10 | `sources.csv` | Source references and provenance metadata (§4.1, §6.5). | One captured source observation or reconciliation record (§4 grain "Source observation and reconciliation record"). | Surrogate `observation_id` (`O00001`, …) — many observations can share all other attributes. | FK → dataset 1 (nullable; some observations are club-level). Links to any published row via pointer fields (`target_dataset`, `target_row_key`) implementing §6.5 "where applicable". |
| 11 | `competitions.csv` *(reference)* | Normalized competition identity per SPEC §8.1; lookup target for all `competition_code`s. | One distinct era-scoped competition entity (raw + normalized name, category, edition/era title, governing body, validity period). | `competition_code` | Referenced by datasets 3–5 and international competition grains; dimension table — no player FK. |
| 12 | `nations.csv` *(reference)* | National team entities as they existed at the time (SPEC §8.1 applied to national teams); lookup target for all `nation_code`s. | One historical national team entity, era-scoped (e.g., pre-1922 Ireland is a distinct row from its post-1922 successors). | `nation_code` | Referenced by datasets 7–8; dimension table — no player FK. |
| 13 | `mufc_seasonal_breakdown.csv` | Derived roll-up of competition-level playing time and performance that keeps the preseason trophies separable (Part 2b-3; P-2b-6). | One player × one MUFC season × one `competition_scope` × one `competition_category`. | Composite `(canonical_player_id, season_id, competition_scope, competition_category)` | FK → dataset 1; derived from dataset 3 (§4.2 rules 4–5); the breakdown rows of a player-season sum to its headline totals in dataset 2 when inputs are exact and non-disputed. |
| 14 | `mufc_competition_progress.csv` | Club-level result in each competition each season: format, stage reached, outcome, league position (Part 5; owner addition 2026-11-13). | One MUFC season × one club competition (club level, not player level). | Composite `(season_id, competition_code)` | FK → dataset 11 on `competition_code`; no player FK; joins to datasets 2 and 3 on season and competition; `champion` rows must agree with `mufc_honors.csv` (P-5-6); population gated on Stage 2+ reconnaissance (P-5-8). |
| 15 | `mufc_squad_membership.csv` | Club squad membership by player-season and how often each member was named in a matchday squad (Part 6; owner addition 2026-11-13). | One player × one MUFC season (first-team squad membership). | Composite `(canonical_player_id, season_id)` | FK → dataset 1 (records with `player_record_status` of `confirmed` or `candidate`); 0..1 row per player-season; membership never implies an appearance (P-6-2); cross-checked against datasets 2 and 5 (Part 6, 6-2); population gated on Stage 2+ reconnaissance (P-6-7). |
| 16 | `mufc_matches.csv` | Club-level register of competitive first-team matches (Part 7). | One competitive first-team match. | `match_id` (`M#####`) | `competition_code` → 11. No player FK. |
| 17 | `mufc_staff.csv` | People who held club staff or executive roles (Part 7). | One person. | `staff_id` | Optional `canonical_player_id` → 1. |
| 18 | `staff_roles.csv` *(reference)* | Normalized staff and executive roles (Part 7). | One role. | `role_code` | Lookup for 19. |
| 19 | `mufc_staff_tenures.csv` | Dated spells in a role for a team (Part 7). | One person's spell in one role for one team. | `tenure_id` | `staff_id` → 17; `role_code` → 18; `team_code` → 25. |
| 20 | `mufc_match_staff.csv` | Bridge linking first-team staff to matches (Part 7). | One person in one role for one match. | `(match_id, staff_id, role_code)` | `match_id` → 16; `staff_id` → 17; `tenure_id` → 19. |
| 21 | `mufc_owners.csv` | Owning people, families, companies and the public float (Part 7). | One owning entity. | `owner_id` | `controlled_by_owner_id` → 21. |
| 22 | `mufc_ownership_stakes.csv` | Ownership share over time (Part 7). | One owner's holding over a period with a stable percentage. | `stake_id` | `owner_id` → 21. |
| 23 | `mufc_finance_events.csv` | Investment, share purchases, debt raised or repaid, dividends (Part 7). | One financial event. | `event_id` | Optional `owner_id` → 21. |
| 24 | `mufc_club_finances.csv` | Annual debt burden and related figures (Part 7). | One financial year for one reporting entity. | `(fiscal_year_id, reporting_entity)` | None. |
| 25 | `teams.csv` *(reference)* | Club teams as they existed at the time (Part 7). | One team. | `team_code` | Lookup for 19. |

Relationship summary:
- Every player-keyed dataset holds an FK on `canonical_player_id` → `mufc_players.csv` (1:N from players).
- The seasonal family (datasets 2, 4, 5, 6) shares join key `(canonical_player_id, season_id)`; dataset 6 holds at most one row per player-season (0..1), independent of whether a `mufc_seasonal_stats.csv` row exists — a missing captaincy record is not evidence of non-captaincy.
- Source-reported career totals (SPEC §8.6) are kept as independent validation observations in `sources.csv`, compared with the totals calculated from validated seasonal and competition records, and never added to them; a discrepancy flags for review.
- Competition-level records are the parent grain of seasonal aggregates (§4.2 rules 4–5).
- International datasets connect to `mufc_players.csv` only — never to MUFC club rows (§4.2 rule 7).
- `sources.csv` underlies every provenance-bearing record via observation references (§6.5).
- Datasets 11–12 are reference (dimension) tables underlying every competition/nation code; they carry no player FK.

### 5. Unresolved decisions (spec leaves these open)

- **U-1 (RESOLVED by owner ruling, 2026-10-25).** Bare years in `data/inputs/seasonal_titles_original.xlsx` are the END year of the season in which the trophy was won or played — mapping rule: bare year `Y` → `season_id` `(Y-1)-YY` (e.g., 1908 = 1907-08). The Community Shield and UEFA Super Cup are played in August, so they are attributed to the season in which the match was played (a Shield won in August 1993 appears as 1994, meaning 1993-94). Stage 11 must also store the actual competition date for each title so calendar-year labels stay recoverable. (Workbook validation itself still pending per open decision 1.)
- **U-2 (RESOLVED 2026-11-13).** The `data_origin` values (`raw_observation`, `normalized`, `reconciled`, `derived`) match the four layers of SPEC §6.1–§6.4 (Raw, Normalized, Reconciled, Derived); no change needed.
- **U-3.** `verification_status` and `confidence` enumerations are minimal/provisional per §6.5 ("names may be refined"); refine at Stage 9 (reconciliation) / Stage 15 (quality reporting). Stage 9 also decides whether to add a selection-rationale and manual-adjudication marker: SPEC section 6.3 asks reconciled records to show why a value was selected and whether it was observed, calculated or manually adjudicated.
- **U-4 (RESOLVED).** Primary keys are natural composite keys: `mufc_honors.csv` by P-2c-2 and `mufc_finals.csv` by P-2c-7 (2026-10-29), `international_honors.csv` by P-3-6 (2026-11-13).
- **U-5.** Optional datasets (§4.1 additions: e.g. `mufc_match_stats.csv`, `international_seasonal_stats.csv`, `player_source_identities.csv`, `data_conflicts.csv`, `review_queue.csv`) and a possible seasons dimension table: create only when driven by demonstrated source capability/analytical need (Stage 2+ reconnaissance). No decision now.
- **U-6 (RESOLVED by Part 1b, 2026-10-25).** The remaining SPEC §3 identity/metadata fields for `mufc_players.csv` are now defined in Part 1b below.
- **U-7.** Match-level grain: only adopted when reliable match-level data is available (§4); no decision yet.

### Decisions (Part 1) — all owner-approved 2026-10-25

- **D-01 — OWNER-APPROVED 2026-10-25.** `canonical_player_id` format `P#####` (five-digit zero-padded sequence, never reused/reassigned; sequential assignment documented in `mufc_players.csv`).
- **D-02 — OWNER-APPROVED 2026-10-25.** `season_id` format `YYYY-YY` (start year–end two digits of the competitive season); bare-year mapping fixed by owner ruling (U-1 resolved): a bare end year `Y` maps to `(Y-1)-YY`.
- **D-03 — OWNER-APPROVED 2026-10-25.** Value-state encoding: internal value+status pair; published CSVs use one sibling `<metric>_status` column per metric (wide format) with the seven tokens above, so unknown/not-tracked cells stay distinguishable from zeros (§7 rule 7).
- **D-04 — OWNER-APPROVED 2026-10-25.** Provenance field set as tabulated in §3 above, including the `data_origin`, `verification_status`, and `confidence` enumerations. Note: `verification_status` and `confidence` stay **provisional** (U-3) and will be refined at reconciliation (Stage 9) and quality reporting (Stage 15); the `data_origin` set was confirmed against SPEC §6.1–§6.4 on 2026-11-13 (U-2).
- **D-05 — OWNER-APPROVED 2026-10-25.** Lower-bound / partial-count representation (SPEC §2.7): a separate `<metric>_precision` qualifier column per numeric metric with tokens `exact`, `at_least`, `partial`; the value-state enum stays closed at seven tokens. Alternative considered: extra states (`lower_bound`, `partial`) — not recommended.

---

*End of Part 1. Passes 2–4 will append per-domain field definitions (playing time, performance, titles, international, academy, notes, captaincy) after separate authorization.*

---

## Part 1b — `mufc_players.csv` fields (SPEC §3, incl. Identity Resolution)

**Status:** APPROVED — drafted 2026-10-25, revised after owner review on 2026-10-25 (P-1b-1 through P-1b-7 OWNER-APPROVED 2026-10-25); resolves U-6. Conventions per Part 1: identifiers (§1), value-state vocabulary (§2). Dates: reduced-precision ISO 8601 dates (trailing components omitted, e.g. `1897`, `1897-05`) — P-1b-1. Multi-valued cells: items separated by the pipe character (P-1b-2, approved).

| Field | Type | Req/Opt | Value-state treatment | Validation rules | Notes |
|---|---|---|---|---|---|
| `canonical_player_id` | text, `P#####` (Part 1 §1, D-01) | Required | None — identifier; no status column. | Unique in file; format check; never reused or reassigned; retired IDs survive only as redirect rows pointing at the surviving ID (Part 1 §1). | Stable across source URL/name changes (SPEC §3); ambiguous candidates get their own IDs until merged with evidence. |
| `merged_into_player_id` | text, `P#####`; FK → this table (`canonical_player_id`) | Required when `player_record_status = merged`, otherwise empty | None — identifier; no status column. | Must reference a surviving (non-retired) ID; must not be self-referential; blank on every non-`merged` row. | Redirect from the retired-ID row to the survivor (Part 1 §1). |
| `display_name` | text | Required | None — label, not an observation. | Non-null; must be a documented name or alias of the person. | Publication-facing label; stable even if sources rename (SPEC §3). |
| `full_name` | text | Optional ("where reliably documented", SPEC §3) | Value + `full_name_status`. | Blank when no value state supports one; conflicting documented names → status `disputed` + conflict record. | Formal name preferred over nicknames; input to identity resolution (§3). |
| `date_of_birth` | reduced-precision ISO 8601 dates (trailing components omitted, e.g. 1897, 1897-05); P-1b-1 | Optional | Value + `date_of_birth_status` + `date_of_birth_approximate` (boolean; `true` only when the source says c./about, else false). | Format must match the stored components; era-plausibility check flags outliers for review — no auto-reject. | Year-only is common for early players (P-1b-1); conflicting DOBs → `disputed`. |
| `place_of_birth` | text, at documented granularity | Optional | Value + `place_of_birth_status`. | Store the finest level sources document; do not invent modern boundaries or places. | Historical place names kept as documented. |
| `date_of_death` | reduced-precision ISO 8601 date (P-1b-1) | Optional | Value + `date_of_death_status` + `date_of_death_approximate` (as for `date_of_birth`). | Must not precede `date_of_birth`. A player known to be alive → `not_applicable`; no source either way → `unknown`. | Added 2026-12-05 at the owner's request. |
| `place_of_death` | text, at documented granularity | Optional | Value + `place_of_death_status`. | As for `place_of_birth`; `not_applicable` while the player is alive. | Added 2026-12-05. |
| `nationality` | text list (pipe-separated); person attribute | Optional | Value + `nationality_status`; multiple values allowed per person. | Each item a country name as documented; ≥1 item when status is `observed`. | Not an entity key — no FK to `nations.csv` (Part 1 §1); dual/multiple citizenships possible (P-1b-6, approved). |
| `position_group` | enum: `goalkeeper`, `defender`, `midfielder`, `forward` (P-1b-5) | Required | Value + `position_group_status`. | Exactly one of the four groups; the same four tokens are valid in every era — consistent across eras. | Assigned value with its own `position_group_status` — not a pure derivation of `primary_position`. The P-1b-5 mapping table is the default plus a validation check: a mismatch between group and specific role flags the record for review and is never auto-corrected (era-dependent roles per P-1b-7 are assigned per record from sources). |
| `primary_position` | enum, specific vocabulary per P-1b-5 (historical + modern roles; no group names — `goalkeeper` is the one specific role that equals its own group name) | Required | Value + `primary_position_status`. | Exactly one value from the P-1b-5 specific set; era-appropriate — no retroactive relabeling to modern roles. Must be consistent with `position_group` via the P-1b-5 mapping table. | Raw source label preserved in provenance (`sources.csv`). |
| `secondary_positions` | list of P-1b-5 specific values (pipe-separated) | Optional | No status column — evidence list; disputes go to the conflict record / identity notes. | Each item from the P-1b-5 specific set; no empty items. | Roles played beyond the primary position. |
| `preferred_foot` | enum: `left`, `right` | Optional ("where available", SPEC §3) | Value + `preferred_foot_status`. | Token in {left, right}. | Early eras rarely documented — `not_tracked` expected there. |
| `height_cm` | integer (cm) | Optional ("where available") | Value + `height_cm_status`; no precision column. | Plausible-range sanity check; out-of-range flagged for review; non-cm source units converted to integer cm with the raw value kept in provenance. | One documented figure per person; its era noted via the provenance row. |
| `mufc_debut_date` | reduced-precision ISO 8601 dates (trailing components omitted, e.g. 1897, 1897-05); P-1b-1 | Optional ("where available") | Value + `mufc_debut_date_status` + `mufc_debut_date_approximate` (boolean). | **OBSERVED only for now**: stored when a source states the debut directly. Calculation requires match-level records (`mufc_match_stats.csv`, optional per U-5) that do not yet exist (Part 1, U-7); once available: earliest validated match → `calculated` + `derivation_rule` (§4.2 rule 8), non-disputed inputs only (Part 1 §2). P-1b-4. | Must be ≤ `mufc_last_appearance_date` when both present. |
| `mufc_last_appearance_date` | reduced-precision ISO 8601 dates (trailing components omitted, e.g. 1897, 1897-05); P-1b-1 | Optional ("where available") | Value + `mufc_last_appearance_date_status` + `mufc_last_appearance_date_approximate` (boolean). | **OBSERVED only for now** — same as debut: the match-level records needed to calculate it do not yet exist (Part 1, U-7; optional `mufc_match_stats.csv`). P-1b-4. | Must be ≥ `mufc_debut_date` when both present. |
| `mufc_first_season` | season_id `YYYY-YY` (Part 1 §1) | Optional | Value + `mufc_first_season_status`. | The first season with at least one competitive appearance — not squad membership or registration (SPEC §2.1). Observed if documented; otherwise the minimum of validated seasons in `mufc_competition_stats` → `calculated` + `derivation_rule` (§4.2 rule 8). P-1b-4. | ≤ `mufc_last_season` when both present. |
| `mufc_last_season` | season_id `YYYY-YY` (Part 1 §1) | Optional | Value + `mufc_last_season_status`. | The last season with at least one competitive appearance — not squad membership or registration (SPEC §2.1). Observed if documented; otherwise the maximum of validated seasons → `calculated` + `derivation_rule` (§4.2 rule 8). P-1b-4. | ≥ `mufc_first_season` when both present. |
| `mufc_academy_graduate` | enum: `true`, `false`, null (SPEC §2.5) | Required column — null = classification cannot be established reliably | None: the tri-state itself carries unknown per SPEC §2.5; no status/precision columns. | Value only from documented evidence; ambiguous historical cases stay null and are flagged for review (§2.5 rule 5). | Field defined here only; the classification policy (definition, era consistency, supporting metadata) belongs to Pass 3 — not defined here. |
| `identity_verification_status` | enum P-1b-3: `unverified`, `pending_review`, `verified` | Required | State column itself; no sibling. | `pending_review` mandatory when an ambiguous match is flagged (SPEC §3); never merge on name similarity alone; `verified` requires corroborating evidence beyond the name (§3 evidence list). | Per-record identity state — distinct from per-observation `verification_status` (Part 1 §3, U-3). Allowed combinations with record status below. |
| `player_record_status` | enum P-1b-3: `candidate`, `confirmed`, `merged`, `excluded`; default `candidate` | Required | State column itself; no sibling. | `confirmed`: the SPEC §1.3 inclusion criterion is evidenced (≥1 competitive senior first-team appearance). `merged`: duplicate of another record — retired-ID redirect to the survivor via `merged_into_player_id` per Part 1 §1; duplicates use `merged`, never `excluded`. `excluded`: a record that never qualified under SPEC §1.3 or is not a distinct person; its ID is likewise retired. | Record lifecycle — distinct from identity verification state (allowed-combination matrix below). |
| `aliases` | text list of documented name variants, spellings, titles (SPEC §3), pipe-separated | Optional | No status column — additive evidence; disputed variants go to the conflict record. | Non-empty items only. | Input to identity resolution (§3). |
| `identity_notes` | free text | Optional | No status column. | Required when `player_record_status` is `merged` or `excluded`, or verification status is `pending_review`: document rationale + evidence pointers. | Identity-resolution notes only; no unsourced narrative claims (SPEC §14.8). |
| `player_scope` | enum: `official`, `wartime_only` (added 2026-12-06) | Required; default `official` | State column itself; no sibling. | `wartime_only` rows have no official appearance: debut, last appearance and first/last season are blank with status `not_applicable`, `player_record_status` = `candidate`. | `wartime_only` honours players who appeared for United only in unofficial 1915-19 / 1939-46 wartime football (guests and registered players who never played officially); built by `tools/wartime_players/build.py`, details in `mufc_wartime_players.csv`. Official player counts filter to `player_scope` = `official`. |

### `player_source_identities.csv` — separate dataset (SPEC §4.1; U-5)

One row per player × source: `canonical_player_id`, source registry id, `source_player_id` (Part 1 §3), profile URL. Optional dataset — created only when Stage 2+ reconnaissance demonstrates need (U-5); it is not a column of `mufc_players.csv` (P-1b-2, OWNER-APPROVED 2026-10-25). FK → `mufc_players`; per-row provenance via `sources.csv` (retrieved / last-checked); URLs only from actually captured pages. Implements the "external source identifiers" + "source profile URLs" additional fields of SPEC §3.

### Allowed combinations: `player_record_status` × `identity_verification_status` (P-1b-3, OWNER-APPROVED 2026-10-25)

| `player_record_status` | unverified | pending_review | verified |
|---|---|---|---|
| candidate | ✓ | ✓ | ✓ |
| confirmed | ✓ | ✗ | ✓ |
| merged | — | — | ✓ |
| excluded | allowed | — | not allowed (no identity to verify; rationale in `identity_notes`) |

Rule per approved P-1b-3 (2026-10-25): a row with `player_record_status = confirmed` must have `identity_verification_status` ≠ `pending_review`. The matrix above is the default.

### Decisions (Pass 1b) — status after owner review of 2026-10-25

- **P-1b-1 Partial dates. OWNER-APPROVED 2026-10-25.** *Recommend:* store the best-known components as reduced-precision ISO 8601 dates (trailing components omitted, e.g. `1897`, `1897-05`; full precision such as `1897-05-14` when known) plus a date-specific `<date>_approximate` boolean column — `true` when the source says c./about, else false; unknown/disputed stay in the usual status columns. Extends D-05's qualifier-column pattern without adding status tokens; omitted trailing components self-describe granularity. The `_precision` suffix therefore keeps only its Part 1 (D-05) meaning — `exact` / `at_least` / `partial` on numeric metrics.
- **P-1b-2 Multi-valued fields — OWNER-APPROVED 2026-10-25.** *Recommend:* mixed — `secondary_positions` and `aliases` as pipe-separated lists inside `mufc_players.csv` (small, bounded vocabularies); external source identifiers + profile URLs in the separate table `player_source_identities.csv` per SPEC §4.1 (unbounded cardinality; needs per-source provenance/URLs) — see its subsection above.
- **P-1b-3 Value sets. OWNER-APPROVED 2026-10-25.** *Recommend:* `identity_verification_status` ∈ {`unverified`, `pending_review`, `verified`} (evidence state of identity resolution); `player_record_status` ∈ {`candidate`, `confirmed`, `merged`, `excluded`} — `confirmed` = the SPEC §1.3 inclusion criterion is evidenced; `merged` = duplicate → retired-ID redirect to the surviving ID per Part 1 §1 via `merged_into_player_id` (ID never reused; references resolve through it); duplicates use `merged`, not `excluded`; `excluded` = a record that never qualified under SPEC §1.3 or is not a distinct person, its ID likewise retired. Allowed-combination matrix and the recommended rule are above.
- **P-1b-4 Observed vs derived. OWNER-APPROVED 2026-10-25.** *Recommend:* `mufc_debut_date` / `mufc_last_appearance_date`: **OBSERVED only for now** — a source must state them directly; calculation requires match-level records (`mufc_match_stats.csv`, optional per U-5) that do not yet exist (Part 1, U-7). Once available: earliest/latest validated match → `calculated` + `derivation_rule` per SPEC §4.2 rule 8, only when every input is non-disputed (Part 1 §2 precedence). `mufc_first_season` / `mufc_last_season`: calculated from seasonal/competition stats — defined as the first/last season with at least one appearance (not squad membership; SPEC §2.1) → min/max of validated seasons in `mufc_competition_stats`, status `calculated` + `derivation_rule`.
- **P-1b-5 Position vocabulary. (OWNER-APPROVED 2026-10-25, as amended)** *Recommend:* two layers — a required `position_group` ∈ {`goalkeeper`, `defender`, `midfielder`, `forward`}, consistent across eras, plus `primary_position` as a specific controlled list that does not repeat the group names — `goalkeeper` is the one specific role that equals its own group name — and includes modern roles: `{goalkeeper, full_back, wing_back, centre_half, half_back, wing_half, outside_forward, inside_forward, centre_forward, centre_back, defensive_midfielder, attacking_midfielder, centre_midfielder, wide_midfielder, winger, sweeper}` (no anachronistic relabeling; `secondary_positions` uses the same set). Mapping from each specific role to its group:

| Specific position | Group |
|---|---|
| `goalkeeper` | goalkeeper (the one specific role whose name equals its group) |
| `full_back`, `wing_back`, `centre_back`, `sweeper` | defender |
| `defensive_midfielder`, `attacking_midfielder`, `centre_midfielder`, `wide_midfielder`, `wing_half`, `half_back` | midfielder (`wing_half` and `half_back` stayed in midfield in the WM formation) |
| `outside_forward`, `inside_forward`, `centre_forward`, `winger` | forward (`winger` is the modern name for the outside forward; `wide_midfielder` stays midfielder) |
| `centre_half` | Era-dependent (P-1b-7): midfielder through 1924-25, defender from 1925-26 (validation default); assigned per record from sources; a differing record is flagged for review, never auto-corrected. |

`centre_half` and `centre_back` are different historical names for related roles; both stay in the vocabulary (no anachronistic relabelling).

Sided source labels (e.g. "left full-back") normalize to the unsided role; raw source labels stay in provenance (`sources.csv`). `position_group` is an assigned value with its own status, not a pure derivation of `primary_position`: the mapping table above is the default plus a validation check — a mismatch between group and specific role flags the record for review and is never auto-corrected.
- **P-1b-6 nationality vs nation_code — OWNER-APPROVED 2026-10-25.** *Recommend:* `nationality` is a person attribute (citizenship / national identity, possibly multiple) stored as documented country names — no FK to `nations.csv` (which identifies national-team entities per Part 1 §1); no own reference table now; add one only if Stage 12 shows analytical need (U-5).
- **P-1b-7 Era-dependent position group for `centre_half`. (OWNER-APPROVED 2026-10-25, as amended)** *Recommend:* until the 1925 offside-law change, `centre_half` was a midfielder; afterwards the WM formation made it the third defender, while the wing half-backs stayed in midfield. Validation default as per the P-1b-5 mapping table (midfielder through 1924-25, defender from 1925-26), assigned per record from sources; a differing record is flagged for review, never auto-corrected. Clubs adopted the change over several seasons.

*End of Part 1b — APPROVED (owner approval recorded 2026-10-25): P-1b-1 through P-1b-7 OWNER-APPROVED 2026-10-25. Later passes were authorized and approved separately (see the status table above).*

---

## Part 2a — MUFC club domains: reference and competition-level fields

**Status:** Pass 2a fully drafted (2a-1, 2a-2, 2a-3a to 2a-3e); P-2a-1 to P-2a-9 and P-2a-11 to P-2a-30 OWNER-APPROVED; P-2a-10 PROPOSED — decided in Pass 2b.

### Dataset 11 — `competitions.csv` (reference; SPEC §8.1)

One row = one distinct era-scoped competition entity (Part 1 §4 row 11). Key: `competition_code`. A change in a competition's name, structure, or governing body across eras gets its own row with its own validity period — never retroactive relabeling of an existing row (§8.1; Part 1 §1). Per-row provenance via `sources.csv` (Part 1 §3): raw labels are observations (`data_origin` = `raw_observation`), while `competition_code` and `normalized_competition_name` are project assignments (`data_origin` = `normalized`, confirmed per U-2).

| Field | Type | Req/Opt | Value-state handling | Validation rules | Notes |
|---|---|---|---|---|---|
| `competition_code` | text; UPPER_SNAKE_CASE `[A-Z][A-Z0-9_]{2,39}` (P-2a-1) | Required — primary key | None — identifier; no status column. | Unique in file; never reused or reassigned; assigned when the row is created and documented there (§8.1 stable identity). | Key for datasets 3–5 and international competition grains where used (Part 1 §4 rows 3–5, 11); illustrative: `FA_CUP`, `FIRST_DIV` (Part 1 §1). |
| `raw_competition_name` | text list, pipe-separated documented variants (P-2a-2) | Required — ≥1 item | None — each item is a directly observed source label; no status column. | Non-empty items only; verbatim as documented (no normalization); no duplicate items within a row. | §8.1 "preserve the original competition name"; raw labels also kept in per-row provenance (`sources.csv`). |
| `normalized_competition_name` | text | Required | None — project-assigned label (a normalization decision, not an observation); disputes → conflict record (§9 deferred). | Non-null; stable for the life of the row; era-specific when the competition changes across eras (§8.1: no retroactive rewriting). | Grouping key for the overlap rule (P-2a-4); one row per distinct era-scoped entity (Part 1 §4 row 11). |
| `competition_category` | enum; set {`league`, `cup`, `preseason_trophy`, `other`} (U-8 — RESOLVED by owner ruling 2026-10-27) | Required | Value + `competition_category_status`; an assigned value with its own status (Part 1b pattern for `position_group`). | Exactly one token when present; `other` requires the reason in provenance/notes. | Competitive competitions only (P-2a-5); Community Shield and UEFA Super Cup = `preseason_trophy` (modern nomenclature applied to historical data; original names stay in `raw_competition_name`); neither is a cup nor a normal competition; season attribution for both follows the U-1 owner ruling. |
| `competition_scope` | enum {`domestic`, `european`, `international`} — domestic = national leagues and cups; european = UEFA-organized and, by modern nomenclature, its forerunners (Inter-Cities Fairs Cup); international = FIFA-organized or world-level club events (FIFA Club World Cup, Intercontinental Cup) | Required — every row of `competitions.csv` (owner ruling 2026-10-27) | None — project-assigned classification per era-scoped entity; no status column. | Consistency with `competition_category`: `league` rows must be `domestic`; `cup` and `other` rows may be `domestic`, `european` or `international`; `preseason_trophy` rows may be `domestic` or `european`. | Purpose (owner ruling 2026-10-27): summarize domestic vs European success at club, season and player level.
| `participant_type` | enum {`club`, `national_team`} | Required — every row of `competitions.csv` | None — project-assigned classification per era-scoped entity; no status column. | Rows used by club datasets (#2–#6) must be `club`; rows used by international datasets (#7–#8) must be `national_team` (Part 1 §4.2 rule 7). | Examples: Champions League = `european` + `club`; UEFA European Championship = `european` + `national_team`; FIFA Club World Cup = `international` + `club`; FIFA World Cup = `international` + `national_team`. |
| `edition_title` | text | Optional ("where useful," §8.1) | Value + `edition_title_status`; blank when no distinct documented title exists (state per evidence: `unknown` / `not_tracked`). | Free text; leave blank rather than duplicating `normalized_competition_name`. | Era-specific formal/official title of the edition where distinct from the display label (§8.1 "competition edition or era-specific title"). |
| `governing_body` | text, as documented | Optional ("where useful," §8.1) | Value + `governing_body_status`. | Store as documented; do not infer modern bodies for earlier eras. | A change of governing body is one reason to split rows (§8.1). Illustrative only: The Football Association, UEFA. |
| `valid_from` | season_id `YYYY-YY` (Part 1 §1) | Required — a row without a known start is not yet creatable; flag for review instead | None — bound, evidenced via provenance; no status column. | ≤ `valid_to` when both present; no two rows sharing `normalized_competition_name` may have overlapping validity ranges (P-2a-4). | Era-scoping per §8.1: an era change gets its own row with its own validity period. Where a source gives a bare year, apply the U-1 owner-ruling mapping. |
| `valid_to` | season_id `YYYY-YY` (Part 1 §1) | Optional — blank = open-ended (still current in this form) | None — as `valid_from`. | See `valid_from` rules. | Open-ended end by convention, not a stored value (P-2a-4). |

### Decisions (Pass 2a-1) — P-2a-1 to P-2a-5 OWNER-APPROVED 2026-10-27

- **P-2a-1 competition_code format — OWNER-APPROVED 2026-10-27.** *Recommend:* UPPER_SNAKE_CASE code `[A-Z][A-Z0-9_]{2,39}` (e.g. `FA_CUP`, `FIRST_DIV`), stable per era-scoped entity; assigned when the row is created and never reused or reassigned (D-01 pattern). *Alternative considered:* numeric surrogate (`C#####`) — rejected: codes are join keys visible in published CSVs, and descriptive codes aid source mapping (§8.1) without a lookup.
- **P-2a-2 Multiple documented raw names — OWNER-APPROVED 2026-10-27.** *Recommend:* pipe-separated list of all documented variants (Part 1b P-1b-2 multi-valued pattern); no ordering semantics; the canonical label is `normalized_competition_name`. *Alternative considered:* single primary raw name with other variants provenance-only — rejected: §8.1 requires preserving original names, and sources cite multiple variants for the same era.
- **P-2a-3 Normalized name vs edition title — OWNER-APPROVED 2026-10-27.** *Recommend:* `normalized_competition_name` is the project's display label for that exact era-scoped entity (era-specific where needed); `edition_title` holds a distinct source-documented official/formal title only, blank otherwise (§8.1 lists both capabilities). *Alternative considered:* treat them as synonyms and drop one — rejected: §8.1 requires "raw name," "normalized name," and "edition or era-specific title" separately.
- **P-2a-4 Validity semantics — OWNER-APPROVED 2026-10-27.** *Recommend:* inclusive season range in `season_id` (Part 1 §1); blank `valid_to` = open-ended to present; `valid_from` required; `valid_to` optional, blank = open-ended; no overlapping validity ranges among rows sharing `normalized_competition_name`. *Alternative considered:* calendar years for bounds — rejected: the U-1 owner ruling already maps bare source years to seasons, and all MUFC-relevant competitions are season-based.
- **P-2a-5 Scope: competitive only — OWNER-APPROVED 2026-10-27.** *Recommend:* `competitions.csv` covers competitive competitions only; friendlies are exhibition or training matches, get no `competition_code`, and are not competitive appearances. Testimonials and other noncompetitive events likewise get no code at this grain (§2.1 rule 7 distinguishes them). The Community Shield and UEFA Super Cup are competitions in `competitions.csv` and count as competitive. Owner rationale (2026-10-27): the Community Shield and UEFA Super Cup are included as competitive because entry is earned by winning a league or cup competition, which separates them from friendlies; competitive status does not depend on when in the season they are played. If match-level data is ever adopted (U-7), a category or separate table for such events can be added then. *Alternative considered:* include a `friendly`/`testimonial` category — rejected: it would pollute the "competitive appearance" definition carried by dataset #3's grain (§2.1, §4.2).

*Note (club vs country):* no player-level club/country field is needed in `competitions.csv`; the split comes from the dataset (`mufc_*` vs `international_*`) joined to `participant_type`. "Usually one nation, not always" is supported by the composite key of `international_careers.csv`, (canonical_player_id, nation_code) (Part 1 §4 row 7).

### Unresolved questions (Pass 2a-1)

- **U-8.** Competition category taxonomy — RESOLVED by owner ruling 2026-10-27 (category set updated same day). SPEC §8.1 requires a "competition category" but defines no values; the set is now {`league`, `cup`, `preseason_trophy`, `other`} (owner ruling 2026-10-27): Community Shield and UEFA Super Cup form their own `preseason_trophy` category — modern nomenclature applied to historical data, original names stay in `raw_competition_name`; neither is a cup nor a normal competition. Season attribution for both follows the U-1 owner ruling.
- **U-9.** Family grouping across eras: no field currently links multiple era rows of the same competition family (e.g. First Division → Premier League); `normalized_competition_name` + validity ranges is the working convention. Add a parent/family key only if Stage 2+ reconnaissance shows demonstrated need (U-5 pattern). No decision now.

### Dataset 3 — `mufc_competition_stats.csv` playing-time fields (SPEC §2.1)

**Status:** DRAFTED 2026-10-27 (sub-pass 2a-2 of Pass 2a; owner authorized Pass 2a on 2026-10-27). P-2a-6 to P-2a-9 OWNER-APPROVED 2026-10-27 (as amended); P-2a-1 to P-2a-4 OWNER-APPROVED 2026-10-27. Scope: dataset #3 `mufc_competition_stats.csv`, playing-time fields only — key/link fields and the appearance/start/substitute/minutes measures of SPEC §2.1 at grain player × season × normalized competition (Part 1 §4 row 3), plus the definitions below. Remaining §2.1–§2.2 fields of dataset #3 stay in sub-pass 2a-3. Conventions per Part 1: identifiers (§1), value-state vocabulary (§2 — seven tokens + sibling `<metric>_status` columns per D-03; precision qualifier columns per D-05), provenance (§3); grain and key per Part 1 §4 row 3.

One row = one player × one MUFC season × one normalized competition (Part 1 §4 row 3); composite key `(canonical_player_id, season_id, competition_code)`. Provenance per Part 1 §3 via `sources.csv`: each metric observation carries the Part 1 §3 fields (`source`, `retrieved_at`, `data_origin`, …). This grain is the parent of dataset 2 — seasonal rows must be reproducible from these validated records (§4.2 rules 4–5; Part 1 §4 row 2) — and the same underlying performance is never counted twice because it appears in overlapping source tables (§4.2 rule 5; dedupe via `source_record_id`).

**Competitive appearance (definition).** An appearance in a match belonging to a competition present in `competitions.csv`. Per P-2a-5 (OWNER-APPROVED 2026-10-27): friendlies (exhibition/training matches) and testimonials are NOT competitive appearances and carry no `competition_code`; the Community Shield and UEFA Super Cup ARE competitions in `competitions.csv` and count as competitive. **Season membership.** A row exists per P-2a-6 below; `season_id` is assigned per the U-1 owner-ruling bare-year mapping (§1), which also governs Community Shield / UEFA Super Cup attribution (U-8).

| Field | Type | Req/Opt | Value-state treatment | Validation rules | Notes |
|---|---|---|---|---|---|
| `canonical_player_id` | text, `P#####` (Part 1 §1, D-01) | Required — key component | None — identifier; no status column. | Must reference an existing dataset-1 row (`mufc_players.csv`, Part 1 §4 row 1); part of the composite PK (Part 1 §4 row 3). | FK → dataset 1, 1:N from players (Part 1 §4 relationship summary). |
| `season_id` | season_id `YYYY-YY` (Part 1 §1) | Required — key component | None — key; the attribution is evidenced via provenance, not a status column. | Format `YYYY-YY`; bare-year source labels mapped per the U-1 owner ruling (§1) before storage; must fall within the validity range of the referenced `competitions.csv` row (P-2a-4). | Part of the composite PK; super-cup season attribution follows the same U-1 ruling. |
| `competition_code` | text, UPPER_SNAKE_CASE `[A-Z][A-Z0-9_]{2,39}` (P-2a-1) | Required — key component | None — identifier; no status column. | Must reference an existing `competitions.csv` row (dataset 11); only competitive competitions carry codes — friendlies/testimonials never do (P-2a-5, OWNER-APPROVED); Community Shield and UEFA Super Cup (category `preseason_trophy`) are valid values (U-8). | Part of the composite PK; lookup target per P-2a-1. |
| `appearances` | integer | Required column; value NULL unless a state supports a number | Value + `appearances_status` (Part 1 §2 seven tokens) + `appearances_precision` (`exact` default / `at_least` / `partial`, D-05). | Counts competitive appearances only (P-2a-5); ≥ 1 when status is `observed`; `zero` requires an explicit source-recorded zero (row-existence rule P-2a-6); era where sources never recorded the statistic → `not_tracked`; no evidence at all → `unknown`, never stored as 0 (Part 1 §2); precision `partial` = verified over part of the season scope only, not a total (Part 1 §2). | Total competitive appearances for the triple; decomposed into `starts` + `substitute_appearances` (P-2a-7). |
| `starts` | integer | Required column; value NULL unless a state supports a number | Value + `starts_status` + `starts_precision`. | Matches in which the player began the match. When all of `appearances`, `starts`, `substitute_appearances` are present and exact/observed, `starts` + `substitute_appearances` must equal `appearances` — mismatch flags for review, never auto-corrected; conflicting source values → `disputed` (Part 1 §2 precedence). Era states per P-2a-9. | Distinct concept from appearance and minutes (§2.1 rule 1); stored as observed where documented, not derived (P-2a-7). |
| `substitute_appearances` | integer | Required column; value NULL unless a state supports a number | Value + `substitute_appearances_status` + `substitute_appearances_precision`. | Matches in which the player entered from the bench. Reconciliation and disputed handling as for `starts`; era states per P-2a-9. "Substitute appearances out" (§2.1) is a separate source-specific measure — not stored here (U-10). | Distinct concept per §2.1 rule 1; raw source label kept in provenance (`sources.csv`). |
| `minutes` | integer (whole minutes) | Required column; value NULL unless a state supports a number | Value + `minutes_status` + `minutes_precision`. | Lower bound: raw `"90+"` → value `90`, precision `at_least` (Part 1 §2, D-05); partial season coverage → `partial`; no established figure → `unknown` (blank, never 0); era where sources never recorded minutes → `not_tracked`; explicit source-recorded zero → `zero`. | Finest playing-time measure (§2.1); feeds dataset 2 seasonal totals and any later percentage calculations (§4.2 rules 4–5, 8). |

### Decisions (Pass 2a-2) — P-2a-6 to P-2a-9 OWNER-APPROVED 2026-10-27 (as amended)

- **P-2a-6 Season membership / row existence — OWNER-APPROVED 2026-10-27 (as amended).** *Recommend:* one row per `(player, season, competition)` when at least one competitive appearance is documented for that triple, or a source explicitly records zero appearances in it (stored `zero`). No squad-membership-only rows: registration does not imply availability (§2.1 rules 1 and 3), so a player with no documented appearance in the triple gets no row — absence here is not evidence of non-participation elsewhere. *Alternative considered:* one row per registered player × each competition of the season — rejected: would fabricate mostly-`unknown` cells, against §2.1 rules 1–3 and Part 1 §2 (unknown never becomes zero). Rows with `appearances` of `zero` or with no established count are excluded when deriving `mufc_first_season` / `mufc_last_season` (at least one appearance required, per P-1b-4).
- **P-2a-7 Metric set and decomposition — OWNER-APPROVED 2026-10-27 (as amended).** *Recommend:* four metric pairs at this sub-pass — `appearances`, `starts`, `substitute_appearances`, `minutes` — each value + `_status` (D-03) + `_precision` (D-05); `appearances` is the total, decomposed into starts + substitute appearances; reconciliation rule as in the table (no auto-correction). SPEC §8.3 allows deriving `starts` as appearances minus substitute appearances in only after the source definitions, coverage and counting rules are verified for the dataset and period; such a value is stored `calculated` with a `derivation_rule`, and no such derivation is used until that verification exists. *Alternative considered:* store only the decomposition and derive totals — rejected: sources commonly report totals without a start/sub split (§2.1 lists them separately, rules 1–2), and derivation would force `calculated` status on most rows, requiring clean non-disputed inputs + `derivation_rule` (Part 1 §2; §4.2 rule 8).
- **P-2a-8 Lower-bound minutes and partial counts — OWNER-APPROVED 2026-10-27 (as amended).** *Recommend:* store per Part 1 §2 / D-05: raw `"90+"` → value `90`, status per evidence, precision `at_least`; a count verified over only part of the season scope → precision `partial`, never presented as a total; no established figure → state `unknown`; era where sources never tracked the statistic → `not_tracked`. An approximate source value (for example "c. 1,200") is not converted (SPEC §8.2): the stored value stays `unknown` with the raw value kept in provenance, unless the source states it as a lower bound ("1,200+"), which is stored as `at_least`. *Alternative considered:* dedicated lower-bound/partial columns — rejected: D-05 already chose the precision-column approach for exactly this case.
- **P-2a-9 Era handling of the four metrics — OWNER-APPROVED 2026-10-27 (as amended).** *Recommend:* no fixed calendar cutoff; per-record state chosen by evidence per Part 1 §2: statistic never recorded in that era/competition → `not_tracked`; records existed but are lost/incomplete → `unknown`; explicit source-recorded zero → `zero`. The `not_tracked` vs `unknown` choice is a record-level judgment documented in provenance. *Alternative considered:* hard era boundary (e.g., pre-1890 = not tracked) — rejected: tracking quality varies by competition and region; evidence, not date, is the criterion (Part 1 §2).

### Unresolved questions (Pass 2a-2)

- **U-10.** "Substitute appearances out" (§2.1): a source-specific measure recorded only where sources do so (§2.1 rule 6 keeps original source definitions). Not in this sub-pass's core metric set; raw values stay provenance-only until Stage 2+ reconnaissance identifies which sources record it (U-5/U-9 pattern). No decision now.
- **U-11.** Derived playing-time percentages (§2.1: percentage of available/playable minutes, starting-XI percentage) deferred to 2a-3 — **RESOLVED by P-2a-28 (sub-pass 2a-3e; OWNER-APPROVED 2026-10-28):** no percentage field is created now; any stored calculated percentage or rate must record its exact denominator and have both numerator and denominator supported (§2.1 requirements 4–5). Denominators depend on squad/matchday documentation whose era coverage is unknown until Stage 2+ (§4.2 rules 4–5, 8); re-open then if sources support it.
- **U-12.** `competition_scope` value for world-level club events — **RESOLVED by owner ruling 2026-10-27:** world-level club events (FIFA Club World Cup, Intercontinental Cup) = `international`.
- **U-13.** Scope values for specific historical competitions — RESOLVED by owner rulings 2026-10-27: Inter-Cities Fairs Cup = `european`; Intercontinental Cup = `international`; national-team tournaments classified by organizer (UEFA-run = european, FIFA-run = international) with participant_type = `national_team`.

### Owner rulings recorded 2026-10-27 — `preseason_trophy` category and `competition_scope` field

- **P-2a-10 Aggregates computable with/without `preseason_trophy`. OWNER-APPROVED 2026-10-29 (satisfied by P-2b-6 to P-2b-8).** *Recommend:* every aggregate (dataset 2 seasonal rows, career totals) must be computable both with and without `category = preseason_trophy`, and by `competition_scope`; competition-level rows are the source of truth; the exposure method (parallel columns vs filter) is decided in Pass 2b. *Alternative considered:* folding the trophies into normal totals with no way to separate them — rejected (owner ruling).
- **P-2a-11 Simplify categories via `competition_scope`. OWNER-APPROVED 2026-10-27 (applied).** *Recommend:* simplify categories to {`league`, `cup`, `preseason_trophy`, `other`} since `competition_scope` now carries domestic vs European. *Alternative considered:* keep separate domestic and international cup categories — redundant with scope; the category-to-scope consistency rule in the field table above was rewritten when applied. The owner's UEFA/FIFA scope ruling means `cup` no longer determines scope, which strengthens the case for collapsing to `cup`.

### Owner request recorded 2026-12-05 — minor competitions added

- **P-2a-31 Minor competitions MUFCInfo does not cover.** The owner asked (2026-12-05) for the matches in these competitions to be added "even though they are not FA or League Cup competitions", categorised as domestic, European and so on. Applied in `competitions.csv` as: `WATNEY_CUP` (Watney Cup, 1970–73) = `preseason_trophy`, `domestic`, and its matches carry `counts_as_competitive` = `false` (owner ruling 2026-12-05: "Preseason should not count towards official games"); `FOOTBALL_LEAGUE_SUPER_CUP` (Screen Sport Super Cup, 1985–86) = `cup`, `domestic`; `CENTENARY_TROPHY` (Football League Centenary Trophy, 1988–89) = `cup`, `domestic`; `LANCASHIRE_CUP` (Lancashire Senior Cup; the two 1943 wartime matches carry `counts_as_competitive` = `false`) = `cup`, `domestic`; `ANGLO_ITALIAN_CUP` (Anglo-Italian Cup, 1970–96) = `cup`, `european`. The Anglo-Italian Cup was not UEFA-organised; it is placed in `european` because it was a cross-border competition between English and Italian clubs, which extends the `competition_scope` definition above. Owner confirmed `european` for the Anglo-Italian Cup on 2026-12-05.
- **P-2a-33 Pre-season rule and its one exception (owner ruling 2026-12-05).** Pre-season matches do not count toward official games. The only exception is the Charity Shield / Community Shield and the UEFA Super Cup: they are earned by the previous season's achievements and are prestigious silverware, so their matches count as official (`counts_as_competitive` = `true`) while keeping `competition_category` = `preseason_trophy`. `competitions.csv` now lists `UEFA_SUPER_CUP` as `preseason_trophy` (it had been built as `cup`, against row 243). Match rows come from mufc1878.com (MUFCInfo has none), with round, attendance and extra time from the Wikipedia season pages; no line-ups exist for them, so they add no player statistics.
- **P-2a-32 Wikipedia as a secondary source (owner ruling 2026-12-05).** "MUFCInfo should stay the authority. Wikipedia info can be copied into the main stats as a secondary source, not primary." Applied: Wikipedia never overwrites a MUFCInfo value. It fills `yellow_cards` in `mufc_seasonal_stats.csv` (season totals from the Wikipedia season pages; MUFCInfo does not track them; competition-level yellow cards stay `not_tracked`). In `sources.csv` a Wikipedia row is added for each player-season it touches: `source_record_id` = `yellow_cards`, `apps_and_goals_agree` (the MUFCInfo row then becomes `verification_status` = `corroborated`) or `differs:<groups>` (both rows get `conflict_status` = `resolved`, MUFCInfo kept; the figures are in `data/review/wiki_comparison.csv`). Captaincy: where Wikipedia names a different captain, MUFCInfo's captain stays `Yes` and Wikipedia's choice is recorded in `captaincy_notes` (with `seasonal_captain` = `Unknown` for a player who had no row).

### Owner request recorded 2026-12-06 — calculated player statistics

- **P-2a-34 Fill calculable fields.** The owner asked (2026-12-06) to "fill the data gap with calculated values". `tools/calculated_stats/fill_calculated.py` fills, in datasets 2 and 3: `clean_sheets` and `goals_conceded` for goalkeepers from line-ups, minutes and opponent goal minutes (`GK_FROM_LINEUP_AND_SCORE_v1`; outfield players `not_applicable`; a clean sheet needs 60+ minutes in a match without conceding); `winning_goals` from `mufc_match_winning_goals.csv` (`WINNING_GOALS_FROM_MATCH_TABLE_v1`); and `penalties_missed`, `penalties_saved`, `penalties_taken` from hand-checked MUFCInfo match notes (`PENALTY_EVENTS_FROM_MATCH_NOTES_v1`, all `at_least`). This applies the "adequate supporting evidence" condition of rows 419–421 as: the goalkeeper on the pitch is identified by the match line-up and position, and goals are timed by the source's scorer minutes. No MUFCInfo value changes.

### 2a-3a — performance fields: attacking core

**Status:** DRAFTED 2026-10-28 (sub-pass 2a-3a of Pass 2a; owner authorized Pass 2a on 2026-10-27). P-2a-12 to P-2a-15 and P-2a-30 are OWNER-APPROVED 2026-10-28 (see Decisions below). Scope: dataset #3 `mufc_competition_stats.csv`, attacking-core performance fields only — goals, assists, winning_goals, shots, shots_on_target, chances_created of SPEC §2.2 at grain player × season × normalized competition (Part 1 §4 row 3), plus the definitions below. Remaining §2.2 attacking fields of dataset #3 (`penalties_taken`, `penalties_scored`, `penalties_missed`, own goals, key passes) stay in later sub-passes. Conventions per Part 1: identifiers (§1), value-state vocabulary (§2 — seven tokens + sibling `<metric>_status` columns per D-03; precision qualifier columns per D-05), provenance (§3); grain and composite key as for the playing-time fields above (Part 1 §4 row 3).

**Goals (definition).** Per SPEC §2.2 requirement 1, `goals` counts only goals scored by the player in MUFC competitive matches — i.e., matches belonging to a competition present in `competitions.csv`, with friendlies and testimonials excluded per P-2a-5. Own goals are NOT included: SPEC §2.2 lists own goals as their own attacking-performance metric (stored under their own field when that sub-pass lands). Shootout kicks are not addressed by SPEC §2.2; until U-14 is resolved, no `goals` value may include shootout kicks.

**Winning goal (definition).** OWNER RULING 2026-10-28. In a match MUFC wins, the winning goal is the MUFC goal that gives MUFC the lead it never loses, scored at any minute: precisely MUFC's goal number (opponent's final goals + 1). A goal that first gave a lead can stop being the winning goal if the opponent later scores. Examples: 2-0 → first goal; 2-1 → second goal; 3-1 → second goal. Matches not won have no winning goal.

| Field | Type | Req/Opt | Value-state treatment | Validation rules | Notes |
|---|---|---|---|---|---|
| `goals` | integer | Required column; value NULL unless a state supports a number | Value + `goals_status` (Part 1 §2 seven tokens) + `goals_precision` (`exact` default / `at_least` / `partial`, D-05). | MUFC competitive-match goals only (§2.2 requirement 1); own goals excluded — separate SPEC §2.2 metric, stored under their own field in a later sub-pass; shootout kicks: no value may include them until U-14 is resolved (SPEC silent); explicit source-recorded zero → `zero`; era where sources never recorded the statistic → `not_tracked`; no evidence at all → `unknown`, never stored as 0 (Part 1 §2). | Attacking-core metric (SPEC §2.2); feeds dataset-2 seasonal totals and later career aggregates (§4.2 rules 4–5, 8); raw source label kept in provenance (`sources.csv`). |
| `assists` | integer | Required column; value NULL unless a state supports a number | Value + `assists_status` (Part 1 §2 seven tokens) + `assists_precision` (`exact` default / `at_least` / `partial`, D-05). | Source-documented assists only — must not be derived without adequate supporting evidence (§2.2 requirement 5); era where sources never recorded assists → `not_tracked` (Part 1 §2 example); no evidence at all → `unknown`, never stored as 0; conflicting source values → `disputed` (Part 1 §2 precedence). | Era coverage of assist records is a record-level judgment documented in provenance; raw source label kept in `sources.csv`. |
| `winning_goals` | integer | Required column; value NULL unless a state supports a number | Value + `winning_goals_status` (Part 1 §2 seven tokens) + `winning_goals_precision` (`exact` default / `at_least` / `partial`, D-05). | Classification per the winning-goal definition above (owner ruling 2026-10-28); once a match dataset exists, it can be calculated from the match-level goal sequence plus final score (`calculated` + `derivation_rule`, non-disputed inputs only, Part 1 §2) (U-5/U-7); a source-documented count may be stored `observed` only if the source's definition is documented as matching this one — otherwise the value stays `unknown` and the source count and definition stay in provenance; no derivation from team results or other metrics (§2.2 requirements 4–5); unknown never becomes zero. | Depends on match-level evidence (U-5/U-7); see P-2a-14 and U-16. |
| `shots` | integer | Required column; value NULL unless a state supports a number | Value + `shots_status` (Part 1 §2 seven tokens) + `shots_precision` (`exact` default / `at_least` / `partial`, D-05). | May not exist for older eras (§2.2 era caveat): per-record state chosen by evidence — era where sources never recorded shots → `not_tracked`; records existed but are lost/incomplete → `unknown`; explicit source-recorded zero → `zero`. Absence of a recorded statistic is not evidence of zero (§2.2; Part 1 §2). | Modern metric (SPEC §2.2 era caveat); see P-2a-15 and U-15. |
| `shots_on_target` | integer | Required column; value NULL unless a state supports a number | Value + `shots_on_target_status` (Part 1 §2 seven tokens) + `shots_on_target_precision` (`exact` default / `at_least` / `partial`, D-05). | Era treatment as for `shots`. Where both `shots` and `shots_on_target` are present and exact/observed, `shots_on_target` ≤ `shots` — mismatch flags for review, never auto-corrected (P-2a-7 pattern); conflicting source values → `disputed` (Part 1 §2 precedence). | Subset of `shots`; modern metric per era caveat; see P-2a-15 and U-15. |
| `chances_created` | integer | Required column; value NULL unless a state supports a number | Value + `chances_created_status` (Part 1 §2 seven tokens) + `chances_created_precision` (`exact` default / `at_least` / `partial`, D-05). | May not exist for older eras (§2.2 era caveat): per-record state chosen by evidence as above; no derivation from other metrics or team results (§2.2 requirement 4); absence of a recorded statistic is not evidence of zero (Part 1 §2). | Modern metric alongside key passes (out of scope this sub-pass); see P-2a-15 and U-15. |

### Decisions (Pass 2a-3a) — OWNER-APPROVED 2026-10-28

- **P-2a-12 Attacking-core metric set for this sub-pass — OWNER-APPROVED 2026-10-28.** *Recommend:* six metric pairs at this sub-pass — `goals`, `assists`, `winning_goals`, `shots`, `shots_on_target`, `chances_created` — each value + `_status` (D-03) + `_precision` (D-05), extending existing dataset #3 rows at the same grain; remaining §2.2 attacking fields (`penalties_taken`, `penalties_scored`, `penalties_missed`, own goals, key passes) stay in later 2a sub-passes. *Alternative considered:* take all §2.2 attacking metrics now — rejected: owner task scope limits this pass to the six above (no silent scope expansion).
- **P-2a-13 Goals definition and exclusions — OWNER-APPROVED 2026-10-28.** *Recommend:* `goals` = player goals in MUFC competitive matches only (§2.2 requirement 1; competition membership per P-2a-5). Own goals excluded from `goals`: SPEC §2.2 lists them as their own attacking metric, stored under their own field when that sub-pass lands. Shootout kicks: not addressed by the SPEC — no `goals` value may include shootout kicks until U-14 is resolved (conservative default pending a ruling). *Alternative considered:* count own goals / shootout conversions into `goals` with flag columns — rejected pending owner ruling: the SPEC lists them separately, and inventing a combined definition would violate §2.2 requirement 3 (preserve source definitions).
- **P-2a-14 Winning-goal classification and default state until match evidence exists — OWNER-APPROVED 2026-10-28.** *Recommend:* classification per the winning-goal definition above (owner ruling 2026-10-28); while no match-level dataset exists (U-5/U-7), `winning_goals` stays `unknown`; once a match dataset exists, it can be calculated from the match-level goal sequence plus final score (`calculated` + `derivation_rule`, non-disputed inputs only, Part 1 §2); a source-documented count may be stored `observed` only if the source's definition is documented as matching this one — otherwise the value stays `unknown` and the source count and definition stay in provenance; no derivation from team results or other metrics (§2.2 requirements 4–5). *Alternative considered:* omit the column until match data exists — rejected: D-03's wide format keeps every metric column present so states stay explicit (unknown is never zero, Part 1 §2).
- **P-2a-15 Era handling for shots-family and chances-created metrics — OWNER-APPROVED 2026-10-28.** *Recommend:* no fixed calendar cutoff; per-record state chosen by evidence as in P-2a-9: era/competition where sources never recorded the metric → `not_tracked` (§2.2 era caveat); records existed but are lost/incomplete → `unknown`; explicit source-recorded zero → `zero`. The `not_tracked` vs `unknown` choice is a record-level judgment documented in provenance. *Alternative considered:* hard era boundary (e.g., pre-1980s = not tracked) — rejected: tracking quality varies by competition and region; evidence, not date, is the criterion (Part 1 §2).
- **P-2a-30 Winning-goal edge cases (own goals, extra time, shootouts, two-legged ties) — OWNER-APPROVED 2026-10-28 (owner confirmed all four edge cases).** *Recommend:* per the owner ruling 2026-10-28 recorded in the winning-goal definition above: an opponent own goal that is the deciding goal credits no MUFC player; extra-time goals count toward the match score (the final score includes extra time); matches decided by shootout after being level at the end of extra time have no winning goal; two-legged ties are judged per match, not per tie.

### Unresolved questions (Pass 2a-3a)

- **U-14.** Shootout kicks in `goals`: SPEC §2.2 does not address shootout conversions; until resolved, no `goals` value may include them (P-2a-13). Stage 2+ source reconnaissance will establish which eras/sources record shootout kicks. No decision now.
- **U-15.** Era availability of shots / shots on target / chances created: §2.2 says modern metrics "may not exist for older eras"; per-record state by evidence (P-2a-9 pattern) until Stage 2+ source reconnaissance establishes which competitions and eras track them. No decision now.
- **U-16.** Match-level evidence for `winning_goals`: U-5/U-7 remain open; no match dataset is in scope yet, so the metric will mostly be `unknown` (P-2a-14). Any future match-level dataset must record scorer, goal order, an own-goal flag and the final score (including extra time) to support the derivation per the winning-goal definition. Grain/timing of any future match dataset are still undecided. No decision now.

### 2a-3b — performance fields: penalties, own goals, key passes

**Status:** DRAFTED 2026-10-28 (sub-pass 2a-3b of Pass 2a; owner authorized Pass 2a on 2026-10-27). P-2a-16 to P-2a-19 are OWNER-APPROVED 2026-10-28 (see Decisions below). Scope: dataset #3 `mufc_competition_stats.csv`, penalty-kick, own-goal, and key-pass fields only — penalties_taken, penalties_scored, penalties_missed, own_goals, key_passes of SPEC §2.2 at grain player × season × normalized competition (Part 1 §4 row 3), plus the definitions below. With sub-pass 2a-3a, all enumerated attacking metrics of dataset #3 in SPEC §2.2 are now defined across the two sub-passes; only the "other documented attacking metrics" catch-all remains open to later passes. Conventions per Part 1: identifiers (§1), value-state vocabulary (§2 — seven tokens + sibling `<metric>_status` columns per D-03; precision qualifier columns per D-05), provenance (§3); grain and composite key as for the playing-time fields above (Part 1 §4 row 3).

**Penalty trio.** `penalties_taken`, `penalties_scored`, `penalties_missed` count the player's penalty kicks in MUFC competitive matches (§2.2 requirement 1; P-2a-5). Operational semantics are PROPOSED in P-2a-17: taken = attempts from the spot; scored = attempts resulting in goals, counted within `goals`; missed = attempts not resulting in goals (saved or off target). Shootout kicks may not be included in any of these metrics until U-14 is resolved (consistent with 2a-3a's handling of `goals`).

**Own goals.** `own_goals` counts own goals attributed to the player in MUFC competitive matches — a separate SPEC §2.2 metric, never added to `goals` (consistent with 2a-3a). Source attribution conventions vary across sources (U-18).

**Key passes.** `key_passes` per source documentation (§2.2); named explicitly as a modern metric that "may not exist for older eras" (§2.2 era caveat) — per-record state by evidence (P-2a-19 pattern; U-19).

| Field | Type | Req/Opt | Value-state treatment | Validation rules | Notes |
|---|---|---|---|---|---|
| `penalties_taken` | integer | Required column; value NULL unless a state supports a number | Value + `penalties_taken_status` (Part 1 §2 seven tokens) + `penalties_taken_precision` (`exact` default / `at_least` / `partial`, D-05). | Penalty-kick attempts in MUFC competitive matches (§2.2 requirement 1); where all three penalty metrics are exact/observed, `penalties_scored` + `penalties_missed` ≤ `penalties_taken` — mismatch flags for review, never auto-corrected (P-2a-7 pattern); conflicting source values → `disputed` (Part 1 §2 precedence); explicit source-recorded zero → `zero`; era where sources never recorded the statistic → `not_tracked`; no evidence at all → `unknown`, never stored as 0 (Part 1 §2). | Penalty-kick metric (SPEC §2.2); semantics and reconciliation per P-2a-17; see U-17. |
| `penalties_scored` | integer | Required column; value NULL unless a state supports a number | Value + `penalties_scored_status` (Part 1 §2 seven tokens) + `penalties_scored_precision` (`exact` default / `at_least` / `partial`, D-05). | Penalty goals in MUFC competitive matches; counted within `goals` per P-2a-17 — where both `goals` and `penalties_scored` are exact/observed, `goals` ≥ `penalties_scored`; mismatch flags for review, never auto-corrected (P-2a-7 pattern); shootout kicks excluded until U-14 is resolved; part of the penalty-trio reconciliation as above; explicit source-recorded zero → `zero`; era state by evidence (`not_tracked` / `unknown`); unknown is never stored as 0. | Penalty-kick metric (SPEC §2.2); feeds the `goals` validation rule; see U-17. |
| `penalties_missed` | integer | Required column; value NULL unless a state supports a number | Value + `penalties_missed_status` (Part 1 §2 seven tokens) + `penalties_missed_precision` (`exact` default / `at_least` / `partial`, D-05). | Penalty attempts not resulting in goals, per P-2a-17's proposed semantics; where all three penalty metrics are exact/observed, `penalties_scored` + `penalties_missed` ≤ `penalties_taken` — mismatch flags for review, never auto-corrected (P-2a-7 pattern); conflicting source values → `disputed`; explicit source-recorded zero → `zero`; era state by evidence (`not_tracked` / `unknown`); unknown is never stored as 0. | Penalty-kick metric (SPEC §2.2); not derivable while missing — stays in its evidence-based state (P-2a-17); see U-17. |
| `own_goals` | integer | Required column; value NULL unless a state supports a number | Value + `own_goals_status` (Part 1 §2 seven tokens) + `own_goals_precision` (`exact` default / `at_least` / `partial`, D-05). | Own goals attributed to the player in MUFC competitive matches (§2.2; source attribution per U-18); separate metric — never added to `goals` (consistent with 2a-3a), and no derivation from conceded totals or team results (§2.2 requirement 4); stored only where source-documented (`observed` with provenance) — era state by evidence otherwise: explicit zero → `zero`, sources never recorded in that era → `not_tracked`; unknown is never stored as 0 (Part 1 §2). | Separate SPEC §2.2 metric; see P-2a-18 and U-18. |
| `key_passes` | integer | Required column; value NULL unless a state supports a number | Value + `key_passes_status` (Part 1 §2 seven tokens) + `key_passes_precision` (`exact` default / `at_least` / `partial`, D-05). | May not exist for older eras (§2.2 era caveat names key passes explicitly): per-record state chosen by evidence — era where sources never recorded key passes → `not_tracked`; records existed but are lost/incomplete → `unknown`; explicit source-recorded zero → `zero`. Absence of a recorded statistic is not evidence of zero (§2.2; Part 1 §2); no derivation from other metrics or team results (§2.2 requirement 4). | Modern metric (SPEC §2.2 era caveat); see P-2a-19 and U-19. |

### Decisions (Pass 2a-3b) — OWNER-APPROVED 2026-10-28

- **P-2a-16 Penalty / own-goal / key-pass metric set for this sub-pass — OWNER-APPROVED 2026-10-28.** *Recommend:* five metric pairs at this sub-pass — `penalties_taken`, `penalties_scored`, `penalties_missed`, `own_goals`, `key_passes` — each value + `_status` (D-03) + `_precision` (D-05), extending existing dataset #3 rows at the same grain; with sub-pass 2a-3a, all enumerated attacking metrics of SPEC §2.2 for dataset #3 are now defined (the "other documented attacking metrics" catch-all remains open to later passes). *Alternative considered:* split the penalty trio from key passes into separate later sub-passes — rejected: owner task scope covers all five in 2a-3b (no silent deferral or expansion).
- **P-2a-17 Penalty-trio semantics and reconciliation — OWNER-APPROVED 2026-10-28.** *Recommend:* `penalties_taken` = penalty-kick attempts from the spot; `penalties_scored` = attempts resulting in goals, counted within `goals` (§2.2 lists penalties scored among attacking performance; a penalty goal is a goal by the player in an MUFC competitive match per 2a-3a's definition of `goals`) — where both are exact/observed, `goals` ≥ `penalties_scored`; `penalties_missed` = attempts not resulting in goals (saved or off target) — where all three are exact/observed, `penalties_scored` + `penalties_missed` ≤ `penalties_taken`. Mismatch flags for review and is never auto-corrected (P-2a-7 pattern); conflicting source values → `disputed` (Part 1 §2 precedence); where a source records only some of the trio, the missing metrics stay in their evidence-based state rather than being derived. Shootout kicks: excluded from all penalty metrics until U-14 is resolved, consistent with 2a-3a's handling of `goals`. *Alternative considered:* derive `penalties_missed` = taken − scored — rejected: forces `calculated` status on most rows and requires clean non-disputed inputs (Part 1 §2; §4.2 rule 8), while some sources record misses directly and others not at all (§2.2 requirement 3 preserves source definitions).
- **P-2a-18 Own goals: separate metric — OWNER-APPROVED 2026-10-28.** *Recommend:* `own_goals` = own goals attributed to the player in MUFC competitive matches, stored as its own field; never added to or derived from `goals` (SPEC §2.2 lists own goals separately among attacking performance; consistent with 2a-3a's exclusion), and no derivation from team conceded totals or other metrics (§2.2 requirement 4); stored only where source-documented (`observed` with provenance) — per-record state by evidence otherwise (`not_tracked` / `unknown` / `zero`); attribution of an own goal to a specific player is source-dependent (U-18). *Alternative considered:* fold own goals into `goals` with a flag column — rejected: the SPEC lists them separately, and inventing a combined definition would violate §2.2 requirement 3 (preserve source definitions), as in P-2a-13.
- **P-2a-19 Era handling for penalty, own-goal, and key-pass metrics — OWNER-APPROVED 2026-10-28.** *Recommend:* no fixed calendar cutoff; per-record state chosen by evidence as in P-2a-9/P-2a-15: era/competition where sources never recorded the metric → `not_tracked`; records existed but are lost/incomplete → `unknown`; explicit source-recorded zero → `zero`. Key passes are named explicitly as a modern metric that "may not exist for older eras" (§2.2 era caveat), so expect widespread `not_tracked` in early eras; penalty kicks and own goals are likewise judged per record by evidence, with no fixed boundary. The `not_tracked` vs `unknown` choice is a record-level judgment documented in provenance. *Alternative considered:* hard era boundary (e.g., pre-1980s = not tracked for key passes) — rejected: tracking quality varies by competition and region; evidence, not date, is the criterion (Part 1 §2).

### Unresolved questions (Pass 2a-3b)

- **U-17.** Penalty-trio recording conventions: sources may record only some of taken / scored / missed for a given era or source (e.g., attempts without misses); per-record state by evidence (P-2a-9 pattern) until Stage 2+ source reconnaissance establishes which competitions, eras, and sources record all three. No decision now.
- **U-18.** Own-goals attribution: sources vary on whether own goals are attributed to individual players at all — some historical records may carry team-level totals only; per-record state by evidence until Stage 2+ reconnaissance identifies sources that attribute own goals to specific players. No decision now.
- **U-19.** Era availability of key passes: §2.2 names key passes as a modern metric that "may not exist for older eras"; per-record state by evidence (P-2a-19) until Stage 2+ source reconnaissance establishes which competitions and eras track them. No decision now.

### 2a-3c — performance fields: defensive

**Status:** DRAFTED 2026-10-28 (sub-pass 2a-3c of Pass 2a; owner authorized Pass 2a on 2026-10-27). P-2a-20 to P-2a-22 are OWNER-APPROVED 2026-10-28 (see Decisions below). Scope: dataset #3 `mufc_competition_stats.csv`, defensive performance fields only — tackles, interceptions, clearances, blocks of SPEC §2.2 at grain player × season × normalized competition (Part 1 §4 row 3), plus the definitions below; raw values and source definitions are preserved before normalization (§2.2 requirement 3). With this sub-pass all four enumerated defensive metrics of dataset #3 in SPEC §2.2 are defined; only the "other documented defensive metrics" catch-all remains open to later passes. Conventions per Part 1: identifiers (§1), value-state vocabulary (§2 — seven tokens + sibling `<metric>_status` columns per D-03; precision qualifier columns per D-05), provenance (§3); grain and composite key as for the playing-time fields above (Part 1 §4 row 3).

**Defensive metrics.** `tackles`, `interceptions`, `clearances`, `blocks` count the player's defensive actions in MUFC competitive matches, per source documentation (§2.2 requirement 1; P-2a-5). Source definitions are preserved before normalization (§2.2 requirement 3): where sources differ on what a metric counts (e.g., tackles attempted vs tackles won; blocks of shots vs blocks of crosses), different definitions are not merged into one value — each stored value keeps its source's own definition, conflicting values → `disputed`, and the recording approach is PROPOSED in P-2a-22.

| Field | Type | Req/Opt | Value-state treatment | Validation rules | Notes |
|---|---|---|---|---|---|
| `tackles` | integer | Required column; value NULL unless a state supports a number | Value + `tackles_status` (Part 1 §2 seven tokens) + `tackles_precision` (`exact` default / `at_least` / `partial`, D-05). | Named explicitly as a modern metric that "may not exist for older eras" (§2.2 era caveat): per-record state chosen by evidence (P-2a-21) — era where sources never recorded tackles → `not_tracked`; records existed but are lost/incomplete → `unknown`; explicit source-recorded zero → `zero`. MUFC competitive matches only (§2.2 requirement 1); no derivation from team results or other metrics (§2.2 requirement 4). Source definitions preserved, not merged (e.g., tackles attempted vs tackles won; §2.2 requirement 3); conflicting source values → `disputed` (Part 1 §2 precedence). Absence of a recorded statistic is not evidence of zero (§2.2; Part 1 §2) — unknown is never stored as 0. | Modern metric (SPEC §2.2 era caveat names tackles explicitly); see P-2a-20, P-2a-21, P-2a-22 and U-20/U-21. |
| `interceptions` | integer | Required column; value NULL unless a state supports a number | Value + `interceptions_status` (Part 1 §2 seven tokens) + `interceptions_precision` (`exact` default / `at_least` / `partial`, D-05). | May not exist for older eras (§2.2 era caveat): per-record state chosen by evidence as for `tackles` (P-2a-21) — era where sources never recorded interceptions → `not_tracked`; records existed but are lost/incomplete → `unknown`; explicit source-recorded zero → `zero`. MUFC competitive matches only (§2.2 requirement 1); no derivation from team results or other metrics (§2.2 requirement 4). Source definitions preserved, not merged across differing counting conventions (§2.2 requirement 3); conflicting source values → `disputed` (Part 1 §2 precedence). Absence of a recorded statistic is not evidence of zero — unknown is never stored as 0. | Modern defensive metric (SPEC §2.2 era caveat); see P-2a-20, P-2a-21, P-2a-22 and U-20/U-21. |
| `clearances` | integer | Required column; value NULL unless a state supports a number | Value + `clearances_status` (Part 1 §2 seven tokens) + `clearances_precision` (`exact` default / `at_least` / `partial`, D-05). | May not exist for older eras (§2.2 era caveat): per-record state chosen by evidence as for `tackles` (P-2a-21) — era where sources never recorded clearances → `not_tracked`; records existed but are lost/incomplete → `unknown`; explicit source-recorded zero → `zero`. MUFC competitive matches only (§2.2 requirement 1); no derivation from team results or other metrics (§2.2 requirement 4). Source definitions preserved, not merged across differing counting conventions (§2.2 requirement 3); conflicting source values → `disputed` (Part 1 §2 precedence). Absence of a recorded statistic is not evidence of zero — unknown is never stored as 0. | Modern defensive metric (SPEC §2.2 era caveat); see P-2a-20, P-2a-21, P-2a-22 and U-20/U-21. |
| `blocks` | integer | Required column; value NULL unless a state supports a number | Value + `blocks_status` (Part 1 §2 seven tokens) + `blocks_precision` (`exact` default / `at_least` / `partial`, D-05). | May not exist for older eras (§2.2 era caveat): per-record state chosen by evidence as for `tackles` (P-2a-21) — era where sources never recorded blocks → `not_tracked`; records existed but are lost/incomplete → `unknown`; explicit source-recorded zero → `zero`. MUFC competitive matches only (§2.2 requirement 1); no derivation from team results or other metrics (§2.2 requirement 4). Source definitions preserved, not merged (e.g., blocks of shots vs blocks of crosses; §2.2 requirement 3); conflicting source values → `disputed` (Part 1 §2 precedence). Absence of a recorded statistic is not evidence of zero — unknown is never stored as 0. | Modern defensive metric (SPEC §2.2 era caveat); see P-2a-20, P-2a-21, P-2a-22 and U-20/U-21. |

### Decisions (Pass 2a-3c) — OWNER-APPROVED 2026-10-28

- **P-2a-20 Defensive metric set for this sub-pass — OWNER-APPROVED 2026-10-28.** *Recommend:* four metric pairs at this sub-pass — `tackles`, `interceptions`, `clearances`, `blocks` — each value + `_status` (D-03) + optional `_precision` (D-05), extending existing dataset #3 rows at the same grain; with 2a-3c all four enumerated defensive metrics of SPEC §2.2 for dataset #3 are defined (the "other documented defensive metrics" catch-all remains open to later passes). *Alternative considered:* defer some defensive metrics to a later sub-pass — rejected: owner task scope covers all four in 2a-3c (no silent deferral or expansion).
- **P-2a-21 Era handling for defensive metrics — OWNER-APPROVED 2026-10-28.** *Recommend:* no fixed calendar cutoff; per-record state chosen by evidence as in P-2a-9/P-2a-15: era/competition where sources never recorded the metric → `not_tracked` (§2.2 era caveat); records existed but are lost/incomplete → `unknown`; explicit source-recorded zero → `zero`. Tackles are named explicitly as a modern metric that "may not exist for older eras" (§2.2 era caveat), so expect widespread `not_tracked` in early eras; interceptions, clearances, and blocks are likewise judged per record by evidence, with no fixed boundary. The `not_tracked` vs `unknown` choice is a record-level judgment documented in provenance. *Alternative considered:* hard era boundary (e.g., pre-1980s = not tracked) — rejected: tracking quality varies by competition and region; evidence, not date, is the criterion (Part 1 §2).
- **P-2a-22 Preservation of source definitions for defensive metrics — OWNER-APPROVED 2026-10-28.** *Recommend:* per SPEC §2.2 requirement 3, store each metric's raw value together with its source's definition before any normalization: where sources differ on what a metric counts (e.g., tackles attempted vs tackles won; blocks of shots vs blocks of crosses), the differing values are kept in their own evidence-based states and never merged into one combined value — conflicting values → `disputed` (Part 1 §2 precedence); record each source's definition as a provenance note in `sources.csv` alongside the existing raw-label convention (Part 1 §3). *Alternative considered:* add a dedicated `<metric>_definition` qualifier column per metric — more explicit, but widens every defensive row and duplicates content already carried by provenance; keep as fallback if the owner prefers structured definition tracking.

### Unresolved questions (Pass 2a-3c)

- **U-20.** Era availability of defensive metrics: §2.2 names tackles explicitly as a modern metric that "may not exist for older eras"; interceptions, clearances, and blocks are judged per record by evidence (P-2a-21) until Stage 2+ source reconnaissance establishes which competitions and eras track them. No decision now.
- **U-21.** Source definition variants: sources may count these metrics differently — e.g., tackles attempted vs tackles won; blocks of shots vs crosses — and counting conventions for interceptions and clearances also vary by source; per-record state by evidence until Stage 2+ reconnaissance maps each source's definitional convention (recording approach per P-2a-22, approved). No decision now.

### 2a-3d — performance fields: goalkeeping

**Status:** DRAFTED 2026-10-28 (sub-pass 2a-3d of Pass 2a; owner authorized Pass 2a on 2026-10-27). P-2a-23 to P-2a-25 are OWNER-APPROVED 2026-10-28 (see Decisions below). Scope: dataset #3 `mufc_competition_stats.csv`, goalkeeping performance fields only — saves, clean sheets, goals conceded, penalties saved of SPEC §2.2 at grain player × season × normalized competition (Part 1 §4 row 3), plus the definitions below. With sub-pass 2a-3d all four named goalkeeping metrics of dataset #3 in SPEC §2.2 are defined; only the "other documented goalkeeper metrics" catch-all and the disciplinary performance family remain open to later passes. Conventions per Part 1: identifiers (§1), value-state vocabulary (§2 — seven tokens + sibling `<metric>_status` columns per D-03; precision qualifier columns per D-05), provenance (§3); grain and composite key as for the playing-time fields above (Part 1 §4 row 3).

**Goalkeeping attribution.** Each metric counts goalkeeper-attributed performance in MUFC competitive matches only (§2.2 requirement 1; competition membership per P-2a-5). The four are position-specific metrics (§2.2 requirement 7): for outfield (non-goalkeeper) players they are **inapplicable, not zero** — status `not_applicable` with value NULL, never stored or published as 0 (Part 1 §2 token; its worked example is exactly clean sheets for an outfield player). Goalkeeper attribution at record level follows source documentation; where it cannot be established the metric stays in its evidence-based state (`unknown`, or `not_tracked` where the era never recorded it), not zero.

**Clean sheets and goals conceded.** Per §2.2 requirements 3–5 these two metrics must not be inferred from team results alone, nor derived without adequate supporting evidence (requirement 5 names clean sheets explicitly): match scorelines do not establish how many clean sheets or goals-conceded events are attributable to a given player (e.g., multiple goalkeepers in one season). Source definitions are preserved and never merged before normalization (§2.2 requirement 3): where sources differ — e.g., clean sheet when the goalkeeper played the whole match vs part of it, attribution across keepers for goals conceded — the differing values remain in their own evidence-based states (conflicting → `disputed`, Part 1 §2 precedence) and each source's definition is recorded as a provenance note per P-2a-25 (PROPOSED).

**Saves and penalties saved.** Saves is treated as a modern metric under the era pattern of P-2a-9/P-2a-15: no fixed calendar cutoff; per-record state chosen by evidence — era/competition where sources never recorded saves → `not_tracked`; records existed but are lost/incomplete → `unknown`; explicit source-recorded zero → `zero` (absent ≠ zero, §2.2). Penalties saved is likewise judged per record and may not be derived from the penalty trio of 2a-3b without match-level evidence: per P-2a-17's proposed semantics missed = saved or off target, so it is independent of the player's own penalty trio of 2a-3b: it counts penalties by opponents that the goalkeeper saved, while `penalties_missed` counts the player's own missed kicks, and the two are not checked against each other.

| Field | Type | Req/Opt | Value-state treatment | Validation rules | Notes |
|---|---|---|---|---|---|
| `saves` | integer | Required column; value NULL unless a state supports a number | Value + `saves_status` (Part 1 §2 seven tokens) + `saves_precision` (`exact` default / `at_least` / `partial`, D-05). | Goalkeeper-attributed saves in MUFC competitive matches (§2.2 requirement 1); outfield players → `not_applicable`, not zero (Part 1 §2; §2.2 requirement 7). Modern metric under era pattern P-2a-9/P-2a-15: era where sources never recorded saves → `not_tracked`; records existed but lost/incomplete → `unknown`; explicit source-recorded zero → `zero`. Absence of a recorded statistic is not evidence of zero (§2.2; Part 1 §2); no derivation from other metrics or team results (§2.2 requirement 4). | Modern metric (era pattern per P-2a-9/P-2a-15); see P-2a-24 and U-22. |
| `clean_sheets` | integer | Required column; value NULL unless a state supports a number | Value + `clean_sheets_status` (Part 1 §2 seven tokens) + `clean_sheets_precision` (`exact` default / `at_least` / `partial`, D-05). | Goalkeeper-attributed clean sheets in MUFC competitive matches; must not be inferred from team results alone or derived without adequate supporting evidence (§2.2 requirements 4–5 — names clean sheets explicitly); outfield players → `not_applicable`, not zero (Part 1 §2 — its worked example is exactly this metric). Source definitions preserved, never merged before normalization (§2.2 requirement 3; P-2a-25); conflicting source values → `disputed` (Part 1 §2 precedence); explicit source-recorded zero → `zero`; era state by evidence (`not_tracked` / `unknown`); unknown is never stored as 0. | Position-specific goalkeeper metric (§2.2 requirement 7); see P-2a-23 to P-2a-25 and U-23. |
| `goals_conceded` | integer | Required column; value NULL unless a state supports a number | Value + `goals_conceded_status` (Part 1 §2 seven tokens) + `goals_conceded_precision` (`exact` default / `at_least` / `partial`, D-05). | Goalkeeper-attributed goals conceded in MUFC competitive matches; must not be inferred from team results alone (§2.2 requirement 4) or derived without adequate supporting evidence (requirement 5); outfield players → `not_applicable`, not zero (Part 1 §2). Source definitions preserved, never merged before normalization (§2.2 requirement 3; P-2a-25); conflicting source values → `disputed` (Part 1 §2 precedence); explicit source-recorded zero → `zero`; era state by evidence (`not_tracked` / `unknown`); unknown is never stored as 0. | Position-specific goalkeeper metric (§2.2 requirement 7); see P-2a-23 to P-2a-25 and U-23. |
| `penalties_saved` | integer | Required column; value NULL unless a state supports a number | Value + `penalties_saved_status` (Part 1 §2 seven tokens) + `penalties_saved_precision` (`exact` default / `at_least` / `partial`, D-05). | Goalkeeper-attributed penalties saved in MUFC competitive matches (§2.2 requirement 1); outfield players → `not_applicable`, not zero (Part 1 §2; §2.2 requirement 7). Per-record state by evidence: era where sources never recorded the metric → `not_tracked`; records existed but lost/incomplete → `unknown`; explicit source-recorded zero → `zero`. Not derivable from the penalty trio of 2a-3b without match-level evidence; independent of the player's own penalty trio (it counts penalties by opponents that the goalkeeper saved, not the player's own missed kicks), so it is not checked against `penalties_missed`; unknown is never stored as 0. | Goalkeeper metric, independent of the player's own penalty trio; see P-2a-24 and U-22. |

### Decisions (Pass 2a-3d) — OWNER-APPROVED 2026-10-28

- **P-2a-23 Goalkeeping metric set and position-specific inapplicability for this sub-pass — OWNER-APPROVED 2026-10-28.** *Recommend:* four metric pairs at this sub-pass — `saves`, `clean_sheets`, `goals_conceded`, `penalties_saved` — each value + `_status` (D-03) + optional `_precision` (D-05), extending existing dataset #3 rows at the same grain; with 2a-3d all four named goalkeeping metrics of SPEC §2.2 for dataset #3 are defined (the "other documented goalkeeper metrics" catch-all remains open to later passes). The four are position-specific (§2.2 requirement 7): for outfield (non-goalkeeper) players they are inapplicable, not zero — status `not_applicable` with value NULL, using the Part 1 §2 token as-is (its worked example is exactly clean sheets for an outfield player); never stored or published as 0 (Part 1 §2). *Alternative considered:* store 0 for outfield players' goalkeeping metrics — rejected: violates the canonical rule that missing, unrecorded, and inapplicable values must not be stored as 0; Part 1 §2 reserves `zero` for evidence-supported zeros.
- **P-2a-24 Era handling for goalkeeping metrics — OWNER-APPROVED 2026-10-28.** *Recommend:* no fixed calendar cutoff; per-record state chosen by evidence as in P-2a-9/P-2a-15: era/competition where sources never recorded the metric → `not_tracked` (§2.2 era caveat); records existed but are lost/incomplete → `unknown`; explicit source-recorded zero → `zero`. Saves is treated as a modern metric under that pattern — §2.2's era caveat names tackles, shots, and key passes explicitly, so expect widespread `not_tracked` for saves in early eras; clean sheets, goals conceded, and penalties saved are likewise judged per record by evidence (longer tracking history expected, no fixed boundary). The `not_tracked` vs `unknown` choice is a record-level judgment documented in provenance. *Alternative considered:* hard era boundary — rejected: tracking quality varies by competition and region; evidence, not date, is the criterion (Part 1 §2), and absence of a recorded statistic must not be interpreted as zero (§2.2).
- **P-2a-25 Preservation of source definitions for clean sheets and goals conceded — OWNER-APPROVED 2026-10-28.** *Recommend:* per SPEC §2.2 requirement 3, store each metric's raw value together with its source's definition before any normalization: clean sheets and goals conceded must not be inferred from team results alone (requirement 4) nor derived without adequate supporting evidence (requirement 5 — names clean sheets explicitly). Where sources define the metrics differently — e.g., clean sheet when the goalkeeper played the whole match vs part of it; attribution across multiple goalkeepers in a season for goals conceded — the differing values are kept in their own evidence-based states and never merged into one combined value (conflicting → `disputed`, Part 1 §2 precedence); each source's definition is recorded as a provenance note in `sources.csv` alongside the existing raw-label convention (Part 1 §3), extending P-2a-22's approach for defensive metrics. *Alternative considered:* add a dedicated `<metric>_definition` qualifier column per metric — more explicit, but widens every goalkeeping row and duplicates content already carried by provenance; keep as fallback if the owner prefers structured definition tracking.

### Unresolved questions (Pass 2a-3d)

- **U-22.** Era availability of goalkeeping metrics: §2.2's era caveat names tackles, shots, and key passes but not saves explicitly; per-record state by evidence (P-2a-9/P-2a-15 pattern) until Stage 2+ source reconnaissance establishes which competitions and eras track saves and goalkeeper statistics generally. No decision now.
- **U-23.** Source definition variants for clean sheets and goals conceded: sources may define these metrics differently — e.g., clean sheet when the goalkeeper played the whole match vs part of it; attribution across multiple goalkeepers in a season — and goals-conceded counting conventions vary by source; per-record state by evidence until Stage 2+ reconnaissance maps each source's definitional convention (recording approach per P-2a-25, approved). No decision now.


### 2a-3e — performance fields: disciplinary

**Status:** DRAFTED 2026-10-28 (sub-pass 2a-3e of Pass 2a; owner authorized Pass 2a on 2026-10-27). P-2a-26 to P-2a-29 are OWNER-APPROVED 2026-10-28 (see Decisions below). Scope: dataset #3 `mufc_competition_stats.csv`, disciplinary performance fields only — yellow cards, second-yellow dismissals, straight red cards, total red cards of SPEC §2.2 at grain player × season × normalized competition (Part 1 §4 row 3). With sub-pass 2a-3e all enumerated SPEC §2.2 performance metrics for dataset #3 are now defined across sub-passes 2a-3a to 2a-3e; only the "other documented" catch-all clauses (attacking, defensive, goalkeeper) remain open to later passes per P-2a-29.

**Disciplinary performance.** Each metric counts card events involving the player in MUFC competitive matches only (§2.2 requirement 1; competition membership per P-2a-5). Era states follow the evidence pattern of P-2a-9/P-2a-15: no fixed calendar cutoff — era/competition where sources never recorded cards → `not_tracked`; records existed but are lost/incomplete → `unknown`; explicit source-recorded zero → `zero`. Source definitions are preserved before normalization (§2.2 requirement 3): whether the yellow that precedes a second-yellow dismissal is counted in `yellow_cards` is not stated by SPEC §2.2 — recorded as open question U-24, with each source definition kept per record (U-24).

| Field | Type | Req/Opt | Value-state treatment | Validation rules | Notes |
|---|---|---|---|---|---|
| `yellow_cards` | integer | Required column; value NULL unless a state supports a number | Value + `yellow_cards_status` (Part 1 §2 seven tokens) + `yellow_cards_precision` (`exact` default / `at_least` / `partial`, D-05). | Yellow cards shown to the player in MUFC competitive matches (§2.2 requirement 1; P-2a-5). Whether this includes the yellow that precedes a second-yellow dismissal is not stated by SPEC §2.2 — per-record state by evidence, preserving each source definition before normalization (§2.2 requirement 3); conflicting source values → `disputed` (Part 1 §2 precedence) (U-24). Explicit source-recorded zero → `zero`; era where sources never recorded the statistic → `not_tracked`; no evidence at all → `unknown`, never stored as 0 (Part 1 §2). | Disciplinary metric (SPEC §2.2); see P-2a-26 and U-24. |
| `second_yellow_dismissals` | integer | Required column; value NULL unless a state supports a number | Value + `second_yellow_dismissals_status` (Part 1 §2 seven tokens) + `second_yellow_dismissals_precision` (`exact` default / `at_least` / `partial`, D-05). | Dismissals resulting from a second yellow card in an MUFC competitive match (§2.2 requirement 1; P-2a-5). Per-record state by evidence as for `yellow_cards`: era where sources never recorded → `not_tracked`; records existed but lost/incomplete → `unknown`; explicit source-recorded zero → `zero`. Counting relationship to `yellow_cards` per U-24 (SPEC silent); conflicting source values → `disputed` (Part 1 §2 precedence). Unknown is never stored as 0. | Disciplinary metric (SPEC §2.2); input to the `total_red_cards` derivation (P-2a-27); see U-24. |
| `straight_red_cards` | integer | Required column; value NULL unless a state supports a number | Value + `straight_red_cards_status` (Part 1 §2 seven tokens) + `straight_red_cards_precision` (`exact` default / `at_least` / `partial`, D-05). | Straight red cards shown to the player in an MUFC competitive match (§2.2 requirement 1; P-2a-5); no derivation from other metrics or team results (§2.2 requirement 4). Per-record state by evidence as for `yellow_cards` (`not_tracked` / `unknown` / `zero`); conflicting source values → `disputed`; unknown is never stored as 0 (Part 1 §2). | Disciplinary metric (SPEC §2.2); input to the `total_red_cards` derivation (P-2a-27). |
| `total_red_cards` | integer | Required column; value NULL unless a state supports a number | Value + `total_red_cards_status` (Part 1 §2 seven tokens) + `total_red_cards_precision` (`exact` default / `at_least` / `partial`, D-05). | Calculated as `second_yellow_dismissals` + `straight_red_cards`, status `calculated`, only where definitions permit reliable calculation (§2.2) and all inputs are exact and non-disputed (Part 1 §2; §4.2 rule 8); each calculated value records a `derivation_rule` id and version in provenance (Part 1 §3). Where either input is missing, unknown, or disputed the field stays in its evidence-based state — never derived from incomplete inputs (§4.2 rule 8: a disputed input makes the output non-authoritative; it inherits `disputed`). Explicit source-recorded zero → `zero`; era where sources never recorded red cards → `not_tracked`. | Derived disciplinary metric (SPEC §2.2, "where definitions permit reliable calculation"); see P-2a-27 and U-24. |

### Decisions (Pass 2a-3e) — OWNER-APPROVED 2026-10-28

- **P-2a-26 Disciplinary metric set for this sub-pass — OWNER-APPROVED 2026-10-28.** *Recommend:* four fields at this sub-pass — `yellow_cards`, `second_yellow_dismissals`, `straight_red_cards`, `total_red_cards` — each value + `_status` (D-03) + optional `_precision` (D-05), extending existing dataset #3 rows at the same grain; with 2a-3e all enumerated SPEC §2.2 performance metrics for dataset #3 are defined across sub-passes 2a-3a to 2a-3e (the "other documented" catch-all clauses remain open per P-2a-29). *Alternative considered:* defer `total_red_cards` — rejected: SPEC §2.2 lists it among the disciplinary metrics and its calculation rule is fully determined by Part 1 §2 / §4.2 rule 8 (P-2a-27).
- **P-2a-27 `total_red_cards` derivation — OWNER-APPROVED 2026-10-28.** *Recommend:* store `total_red_cards` with status `calculated` only where it is the sum of exact, non-disputed `second_yellow_dismissals` + `straight_red_cards` (Part 1 §2; §4.2 rule 8), recording a `derivation_rule` id and version in provenance (Part 1 §3); where either input is missing, unknown, or disputed the field stays in its evidence-based state — never derived from incomplete inputs, and per Part 1 §2 / §4.2 rule 8 a disputed input makes the output non-authoritative (`disputed`, not published as authoritative). *Alternative considered:* require a separately documented source figure for `total_red_cards` rather than computing it — rejected: §2.2 lists card types separately, so requiring a separate total figure would leave the field mostly blank while the sum is reliably computable from stored inputs; §2.2 "where definitions permit reliable calculation" is satisfied by P-2a-27 conditions.
- **P-2a-28 Percentages and rates rule (resolves U-11) — OWNER-APPROVED 2026-10-28.** *Recommend:* no percentage field is created now in dataset #3 (or any current dataset); the playing-time percentages deferred as U-11 (percentage of available/playable minutes, starting-XI percentage) are not added at this sub-pass. If a calculated percentage or rate is ever stored it must record its exact denominator and have both numerator and denominator defined and supported (§2.1 requirements 4–5), with the derivation recorded via `derivation_rule` (Part 1 §3; §4.2 rule 8). Denominators for playing-time percentages depend on squad/matchday documentation whose era coverage is unknown until Stage 2+ (§4.2 rules 4–5, 8) — re-open then if sources support it. *Alternative considered:* create the percentage columns now with mostly-`unknown` values — rejected: §2.1 requirement 4 forbids calculating rates without defined and supported numerator/denominator, and unknown is never stored as a placeholder for zero (Part 1 §2).
- **P-2a-29 "Other documented" catch-all metrics deferred — OWNER-APPROVED 2026-10-28.** *Recommend:* the SPEC §2.2 catch-all clauses — "other documented attacking metrics", "other documented defensive metrics", "other documented goalkeeper metrics" (and any additional relevant metric supported by sufficiently reliable sources and a documented definition) — are deferred until Stage 2+ source reconnaissance finds sources with a documented definition for each such metric; no catch-all fields are created now. *Alternative considered:* create generic `other_metric` rows/fields now — rejected: would store metrics without defined provenance or definitions, against §2.2 requirement 3 and Part 1 §2 (unknown is not zero).

### Unresolved questions (Pass 2a-3e)

- **U-24.** Yellow-card counting vs second-yellow dismissals: SPEC §2.2 lists "Yellow cards" and "Second-yellow dismissals" separately without stating whether the yellow that precedes a second-yellow dismissal is counted in `yellow_cards`; per-record state by evidence, preserving each source definition before normalization (§2.2 requirement 3) until Stage 2+ source reconnaissance establishes which sources include or exclude it. No decision now.

*End of Part 2a — fully drafted (2a-1, 2a-2, 2a-3a to 2a-3e); P-2a-1 to P-2a-9 and P-2a-11 to P-2a-30 OWNER-APPROVED; P-2a-10 OWNER-APPROVED 2026-10-29 (satisfied by P-2b-6 to P-2b-8).*

## Part 2b — mufc_seasonal_stats.csv (derived from mufc_competition_stats.csv)

### 2b-1a — grain, key, row existence

- **Grain and key.** One player × one season, all competitions combined. Key `(canonical_player_id, season_id)`; FK to dataset 1. Derived from dataset 3 (SPEC §4.2 rules 4–5): never hand-edited; every value reproducible from validated competition rows.
- **OWNER RULING 2026-10-28.** Headline seasonal totals combine ALL dataset-3 rows for the player-season, including `preseason_trophy` competitions — they are not excluded. P-2a-10 (separability) stays PROPOSED and is decided in sub-pass 2b-3.
- **P-2b-1 Row existence — OWNER-APPROVED 2026-10-29.** A seasonal row exists when at least one dataset-3 row exists for the player-season; all such rows are included regardless of competition category or scope. *Alternative considered:* require at least one non-`preseason_trophy` (competitive) dataset-3 row before a seasonal row may exist — rejected by the OWNER RULING 2026-10-28 above, which includes `preseason_trophy` rows in headline totals.
- **P-2b-2 Seasonal metric values — OWNER-APPROVED 2026-10-29.** Each seasonal metric is the sum of the matching dataset-3 values, status `calculated`, with `derivation_rule` id `dr_seasonal_sum` version 1 recorded in provenance (Part 1 §3; SPEC §4.2 rule 8); calculated only when no input is disputed (Part 1 §2). Output states for mixed inputs are defined in sub-pass 2b-1b. *Alternative considered:* store source-published headline totals as reported, status `observed` — rejected: SPEC §4.2 rules 4–5 make this dataset derived from dataset 3, never hand-edited and reproducible from validated competition rows.

### 2b-1b — status and precision propagation

| Input situation | Output value | Output status | Output precision |
|---|---|---|---|
| Any input `disputed` (rule 1) | — | `disputed`, not published as authoritative (Part 1 §2) | — |
| All inputs `zero` (rule 2) | 0 | `calculated` | `exact` |
| All inputs countable (`observed`, `zero`, `calculated`) and precision `exact` (rule 3) | Sum of the inputs | `calculated` | `exact` |
| Any countable input with precision `at_least`, no unknown inputs (rule 4) | Sum of the inputs | `calculated` | `at_least` |
| Any input with precision `partial` (rule 5) | Sum of the countable inputs — never presented as a season total | `calculated` | `partial` |
| Some inputs `unknown` or `not_tracked` while others are countable (rule 5) | Sum of the countable inputs — never presented as a season total | `calculated` | `partial` |
| All inputs `unknown` (rule 6) | NULL | `unknown` | — |
| All inputs `not_tracked` (rule 6) | NULL | `not_tracked` | — |
| Mix of only `unknown` and `not_tracked` inputs (rule 6) | NULL | `unknown` | — |
| `not_applicable` inputs alongside other inputs (rule 7) | Ignored — rules 1–6 apply to the remaining inputs | — | — |
| All inputs `not_applicable` (rule 7) | NULL | `not_applicable` | — |

- **P-2b-3 Status and precision propagation — OWNER-APPROVED 2026-10-29.** *Recommend:* for each seasonal metric, the output value/status/precision is determined by the input states of its dataset-3 rows per the table above; rules apply in listed order 1–7: (1) any input `disputed` → output `disputed`, not published as authoritative (Part 1 §2); (2) all inputs `zero` → value 0, status `calculated`, precision exact; (3) all inputs countable (`observed`, `zero`, `calculated`) and exact → sum, status `calculated`, precision exact; (4) any countable input with precision `at_least` (no unknown inputs) → sum, `calculated`, precision `at_least`; (5) any input precision `partial`, or some inputs `unknown` or `not_tracked` while others are countable → sum of the countable inputs, `calculated`, precision `partial`; never presented as a season total; (6) all inputs `unknown` → NULL, `unknown`; all inputs `not_tracked` → NULL, `not_tracked`; mix of only unknown and not_tracked → NULL, `unknown`; (7) `not_applicable` inputs are ignored; if all inputs are `not_applicable` → NULL, `not_applicable`. *Alternative considered* (rule 5): output precision `at_least`, since a sum of known parts is a lower bound for counts — rejected because Part 1 §2 reserves `at_least` for source-stated lower bounds.
- **U-25 (RESOLVED 2026-10-29).** Owner approved changing P-2b-3 rule 2: when all inputs are `zero` the output is value 0, status `calculated`, precision `exact`, because derived values must be identifiable as calculated (Part 1 §2; SPEC §7 rule 5).

### 2b-2 — seasonal columns

Key and helper fields (same table format as Part 1b; per-row provenance via `sources.csv`, Part 1 §3):

| Field | Type | Req/Opt | Value-state treatment | Validation rules | Notes |
|---|---|---|---|---|---|
| `canonical_player_id` | text, `P#####` (Part 1 §1, D-01) | Required — key component | None — identifier; no status column. | Must reference an existing dataset-1 row (`mufc_players.csv`, Part 1 §4 row 1); part of the composite PK (Part 1 §4 row 2). | FK → dataset 1, 1:N from players. |
| `season_id` | season_id `YYYY-YY` (Part 1 §1) | Required — key component | None — key; attribution is evidenced via provenance, not a status column. | Format `YYYY-YY`; bare-year source labels mapped per the U-1 owner ruling (§1); must fall within the validity range of the referenced `competitions.csv` rows (P-2a-4). | Part of the composite PK (Part 1 §4 row 2); super-cup season attribution follows the same U-1 ruling. |
| `competition_rows_included` | integer; derived, P-2b-4 (PROPOSED) | Proposed helper column; not part of the PK | Calculated from dataset-3 counts; exact when present. | Integer count of the dataset-3 rows summed for this player-season per P-2b-1 row existence. | Shows how many competitions fed the season totals; reproducible from validated competition rows (§4.2 rules 4–5). |

Metric columns — one row per metric:

| Field | Type | Defined in | Notes |
|---|---|---|---|
| `appearances` | integer | (2a-2, 2a-3a to 2a-3e) | sum of dataset-3 values per P-2b-2/P-2b-3; columns value + `appearances_status` + `appearances_precision`. |
| `starts` | integer | (2a-2, 2a-3a to 2a-3e) | sum of dataset-3 values per P-2b-2/P-2b-3; columns value + `starts_status` + `starts_precision`. |
| `substitute_appearances` | integer | (2a-2, 2a-3a to 2a-3e) | sum of dataset-3 values per P-2b-2/P-2b-3; columns value + `substitute_appearances_status` + `substitute_appearances_precision`. |
| `minutes` | integer | (2a-2, 2a-3a to 2a-3e) | sum of dataset-3 values per P-2b-2/P-2b-3; columns value + `minutes_status` + `minutes_precision`. |
| `goals` | integer | (2a-2, 2a-3a to 2a-3e) | sum of dataset-3 values per P-2b-2/P-2b-3; columns value + `goals_status` + `goals_precision`. |
| `assists` | integer | (2a-2, 2a-3a to 2a-3e) | sum of dataset-3 values per P-2b-2/P-2b-3; columns value + `assists_status` + `assists_precision`. |
| `winning_goals` | integer | (2a-2, 2a-3a to 2a-3e) | sum of dataset-3 values per P-2b-2/P-2b-3; columns value + `winning_goals_status` + `winning_goals_precision`. |
| `shots` | integer | (2a-2, 2a-3a to 2a-3e) | sum of dataset-3 values per P-2b-2/P-2b-3; columns value + `shots_status` + `shots_precision`. |
| `shots_on_target` | integer | (2a-2, 2a-3a to 2a-3e) | sum of dataset-3 values per P-2b-2/P-2b-3; columns value + `shots_on_target_status` + `shots_on_target_precision`. |
| `chances_created` | integer | (2a-2, 2a-3a to 2a-3e) | sum of dataset-3 values per P-2b-2/P-2b-3; columns value + `chances_created_status` + `chances_created_precision`. |
| `penalties_taken` | integer | (2a-2, 2a-3a to 2a-3e) | sum of dataset-3 values per P-2b-2/P-2b-3; columns value + `penalties_taken_status` + `penalties_taken_precision`. |
| `penalties_scored` | integer | (2a-2, 2a-3a to 2a-3e) | sum of dataset-3 values per P-2b-2/P-2b-3; columns value + `penalties_scored_status` + `penalties_scored_precision`. |
| `penalties_missed` | integer | (2a-2, 2a-3a to 2a-3e) | sum of dataset-3 values per P-2b-2/P-2b-3; columns value + `penalties_missed_status` + `penalties_missed_precision`. |
| `own_goals` | integer | (2a-2, 2a-3a to 2a-3e) | sum of dataset-3 values per P-2b-2/P-2b-3; columns value + `own_goals_status` + `own_goals_precision`. |
| `key_passes` | integer | (2a-2, 2a-3a to 2a-3e) | sum of dataset-3 values per P-2b-2/P-2b-3; columns value + `key_passes_status` + `key_passes_precision`. |
| `tackles` | integer | (2a-2, 2a-3a to 2a-3e) | sum of dataset-3 values per P-2b-2/P-2b-3; columns value + `tackles_status` + `tackles_precision`. |
| `interceptions` | integer | (2a-2, 2a-3a to 2a-3e) | sum of dataset-3 values per P-2b-2/P-2b-3; columns value + `interceptions_status` + `interceptions_precision`. |
| `clearances` | integer | (2a-2, 2a-3a to 2a-3e) | sum of dataset-3 values per P-2b-2/P-2b-3; columns value + `clearances_status` + `clearances_precision`. |
| `blocks` | integer | (2a-2, 2a-3a to 2a-3e) | sum of dataset-3 values per P-2b-2/P-2b-3; columns value + `blocks_status` + `blocks_precision`. |
| `saves` | integer | (2a-2, 2a-3a to 2a-3e) | sum of dataset-3 values per P-2b-2/P-2b-3; columns value + `saves_status` + `saves_precision`. |
| `clean_sheets` | integer | (2a-2, 2a-3a to 2a-3e) | sum of dataset-3 values per P-2b-2/P-2b-3; columns value + `clean_sheets_status` + `clean_sheets_precision`. |
| `goals_conceded` | integer | (2a-2, 2a-3a to 2a-3e) | sum of dataset-3 values per P-2b-2/P-2b-3; columns value + `goals_conceded_status` + `goals_conceded_precision`. |
| `penalties_saved` | integer | (2a-2, 2a-3a to 2a-3e) | sum of dataset-3 values per P-2b-2/P-2b-3; columns value + `penalties_saved_status` + `penalties_saved_precision`. |
| `yellow_cards` | integer | (2a-2, 2a-3a to 2a-3e) | sum of dataset-3 values per P-2b-2/P-2b-3; columns value + `yellow_cards_status` + `yellow_cards_precision`. |
| `second_yellow_dismissals` | integer | (2a-2, 2a-3a to 2a-3e) | sum of dataset-3 values per P-2b-2/P-2b-3; columns value + `second_yellow_dismissals_status` + `second_yellow_dismissals_precision`. |
| `straight_red_cards` | integer | (2a-2, 2a-3a to 2a-3e) | sum of dataset-3 values per P-2b-2/P-2b-3; columns value + `straight_red_cards_status` + `straight_red_cards_precision`. |
| `total_red_cards` | integer | (2a-2, 2a-3a to 2a-3e) | sum of dataset-3 values per P-2b-2/P-2b-3; columns value + `total_red_cards_status` + `total_red_cards_precision`. |

*Note (cross-checks):* the dataset-3 cross-check rules carry over to the seasonal level when inputs are exact and non-disputed: `starts + substitute_appearances = appearances`; `shots_on_target <= shots`; `penalties_scored + penalties_missed <= penalties_taken`; `goals >= penalties_scored`; `total_red_cards = second_yellow_dismissals + straight_red_cards`. Goalkeeper metrics for outfield players stay `not_applicable`.

- **P-2b-4 Helper column `competition_rows_included` — OWNER-APPROVED 2026-10-29.** Integer count of dataset-3 rows summed into the seasonal row, so users can see how many competitions fed the totals. *Alternative considered:* omit it; the count is derivable from dataset 3 on join.
- **P-2b-5 Cross-checks carry over to the seasonal level — OWNER-APPROVED 2026-10-29.** The dataset-3 cross-check rules apply to summed values whenever inputs are exact and non-disputed (see note above); goalkeeper metrics for outfield players stay `not_applicable`. *Alternative considered:* re-validate against dataset 3 at export time instead of stating the rule here.


### 2b-3 — roll-up for separability (implements P-2a-10)

**Status:** DRAFTED 2026-10-29 (sub-pass 2b-3 of Pass 2b; owner authorized Pass 2b on 2026-10-28). P-2b-6 to P-2b-8 are PROPOSED below, pending owner approval. Scope: one new derived dataset, `mufc_seasonal_breakdown.csv`, that keeps the preseason trophies separable from all other competitions (owner rulings 2026-10-27 and 2026-10-28) and supports domestic vs European summaries without widening `mufc_seasonal_stats.csv`. The headline totals in `mufc_seasonal_stats.csv` still combine all competitions, trophies included (owner ruling 2026-10-28).

**Grain and derivation.** `mufc_seasonal_breakdown.csv` is an optional additional dataset (SPEC §4.1; U-5 pattern). One row = one player × one season × one `competition_scope` × one `competition_category` that has at least one row in `mufc_competition_stats.csv` (dataset 3); scope and category come from `competitions.csv` via each dataset-3 row's `competition_code`. Composite key `(canonical_player_id, season_id, competition_scope, competition_category)`; FK → dataset 1. The dataset is derived and reproducible from dataset 3 and is never hand-edited (SPEC §4.2 rules 4–5). Values are sums of the matching dataset-3 values, with the status and precision rules of P-2b-2 and P-2b-3 (`derivation_rule` id `dr_seasonal_breakdown_sum`, version 1; provenance per Part 1 §3).

| Field | Type | Req/Opt | Value-state treatment | Validation rules | Notes |
|---|---|---|---|---|---|
| `canonical_player_id` | text, `P#####` (Part 1 §1, D-01) | Required — key component | None — identifier; no status column. | Must reference an existing dataset-1 row; part of the composite key. | FK → dataset 1. |
| `season_id` | season_id `YYYY-YY` (Part 1 §1) | Required — key component | None — key. | Format `YYYY-YY`; must match a season present in dataset 3 for the player. | Same season attribution as dataset 3 (U-1 ruling). |
| `competition_scope` | enum {`domestic`, `european`, `international`} | Required — key component | None — copied from `competitions.csv`. | Equals the `competition_scope` of the competitions of the summed dataset-3 rows. | Enables domestic vs European summaries (owner ruling 2026-10-27). |
| `competition_category` | enum {`league`, `cup`, `preseason_trophy`, `other`} | Required — key component | None — copied from `competitions.csv`. | Equals the `competition_category` of the competitions of the summed dataset-3 rows. | `preseason_trophy` rows stay separable from all others (owner rulings 2026-10-27, 2026-10-28). |
| `competition_rows_included` | integer | Required | None — a count, not an observation. | ≥ 1; equals the number of dataset-3 rows summed into this row. | Same helper as P-2b-4. |
| `appearances`, `starts`, `substitute_appearances`, `minutes`, `goals`, `assists` | integer | Required columns; value NULL unless a state supports a number | Value + `<metric>_status` + `<metric>_precision`, derived per P-2b-2 and P-2b-3 from the dataset-3 rows in the group. | The cross-checks of P-2b-5 apply to each row when inputs are exact and non-disputed; unknown never becomes zero. | Six core metrics only (P-2b-7); definitions in 2a-2 and 2a-3a. |

**Consistency rule and recipes.** For the six core metrics, summing a player-season's breakdown rows equals that player-season's headline totals in `mufc_seasonal_stats.csv` when inputs are exact and non-disputed. Totals excluding the preseason trophies = the sum of rows where `competition_category` is not `preseason_trophy`. Any other metric is split by filtering `mufc_competition_stats.csv` joined to `competitions.csv` on `competition_code`; no extra columns are added.

### Decisions (Pass 2b-3) — P-2b-6 to P-2b-8 OWNER-APPROVED 2026-10-29

- **P-2b-6 Breakdown dataset and grain — OWNER-APPROVED 2026-10-29.** *Recommend:* a derived dataset `mufc_seasonal_breakdown.csv` at grain player × season × `competition_scope` × `competition_category`, as described above. *Alternatives considered:* parallel "including trophies" / "excluding trophies" columns in `mufc_seasonal_stats.csv` — rejected: it would roughly double an already wide table; filter-only recipes with no published roll-up — rejected: the owner wants the trophies separable without extra work.
- **P-2b-7 Six core metrics only — OWNER-APPROVED 2026-10-29.** *Recommend:* the breakdown carries `appearances`, `starts`, `substitute_appearances`, `minutes`, `goals`, `assists`; the other 21 metrics are split by the filter recipe. *Alternative considered:* all 27 metrics — rejected: it would repeat the width problem in a second table.
- **P-2b-8 Consistency rule and filter recipe — OWNER-APPROVED 2026-10-29.** *Recommend:* the consistency rule and recipes stated above. *Alternative considered:* a precomputed "excluding trophies" total column — rejected: redundant, and it invites inconsistency with the breakdown rows.
- Approving P-2b-6 to P-2b-8 satisfies P-2a-10 (aggregates computable with and without `preseason_trophy`, and by `competition_scope`).

### Unresolved questions (Pass 2b-3)

- **U-26.** Register `mufc_seasonal_breakdown.csv` in the Part 1 §4 dataset list when P-2b-6 is approved. The approved Part 1 text is not edited now. No decision now.


## Part 2c — finals and honors (SPEC §2.3)

**Status:** DRAFTED 2026-10-29 (Pass 2c, started at the owner's direction). P-2c-1 to P-2c-9 are OWNER-APPROVED 2026-10-29; U-27 and U-29 remain open (U-28 resolved by P-5-7). Field list taken from SPEC §2.3 only; fields it does not name (match result, venue) are not defined here. `data/inputs/seasonal_titles_original.xlsx` is a reusable input that stays unvalidated until Stage 11 (open decision 1); nothing here relies on its contents.

### 2c-1 — `mufc_honors.csv` (dataset 5)

One row = one player's association with one title win, identified by `competition_code` and `season_id` (Part 1 §4 row 5). Rows exist only where documented evidence ties the player to the winning squad (P-2c-2). Conventions per Part 1: identifiers (§1), value states (§2), provenance (§3, via `sources.csv`).

| Field | Type | Req/Opt | Value-state treatment | Validation rules | Notes |
|---|---|---|---|---|---|
| `canonical_player_id` | text, `P#####` (Part 1 §1, D-01) | Required — key component | None — identifier; no status column. | Must reference an existing dataset-1 row. | FK → dataset 1. |
| `competition_code` | text (P-2a-1) | Required — key component | None — identifier; no status column. | Must reference a `competitions.csv` row with `participant_type` = `club`. | FK → dataset 11; era-scoped competition identity. |
| `season_id` | season_id `YYYY-YY` (Part 1 §1) | Required — key component | None — key. | Format `YYYY-YY`; bare source years mapped per the U-1 ruling; must fall inside the competition's validity range (P-2a-4). | Edition is identified by `(competition_code, season_id)`. |
| `title_involvement` | enum {`squad_member`, `competition_appearance`, `final_appearance`, `final_contribution`} | Required column; value NULL unless a level is established | Value + `title_involvement_status` (Part 1 §2 tokens). | Highest documented level; each level implies the ones below it (P-2c-3). `final_appearance` and `final_contribution` require a matching `mufc_finals.csv` row (P-2c-9). Never set from a season roster alone (SPEC §2.3). | SPEC §2.3 "relationship to the winning squad". |
| `other_contribution_note` | free text | Optional | None — documented note. | Only source-documented contributions; no unsourced narrative claims (SPEC §14.8). | SPEC §2.3 "other documented contribution". |
| `title_date` | reduced-precision ISO 8601 date (P-1b-1) | Required column | Value + `title_date_status` + `title_date_approximate` (boolean). | The actual date the title was won, so calendar-year labels stay recoverable (U-1 ruling). League-title definition: U-27. | Stage 11 stores the same date for the titles workbook. |
| `needs_review` | boolean | Required | None. | `true` when squad membership or eligibility cannot be established confidently (SPEC §2.3); such rows are not published as verified. | Provenance fields per Part 1 §3 apply to every row. |

**Title category (derived, not stored).** SPEC §2.3's title categories come from `competitions.csv` (P-2c-1):

| `competition_category` | `competition_scope` | SPEC §2.3 title category |
|---|---|---|
| `league` | `domestic` | Domestic league championships |
| `cup` | `domestic` | Domestic cup competitions |
| `cup` | `european` | European club competitions |
| `cup` | `international` | International club competitions |
| `preseason_trophy` | `domestic` or `european` | Super cups and community shield-type competitions |
| `other` | any | Other recognized senior team honors |

### Decisions (Pass 2c-1) — OWNER-APPROVED 2026-10-29

- **P-2c-1 Title category derived — OWNER-APPROVED 2026-10-29.** *Recommend:* derive the SPEC §2.3 title category from `competition_category` and `competition_scope` using the table above; no stored column. *Alternative considered:* a stored `title_category` column — rejected: it duplicates `competitions.csv` and can disagree with it.
- **P-2c-2 Honors grain, key and row existence — OWNER-APPROVED 2026-10-29.** *Recommend:* key `(canonical_player_id, competition_code, season_id)` (resolves U-4 for dataset 5); a row exists only where a source documents the player's association with the winning squad. A season roster alone supports at most `squad_member` and never implies an appearance; no club-wide eligibility rule is invented (SPEC §2.3); weak cases are kept with `needs_review` = `true` or omitted. *Alternative considered:* a surrogate key — rejected: a player has at most one association per title win, so the natural key is unique.
- **P-2c-3 Ordered involvement level — OWNER-APPROVED 2026-10-29.** *Recommend:* one field `title_involvement` with the ordered levels above (highest documented level), plus `other_contribution_note` for other documented contributions. *Alternative considered:* separate yes/no columns per relationship — rejected for width, and because each level implies the lower ones.
- **P-2c-4 Title date — OWNER-APPROVED 2026-10-29.** *Recommend:* `title_date` is required, stored as a reduced-precision ISO date with an approximate flag and a status (P-1b-1 pattern), per the U-1 ruling. *Alternative considered:* calendar year only — rejected: the U-1 ruling requires the actual date.
- **P-2c-5 Review flag — OWNER-APPROVED 2026-10-29.** *Recommend:* a required boolean `needs_review` implements the SPEC §2.3 instruction to flag unconfirmed associations. *Alternative considered:* reuse `identity_verification_status` — rejected: it describes identity, not title association.

### Unresolved questions (Pass 2c-1)

- **U-27.** `title_date` for league titles: the date the title was secured versus the final matchday; undecided until sources are examined (Stage 2+). No decision now.


### 2c-2 — `mufc_finals.csv` (dataset 4)

One row = one player's documented participation in one match of one won final (Part 1 §4 row 4; P-2c-6, P-2c-7). A final may have several matches (legs, replays). Conventions per Part 1: identifiers (§1), value states (§2), provenance (§3).

| Field | Type | Req/Opt | Value-state treatment | Validation rules | Notes |
|---|---|---|---|---|---|
| `canonical_player_id` | text, `P#####` (Part 1 §1, D-01) | Required — key component | None — identifier; no status column. | Must reference an existing dataset-1 row. | FK → dataset 1. |
| `competition_code` | text (P-2a-1) | Required — key component | None — identifier; no status column. | Must reference a `competitions.csv` row with `participant_type` = `club`, for a competition decided by a final or single deciding match. | FK → dataset 11. |
| `season_id` | season_id `YYYY-YY` (Part 1 §1) | Required — key component | None — key. | As in `mufc_honors.csv`. | Joins `mufc_honors.csv` on `(player, competition, season)`. |
| `final_match_marker` | enum {`single_match`, `first_leg`, `second_leg`, `replay_N`} | Required — key component | None — key. | `replay_N` is ordinal (`replay_1`, `replay_2`, …). | Part 1 §4 row 4. |
| `final_match_date` | reduced-precision ISO 8601 date (P-1b-1) | Required column | Value + `final_match_date_status` + `final_match_date_approximate` (boolean). | Date of this match. | Same date repeats for every player in the match. |
| `goals_in_final` | integer | Required column; value NULL unless a state supports a number | Value + `goals_in_final_status` + `goals_in_final_precision` (D-05). | Definition as `goals` in 2a-3a (own goals excluded; shootout kicks excluded until U-14); unknown never becomes zero. | SPEC §2.3 "goal in the final". |
| `assists_in_final` | integer | Required column; value NULL unless a state supports a number | Value + `assists_in_final_status` + `assists_in_final_precision` (D-05). | Source-documented assists only (§2.2 requirement 5); unknown never becomes zero. | SPEC §2.3 "assist in the final". |

### Decisions (Pass 2c-2) — OWNER-APPROVED 2026-10-29

- **P-2c-6 Finals scope — OWNER-APPROVED 2026-10-29.** *Recommend:* `mufc_finals.csv` covers finals that MUFC won (title wins), matching the §2.3 objective "titles won". Lost finals, match results and venues are not defined here and wait for match-level data (U-7). *Alternative considered:* all finals, with a result field — rejected: §2.3 names no result field, and it would need match-level data.
- **P-2c-7 Finals grain and key — OWNER-APPROVED 2026-10-29.** *Recommend:* key `(canonical_player_id, competition_code, season_id, final_match_marker)` (resolves U-4 for dataset 4); the Community Shield and UEFA Super Cup are single-match finals (`single_match`). A row exists for a documented appearance, so an unused substitute gets no row (squad membership is held in `mufc_honors.csv`). *Alternative considered:* a surrogate key — rejected: the natural key is unique per match.
- **P-2c-8 Final contributions — OWNER-APPROVED 2026-10-29.** *Recommend:* `goals_in_final` and `assists_in_final` as value + status + precision fields, with the goal definition of 2a-3a. *Alternative considered:* a single "contribution" yes/no flag — rejected: §2.3 names goals and assists separately.
- **P-2c-9 Consistency with honors — OWNER-APPROVED 2026-10-29.** *Recommend:* `title_involvement` is at least `final_appearance` exactly when a `mufc_finals.csv` row exists for that player-title, and `final_contribution` when `goals_in_final` or `assists_in_final` is greater than zero and exact; mismatches flag for review, never auto-corrected. *Alternative considered:* derive involvement automatically from `mufc_finals.csv` — rejected: involvement can also be documented where finals data is missing.

### Unresolved questions (Pass 2c-2)

- **U-28 - RESOLVED 2026-11-13.** Lost finals are carried as `runner_up` rows in `mufc_competition_progress.csv` (P-5-7); `mufc_finals.csv` stays as defined in Part 2c.
- **U-29.** Starter or substitute status, minutes in the final, match result and venue: not named in SPEC §2.3, so deferred to match-level data (U-5/U-7). No decision now.

*End of Part 2c — drafted 2026-10-29; P-2c-1 to P-2c-9 OWNER-APPROVED 2026-10-29; U-27 and U-29 open (U-28 resolved by P-5-7).*



## Part 3 — international career, academy, historical notes (SPEC §2.4–§2.6)

**Status:** DRAFTED 2026-11-12 (Pass 3, started at the owner's direction). This block covers sub-passes 3-1 (`international_careers.csv`) and 3-2 (`international_honors.csv`); academy (§2.5) and historical notes (§2.6) follow. Proposals P-3-1 to P-3-16 were reviewed by the owner on 2026-11-13 and are approved as written or as amended below (P-3-6 and P-3-7 amended). Field lists are taken from SPEC §2.4.

### 3-1 — `international_careers.csv` (dataset 7)

One row = one player's complete senior international career for one national team (Part 1 §4 row 7). Key `(canonical_player_id, nation_code)`; FK → dataset 1 only. International data is independent of MUFC dates and keeps the whole senior career, before, during and after United (SPEC §2.4 scope rules 1–2). It stays separate from club statistics and is never joined to MUFC club rows (rule 3; §4.2 rule 7), and club performances for other clubs are excluded (rule 4). Scope is senior national-team football; youth, B-team, unofficial and Olympic appearances are excluded (rules 5–6). A player may have rows for more than one nation. Tournament- and year-level fields named in §2.4 belong to an optional finer-grain dataset (`international_seasonal_stats.csv`, U-5), not to this table. Conventions per Part 1: identifiers (§1), value states (§2, D-03, D-05), provenance (§3).

| Field | Type | Req/Opt | Value-state treatment | Validation rules | Notes |
|---|---|---|---|---|---|
| `canonical_player_id` | text, `P#####` (Part 1 §1, D-01) | Required — key component | None — identifier; no status column. | Must reference an existing dataset-1 row. | FK → dataset 1. |
| `nation_code` | text, per Part 1 §1 | Required — key component | None — identifier; no status column. | Identifies the national-team entity (Part 1 §1); not derived from `nationality` (P-1b-6). | A player may play for more than one nation. |
| `caps` | integer | Required column; value NULL unless a state supports a number | Value + `caps_status` + `caps_precision` (D-05). | Appearances in official senior national-team matches per P-3-2; youth, B-team, unofficial and Olympic matches excluded (§2.4 rules 5–6); incomplete records use precision `partial` (rule 9); unknown never becomes zero. | SPEC §2.4 "senior international caps". |
| `starts` | integer | Required column; value NULL unless a state supports a number | Value + `starts_status` + `starts_precision`. | Same scope as `caps`; when all exact, `starts` + `substitute_appearances` = `caps` (mismatch flags for review, never auto-corrected). | "Where available" (§2.4). |
| `substitute_appearances` | integer | Required column; value NULL unless a state supports a number | Value + `substitute_appearances_status` + `substitute_appearances_precision`. | As for `starts`. | |
| `minutes` | integer | Required column; value NULL unless a state supports a number | Value + `minutes_status` + `minutes_precision`. | Lower-bound minutes stored as in P-2a-8; unknown never becomes zero. | |
| `tournament_appearances` | integer | Required column; value NULL unless a state supports a number | Value + `tournament_appearances_status` + `tournament_appearances_precision`. | Appearances in matches of tournament competitions (P-3-3); at most `caps` when both exact; never confused with `caps` (rule 7). | SPEC §2.4 "tournament appearances". |
| `goals`, `assists`, `winning_goals`, `shots`, `shots_on_target`, `penalties_taken`, `penalties_scored`, `penalties_missed`, `tackles`, `interceptions`, `clearances`, `blocks`, `saves`, `clean_sheets`, `goals_conceded`, `penalties_saved`, `yellow_cards`, `second_yellow_dismissals`, `straight_red_cards`, `total_red_cards` | integer | Required columns; value NULL unless a state supports a number | Value + `<metric>_status` + `<metric>_precision` for each. | Same definitions as dataset 3 applied to senior national-team matches (P-3-4); the P-2b-5 cross-checks apply; `total_red_cards` calculated-status integrity per P-2a-27 and P-3-17; goalkeeper metrics for outfield players are `not_applicable`; unknown never becomes zero. | The 20 metrics §2.4 names, mapped to the club metric names. |

### Decisions (Pass 3-1) — P-3-1 to P-3-5 OWNER-APPROVED 2026-11-13; P-3-17 OWNER-APPROVED 2026-11-20

- **P-3-1 Career-level grain — OWNER-APPROVED 2026-11-13.** *Recommend:* one row per player × nation, covering the whole senior career regardless of MUFC dates; tournament- and year-level detail waits for the optional `international_seasonal_stats.csv` (U-5), created only when sources support it. *Alternative considered:* a row per player × nation × year now — rejected: Part 1 §4 row 7 fixes the career-level grain, and finer data is not demonstrated yet.
- **P-3-2 What counts as a cap — OWNER-APPROVED 2026-11-13 (U-30 resolved).** *Recommend:* `caps` counts appearances in official senior national-team matches, including recognized friendlies, since a cap is conventionally an official senior appearance; youth, B-team, unofficial and Olympic matches are excluded (§2.4 rules 5–6). This differs on purpose from the club rule that excludes friendlies (P-2a-5), and the distinction stays explicit in the documentation (owner, 2026-11-13). *Alternative considered:* competitive matches only, as in the club domain — rejected by owner decision (U-30, 2026-11-13): it would understate caps compared with every official record.
- **P-3-3 Caps versus tournament appearances — OWNER-APPROVED 2026-11-13.** *Recommend:* `tournament_appearances` counts matches played in tournament competitions (competitions with `participant_type` = `national_team`) and is a subset of `caps`. *Alternative considered:* the number of tournament editions attended — rejected: it can be derived later from tournament-level data.
- **P-3-4 Metric set — OWNER-APPROVED 2026-11-13.** *Recommend:* reuse the dataset-3 definitions for the 20 metrics §2.4 names; era states, source-definition preservation and winning-goal rules follow Part 2a. `chances_created`, `key_passes` and `own_goals` are not named in §2.4 and wait under "other documented performance metrics". Owner rule (2026-11-13): no generic catch-all field for other documented participation measures; a specific metric is added only when Stage 2+ research shows reliable, consistently defined source data for it. *Alternative considered:* all 27 club metrics — rejected: it would invent scope beyond §2.4.
- **P-3-5 Incomplete records — OWNER-APPROVED 2026-11-13.** *Recommend:* historical gaps are kept visible with precision `partial` or state `unknown`, never filled or zeroed (§2.4 rule 9). *Alternative considered:* publish only fully documented careers — rejected: it would drop real players.
- **P-3-17 Dataset 7 `total_red_cards` calculated-status validation — OWNER-APPROVED 2026-11-20.** *Owner clarification (2026-11-20):* for dataset 7, a stored `total_red_cards` with status `calculated` must be supported by exact, non-disputed `second_yellow_dismissals` and `straight_red_cards`, and its value must equal the sum of those inputs (the P-2a-27 pattern; Part 1 §2: `calculated` requires clean inputs). A calculated total that is unsupported or does not equal that sum is a validation error. For any `total_red_cards` **not** marked `calculated`, a mismatch against exact, non-disputed inputs produces a consistency flag for review only — it is not a validation error (the P-2b-5 cross-check pattern). Incomplete (`unknown`) or disputed inputs must never be used to derive or assert a calculated total; the field stays in its evidence-based state. Values are never auto-corrected. This aligns dataset 7's calculated-value integrity with dataset 3 while retaining flag-only treatment for ordinary discrepancies.

### 3-2 — `international_honors.csv` (dataset 8)

One row = one player's association with one national-team honor, identified by nation, competition, edition and honor (a team placement or an individual award; P-3-6) (Part 1 §4 row 8). `edition_year` is the nominal year of the edition as the organizer names it, which can differ from the calendar year of the final. Conventions per Part 1: identifiers (§1), value states (§2), provenance (§3).

| Field | Type | Req/Opt | Value-state treatment | Validation rules | Notes |
|---|---|---|---|---|---|
| `canonical_player_id` | text, `P#####` (Part 1 §1, D-01) | Required — key component | None — identifier; no status column. | Must reference an existing dataset-1 row. | FK → dataset 1. |
| `nation_code` | text, per Part 1 §1 | Required — key component | None — identifier; no status column. | Must match a `nation_code` of the player's rows in `international_careers.csv` where one exists. | National team that won the honor. |
| `competition_code` | text (P-2a-1) | Required — key component | None — identifier; no status column. | Must reference a `competitions.csv` row with `participant_type` = `national_team`. | FK → dataset 11. |
| `edition_year` | integer (`YYYY`) | Required — key component | None — key. | Nominal edition year per the organizer's naming. | Resolves the "edition or year" field of §2.4. |
| `honor_kind` | enum {`team_placement`, `individual_award`} | Required | None - classification. | `team_placement` for the nation's final placement or title in the edition; `individual_award` for an award given to the player (for example a top-scorer or best-player award). Individual awards are never recorded as placements (P-3-6). | Keeps individual awards distinguishable from team placements. |
| `honor_code` | text | Required - key component | None - key. | `team_placement` when `honor_kind` = `team_placement`; otherwise an award identifier. The award identifier set is not defined yet (U-39). | Lets one player hold several honors in the same edition without a key collision. |
| `placement` | enum {`winner`, `runner_up`, `third_place`, `other`} | Required column; value NULL unless established | Value + `placement_status` (Part 1 §2 tokens). | Final or placement of the nation in that edition; title-winning status is `placement` = `winner` (P-3-7). Applies to `team_placement` rows; `individual_award` rows leave `placement` NULL with `placement_status` = `not_applicable`. | SPEC §2.4 "final or placement". |
| `placement_note` | free text | Optional | None — documented note. | Only source-documented honors or achievements that do not fit `placement`; no unsourced claims. | SPEC §2.4 "honor or achievement". |
| `participation_level` | enum {`squad_member`, `tournament_appearance`, `final_appearance`, `final_contribution`} | Required column; value NULL unless a level is established | Value + `participation_level_status`. | Highest documented level; each level implies those below it (P-3-8). Never set from a tournament title alone (§2.4 rule 8). | Mirrors P-2c-3. |
| `needs_review` | boolean | Required | None. | `true` when participation or the placement cannot be established confidently; such rows are not published as verified (rule 9). | Provenance fields per Part 1 §3 apply to every row. |

### Decisions (Pass 3-2) — OWNER-APPROVED 2026-11-13

- **P-3-6 Honors grain and key — OWNER-APPROVED 2026-11-13 (amended).** *Recommend (amended 2026-11-13):* key `(canonical_player_id, nation_code, competition_code, edition_year, honor_code)` (resolves U-4 for dataset 8); team placements (winner, runner-up, third place) stay as one `team_placement` row per player, nation and edition, while individual awards are recorded as separate `individual_award` rows, so a player with several awards in one edition does not collide on one row; rows cover title wins and other documented placements (runner-up, third place) per §2.4 "final or placement". *Alternative considered:* a surrogate key — rejected: the natural key is unique per honor.
- **P-3-7 Title status derived — OWNER-APPROVED 2026-11-13 (amended).** *Recommend:* title-winning status is not stored; it equals a `team_placement` row with `placement` = `winner` (amended 2026-11-13: an individual award never implies a title). *Alternative considered:* a stored boolean — rejected: it can disagree with `placement`.
- **P-3-8 Participation level — OWNER-APPROVED 2026-11-13.** *Recommend:* the same ordered levels as the club domain (P-2c-3), adapted to tournaments: squad member, tournament appearance, final appearance, final contribution; no level is inferred from a title. *Alternative considered:* separate yes/no columns — rejected for width.
- **P-3-9 Competition identity — OWNER-APPROVED 2026-11-13.** *Recommend:* national-team tournaments are rows of `competitions.csv` with `participant_type` = `national_team` and `competition_scope` assigned by organizer (U-13); tournaments run by other confederations need scope values (U-31). *Alternative considered:* a separate international competitions table — rejected: one reference table keeps identity consistent.

### Unresolved questions (Pass 3)

- **U-30 - RESOLVED 2026-11-13.** `caps` includes recognized senior friendlies (P-3-2, owner decision); the distinction from the club rule that excludes friendlies stays explicit in the documentation.
- **U-31.** `competition_scope` has no value for tournaments run by other confederations (Copa América, Africa Cup of Nations, AFC Asian Cup, and similar); extend the value set when such competitions are first needed. No decision now.
- **U-32.** `nation_code` is defined in Part 1 §1; if `nations.csv` has no field definition yet, define it when first needed (U-5 pattern). Owner decision 2026-11-13: deferred; the `nations.csv` field definitions are written when the table is first needed (Stage 12), not before.
- **U-33.** Whether tournament finals need a finer international dataset (goals and assists in a final, as `mufc_finals.csv` does for club finals); until then `participation_level` is documented directly. No decision now.
- **U-39.** The set of individual-award identifiers for `honor_code`, and whether award rows need award-specific fields or a `participation_level`; decided with Stage 12 research, not before (owner, 2026-11-13). No decision now.


### 3-3 — academy graduate classification (SPEC §2.5)

The field `mufc_academy_graduate` (`true`, `false`, `null`) is defined in Part 1b. This sub-pass defines the classification policy that §2.5 requires before any player is classified, and the supporting metadata.

**Definition (owner decision 2026-11-12: two seasons).** A player is `true` when documented evidence shows that, before their first senior appearance for Manchester United, they were a member of the club's own youth system for at least two seasons. The youth system includes junior, youth, apprentice, academy or equivalent sides, whatever the era called them. A player is `false` when documented evidence shows the condition was not met, for example joining from another club's youth system, signing as a senior player, or youth membership shorter than two seasons. A player is `null` when the evidence establishes neither. The same definition applies in every era (§2.5 requirement 2).

| Field | Type | Req/Opt | Value-state treatment | Validation rules | Notes |
|---|---|---|---|---|---|
| `academy_start_date` | reduced-precision ISO 8601 date (P-1b-1) | Optional | Value + `academy_start_date_status` + `academy_start_date_approximate` (boolean). | Date the player joined United's youth system; must be ≤ `academy_end_date`. | SPEC §2.5 "relevant academy or youth-system dates". |
| `academy_end_date` | reduced-precision ISO 8601 date (P-1b-1) | Optional | Value + `academy_end_date_status` + `academy_end_date_approximate` (boolean). | Date the player left the youth system or made the first senior appearance. | As above. |
| `academy_note` | free text | Optional | None — documented note. | Reasoning and evidence for the classification, including historical caveats; no unsourced claims. | SPEC §2.5 "notes about historical classification". |
| `academy_needs_review` | boolean | Required | None. | `true` for ambiguous historical cases (§2.5 requirement 5); such records are not published as verified. | |

These four columns are added to `mufc_players.csv`; the approved Part 1b text is not edited. Evidence source and source URL are held per observation in `sources.csv` (Part 1 §3), linked by `target_dataset` and `target_row_key`; the verification status is the Part 1 §3 `verification_status`. When `mufc_academy_graduate` is `true`, the dates must show at least two seasons before the first senior appearance; a mismatch flags for review, never auto-correction.

### Decisions (Pass 3-3) — OWNER-APPROVED 2026-11-13

- **P-3-10 Academy definition — OWNER-APPROVED 2026-11-13 (owner chose two seasons, 2026-11-12).** *Recommend:* the definition above. *Alternatives considered:* one season — rejected: it would admit brief teenage signings; three seasons — rejected: it could exclude players developed in earlier eras.
- **P-3-11 Supporting metadata — OWNER-APPROVED 2026-11-13.** *Recommend:* four columns in `mufc_players.csv` as above, with evidence and URLs in `sources.csv`. *Alternative considered:* a separate evidence dataset — rejected: there is one classification per player, and `sources.csv` already holds multiple sources.
- **P-3-12 Classification rules — OWNER-APPROVED 2026-11-13.** *Recommend:* appearing for the youth team is not enough on its own (§2.5 requirement 3); signing as a teenager does not imply development by United's academy (requirement 4); ambiguous cases stay `null` with `academy_needs_review` = `true` (requirement 5). *Alternative considered:* default to `false` when unsure — rejected: §2.5 requires an unknown state.

### 3-4 — `mufc_historical_notes.csv` (dataset 9, SPEC §2.6)

One row = one documented note or event about a player's Manchester United career (Part 1 §4 row 9). A player may have several notes or none (§2.6 requirements 6 and 8). Notes link to structured data by identifiers and never duplicate statistics (requirement 7).

| Field | Type | Req/Opt | Value-state treatment | Validation rules | Notes |
|---|---|---|---|---|---|
| `note_id` | text, `N#####` | Required — primary key | None — identifier; no status column. | Unique; never reused or reassigned. | Surrogate key (Part 1 §4 row 9). |
| `canonical_player_id` | text, `P#####` (Part 1 §1, D-01) | Required | None — identifier; no status column. | Must reference an existing dataset-1 row. | FK → dataset 1. |
| `event_date` | reduced-precision ISO 8601 date (P-1b-1) | Optional | Value + `event_date_status` + `event_date_approximate` (boolean). | At least one of `event_date` and `event_season` is present whenever either can be established (requirement 3). | |
| `event_season` | season_id `YYYY-YY` (Part 1 §1) | Optional | Value + `event_season_status`. | As above; season attribution per the U-1 ruling. | |
| `note_category` | enum, provisional set (P-3-14) | Required | None — project-assigned classification. | One token; `other` requires the reason in the note. | From the §2.6 examples. |
| `note_text` | free text | Required | None — documented note. | Fact-based, concise and attributable; no unsourced anecdotes, speculation or promotional language (requirements 1, 4, 5). | |
| `historical_significance` | free text (one short sentence) | Required | None — documented note. | States why the event matters to club history; no unsourced claims. | SPEC §2.6 suggested field. |
| `linked_competition_code`, `linked_season_id`, `linked_final_match_marker` | text / season_id / enum | Optional | None — pointers. | Reference `competitions.csv`, the season and the `mufc_finals.csv` match marker where the note concerns a match, title or captaincy record already held elsewhere (requirement 7). | Link, don't duplicate. |
| `source`, `source_url`, `verification_status`, `confidence`, `conflict_status` | provenance (Part 1 §3) | Required on published notes | Held in `sources.csv`, linked by `target_dataset` = `mufc_historical_notes` and `target_row_key` = `note_id`. | Verified facts are distinguished from disputed or uncertain claims via `verification_status` and `conflict_status` (requirement 2). | The §2.6 suggested provenance fields. |

### Decisions (Pass 3-4) — OWNER-APPROVED 2026-11-13

- **P-3-13 Grain and key — OWNER-APPROVED 2026-11-13.** *Recommend:* one row per note, surrogate key `N#####`, zero or more notes per player. *Alternative considered:* a composite key — rejected: several notes can share a player, date and season.
- **P-3-14 Categories — OWNER-APPROVED 2026-11-13.** *Recommend:* a provisional set from the §2.6 examples: `club_history_event`, `squad_group`, `decisive_contribution`, `captaincy`, `debut_or_farewell`, `injury_return`, `club_record`, `first_or_last`, `landmark_match_contribution`, `other` (U-35). *Alternative considered:* free-text categories — rejected: they would not support grouping.
- **P-3-15 Dating and links — OWNER-APPROVED 2026-11-13.** *Recommend:* dates or seasons are stored whenever they can be established, and notes about matches, titles or captaincy use the link fields. *Alternative considered:* repeating match or title details in the note text — rejected: §2.6 requirement 7.
- **P-3-16 Evidence and verification — OWNER-APPROVED 2026-11-13.** *Recommend:* provenance lives in `sources.csv` per Part 1 §3, with `verification_status` and `confidence` required before a note is published. *Alternative considered:* source columns on every note — rejected: duplicates provenance.

### Unresolved questions (Pass 3-3 and 3-4)

- **U-34.** What counts as the club's own youth system in early eras (junior or reserve sides, ground staff, affiliated local clubs) and how much evidence exists; resolved with Stage 13 using the unvalidated `Academy_Grads` sheet of the titles workbook. No decision now.
- **U-35.** The provisional note-category set (P-3-14) will be refined once Stage 2+ shows which kinds of notes the sources support. No decision now.

*End of Part 3 — sub-passes 3-1 to 3-4 drafted 2026-11-12; all proposals OWNER-APPROVED 2026-11-13 (P-3-6 and P-3-7 as amended; P-3-10 records the owner's two-season choice).*


## Part 4 — club captaincy (SPEC §2.7)

**Status:** DRAFTED 2026-11-12 (Pass 4, started at the owner's direction). This block covers `mufc_seasonal_captaincy.csv` (dataset 6) from SPEC §2.7 as restructured by the owner's three-role decisions (commits 1540c60 and 86c7cdf). All proposals (P-4-1 to P-4-7) are OWNER-APPROVED 2026-11-13. No captaincy data has been collected; the staged plan applies (source reconnaissance, then a representative pilot, then scaling).

### 4-1 — `mufc_seasonal_captaincy.csv` (dataset 6)

One row = one player × one Manchester United season for which captaincy information is relevant or available (SPEC §2.7; Part 1 §4 row 6). There is at most one row per `(canonical_player_id, season_id)` (0..1), and a row does not require a `mufc_seasonal_stats.csv` row. A missing row is not evidence that a player was not captain. Captaincy is a historical leadership attribute, not a performance statistic, so it is held apart from appearances, starts, goals and honors. The three seasonal roles are independent of each other and of match-level acting captaincy; wearing the armband in one match establishes none of them.

| Field | Type | Req/Opt | Value-state treatment | Validation rules | Notes |
|---|---|---|---|---|---|
| `canonical_player_id` | text, `P#####` (Part 1 §1, D-01) | Required — key component | None — identifier; no status column. | Must reference an existing dataset-1 row. | SPEC `player_id`. FK → dataset 1. |
| `season_id` | season_id `YYYY-YY` (Part 1 §1) | Required — key component | None — identifier; no status column. | Must be a valid season_id; the pair with `canonical_player_id` is unique across the file. | SPEC `season_id`. |
| `seasonal_captain` | enum: `Yes`, `No`, `Unknown` | Required | A classification, not a metric: `Unknown` is the insufficient-evidence state; no separate status column (P-4-2). | `Yes` only when credible evidence shows the player was the recognized senior first-team captain at some point in the season (not that he captained every match). `No` only when sufficient evidence supports that conclusion; otherwise `Unknown`. | SPEC §2.7 rules 1–2. |
| `seasonal_co_captain` | enum: `Yes`, `No`, `Unknown` | Required | As above. | Documented shared (co-)captain appointment in the season; same evidentiary standard; set independently of the other two role fields. | SPEC §2.7 rules 2–3. |
| `seasonal_vice_captain` | enum: `Yes`, `No`, `Unknown` | Required | As above. | Documented vice-captain role in the season; same evidentiary standard; set independently of the other two role fields. | SPEC §2.7 rules 2–3. |
| `captaincy_start_date` | reduced-precision ISO 8601 date (P-1b-1) | Optional | Null when no dated appointment is documented; no status column (P-4-4, U-38). | Start of a documented appointment in any of the three roles. On or before `captaincy_end_date` when both exist. A non-null date requires at least one of the three role fields to be `Yes`. | Mid-season changes are kept through the dates and `captaincy_notes` (SPEC §2.7 rule 5). |
| `captaincy_end_date` | reduced-precision ISO 8601 date (P-1b-1) | Optional | Null when no end is documented, including an appointment that continues past the evidence. | End of a documented appointment in any of the three roles; same date rules as above. | |
| `matches_as_acting_captain` | non-negative integer | Optional | Value + `matches_as_acting_captain_status` + `matches_as_acting_captain_precision` (Part 1 §2, D-05). Null is never a zero. | Integer ≥ 0 when present. Never inferred from appearances, starts, squad seniority, seasonal role or armband evidence (SPEC §2.7 rule 6). `0` only with status `zero`. | Independent of the role fields: `seasonal_captain = No` is compatible with a count above zero. |
| `matches_as_acting_captain_status` | text, Part 1 §2 state token | Required | The status column of the count, using the Part 1 §2 vocabulary (lowercase snake_case). | `unknown` and `not_tracked` require a null count; `zero` requires the value 0; `observed` and `calculated` hold a number; `disputed` holds the documented consensus number or null. See 4-2 rule 4. | Carries SPEC §2.7's `unknown` and `not tracked` states; SPEC's `complete` and `partial` are carried by the precision column. |
| `matches_as_acting_captain_precision` | enum: `exact`, `at_least`, `partial` | Optional (default `exact`) | The Part 1 §2 precision qualifier. | `exact` (SPEC `complete`): every in-scope match verified, scope stated in `captaincy_notes`. `partial`: verified over only part of the scope; never presented as a season total. `at_least` only where a source itself reports a lower bound. Blank when the count is null. | |
| `captaincy_notes` | free text | Optional (required in the cases in 4-2 rule 10) | None — documented note. | Qualification, ambiguity, role transitions, scope of a count, or an explicit coverage limitation. No unsourced claims. | SPEC §2.7 rules 5 and 9. |

Mapping from SPEC §2.7's completeness states: `complete` = status `observed` (or `zero` for a verified 0) with precision `exact`; `partial` = status `observed` with precision `partial`; `unknown` = status `unknown`, null count; `not tracked` = status `not_tracked`, null count.

Source references (SPEC `captaincy_source_ids`) are not a column. They are held in `sources.csv` per Part 1 §3, linked by `target_dataset` = `mufc_seasonal_captaincy` and the row's key as `target_row_key` (P-4-5).

### 4-2 — Validation and cross-dataset rules

1. **Key uniqueness:** `(canonical_player_id, season_id)` is unique; several sources for one player-season produce one canonical row.
2. **Role independence:** a documented appointment in one role never sets another role field. Evidence of shared or successive appointments is recorded role by role.
3. **Review flags (not corrections):** `seasonal_captain` and `seasonal_co_captain` both `Yes` needs an explanation in `captaincy_notes`; `seasonal_vice_captain = Yes` with the other two `Unknown` is flagged to confirm the appointment is documented in its own right.
4. **Status, precision and count:** status `unknown` and `not_tracked` require a null count and a blank precision. Status `zero` requires the value 0 and precision `exact`. Status `observed` and `calculated` require a non-null count. Precision `exact` requires the verified scope in `captaincy_notes`; precision `partial` requires the scope of the verified matches in `captaincy_notes`.
5. **Count ceilings:** an `exact` count must not exceed the eligible matches in its defined scope. Where match-level source records exist for a scope, the count must not exceed the documented captaincy appearances (acting or otherwise) in that scope. Where the scope matches, it must also not exceed the player's appearances in dataset 2. A violation is flagged for review, never auto-corrected.
6. **Armband-only evidence:** a player seen wearing the armband in one or more matches, with nothing else, keeps all three role fields `Unknown`; the observation may be noted in `captaincy_notes`.
7. **Zero is not missing:** a count of `0` is allowed only with status `zero`, precision `exact` and the scope documented; missing evidence is null with status `unknown` or `not_tracked`.
8. **Source traceability:** a row with any role not `Unknown`, or any non-null date or count, needs at least one linked `sources.csv` row. Absence of evidence worth stating goes in `captaincy_notes`.
9. **Conflicts:** where sources disagree on a role, date or count, both claims are preserved and linked, `conflict_status` (Part 1 §3) is set, and the row stays in the file, flagged for the reconciliation process, until resolved. No value is silently selected.
10. **Notes required** for: a role `Yes` alongside another role `Yes`, a mid-season change, a count with precision `exact` or `partial` (scope), a documented conflict, and any stated coverage limitation.
11. **Coverage reporting:** captaincy coverage is evaluated by season and historical period; periods with incomplete evidence are listed in the quality report. Complete historical match-level coverage is never claimed without evidence. No source is assumed to support every field or every period; that is established during source reconnaissance.
12. **Derived totals:** a calculated `matches_as_acting_captain` records its derivation rule id and version in provenance (Part 1 §3; §4.2 rule 8) and states its evidence coverage (matches counted and matches missing) in `captaincy_notes`; a total is never calculated from a partial match set and presented as complete (SPEC §2.7).

### Decisions (Pass 4) — OWNER-APPROVED 2026-11-13

- **P-4-1 Grain and key — OWNER-APPROVED 2026-11-13.** *Recommend:* one row per player-season, key `(canonical_player_id, season_id)`, 0..1 per key, no row required where there is no evidence. *Alternatives considered:* one row per dated appointment — rejected: SPEC §2.7 specifies player-season, and transitions are held in dates and notes; a row for every player-season — rejected: it would turn missing evidence into `No`.
- **P-4-2 Three independent role fields — OWNER-APPROVED 2026-11-13.** *Recommend:* `seasonal_captain`, `seasonal_co_captain` and `seasonal_vice_captain`, each `Yes`/`No`/`Unknown`, as classifications outside the seven-state metric vocabulary. *Alternative considered:* one role column — rejected: it cannot hold concurrent or successive appointments, and SPEC §2.7 requires independence.
- **P-4-3 Acting-captain count — OWNER-APPROVED 2026-11-13.** *Recommend:* `matches_as_acting_captain` with a Part 1 §2 `_status` column and a `_precision` column (D-05), using the mapping from SPEC §2.7's completeness states given in 4-1 and the count rules of 4-2 rules 4 to 7. SPEC §2.7 allows field names to change while the information is preserved; the name `matches_as_acting_captain_status` is kept, holding the Part 1 state tokens. *Alternatives considered:* a completeness enum (`complete`/`partial`/`unknown`/`not tracked`) in the status column as SPEC lists it — rejected: it would give this one metric a status vocabulary different from the closed seven-token enum of D-05; storing `0` when there is no evidence — rejected: SPEC §2.7 rule 9; a separate total-captaincy count — rejected: removed in the approved §2.7 restructure. *Owner note (2026-11-13):* this knowingly differs from SPEC §2.7's literal four-state list for the count; the owner prefers the project-wide status-plus-precision convention for captaincy, and all four states are preserved.
- **P-4-4 Dates — OWNER-APPROVED 2026-11-13.** *Recommend:* two date columns covering an appointment in any of the three roles, reduced precision allowed (P-1b-1), null when undocumented. *Alternative considered:* separate dates per role — rejected: SPEC §2.7 lists two date fields, and role detail goes in `captaincy_notes`. Status columns for the dates are left to U-38.
- **P-4-5 Provenance — OWNER-APPROVED 2026-11-13.** *Recommend:* source references live in `sources.csv` per Part 1 §3, as in P-3-16, instead of a `captaincy_source_ids` column; SPEC §2.7 allows field names to change while the information is preserved. *Alternative considered:* a pipe-delimited source column — rejected: it duplicates Part 1 §3 provenance.
- **P-4-6 Conflicts and review — OWNER-APPROVED 2026-11-13.** *Recommend:* conflicting claims are preserved, flagged and sent to the reconciliation process (4-2 rule 9). *Alternative considered:* automatic selection by source priority — rejected: SPEC §2.7 forbids silent selection.
- **P-4-7 Part 1 §4 dataset 6 row — OWNER-APPROVED 2026-11-13.** *Recommend:* after approval of this Part, a one-line owner-approved edit to the dataset 6 row in Part 1 §4, replacing the single "season-level recognized-captain status" wording with the three-role wording and "All fields deferred to Pass 4" with "Fields in Part 4". *Alternative considered:* leave the approved Part 1 text and rely on Part 4 — rejected: it leaves two descriptions in conflict.

### Unresolved questions (Pass 4)

- **U-36.** The definition of the eligible match scope for the `exact` count ceiling (4-2 rule 5) while no unified match-level dataset exists; decided after source reconnaissance and the pilot show what match-level evidence is available. No decision now.
- **U-37.** Whether the review flags in 4-2 rule 3 over- or under-flag real history; calibrated on the pilot. No decision now.
- **U-38.** Whether `captaincy_start_date` and `captaincy_end_date` need their own status columns, as Part 3 gives `event_date` (Part 1 §2 treats every metric as a value plus status). Decided on the pilot. No decision now.

*End of Part 4 — sub-passes 4-1 and 4-2 drafted 2026-11-12; all proposals OWNER-APPROVED 2026-11-13.*

## Part 5 — club competition progress (owner addition 2026-11-13; extends SPEC §2.3 and §4.1)

**Status:** DRAFTED 2026-11-13 (Pass 5, started at the owner's direction). This block covers one new club-level dataset, `mufc_competition_progress.csv`, that records how far Manchester United went in each competition each season. It follows the owner's request for a FIFA-style season-progress measure instead of a bare lost-final flag (U-28). All proposals (P-5-1 to P-5-8) are OWNER-APPROVED 2026-11-13. No data has been collected; population is gated on Stage 2+ source reconnaissance (U-5 pattern).

### 5-1 — `mufc_competition_progress.csv` (new dataset)

One row = the club's result in one competition in one season (club level, not player level). Key `(season_id, competition_code)`. There is no player foreign key: a player's season is linked to the club's progress by joining `(season_id, competition_code)` to `mufc_competition_stats.csv` (dataset 3). `competition_code` references `competitions.csv` (dataset 11) for club competitions. A missing row is not evidence that the club did not enter; `not_entered` is a documented value, not an absence. Conventions per Part 1: identifiers (§1), value states (§2, D-03, D-05), provenance (§3).

| Field | Type | Req/Opt | Value-state treatment | Validation rules | Notes |
|---|---|---|---|---|---|
| `season_id` | season_id `YYYY-YY` (Part 1 §1) | Required — key component | None — identifier; no status column. | Valid season_id, assigned per the U-1 ruling. | |
| `competition_code` | text (P-2a-1) | Required — key component | None — identifier; no status column. | Must reference a `competitions.csv` row with `participant_type` = `club`. | FK → dataset 11. |
| `competition_format` | enum {`league`, `knockout`, `group_and_knockout`} | Required | None — project-assigned classification. | Set per row, because a competition's format changes by era (for example the European Cup was knockout-only before 1991-92). `league` = one table decides the outcome; `knockout` = single or two-legged ties only; `group_and_knockout` = a group, league-phase or second-group stage before or between knockout rounds. | Chosen on the edition that was played, not the competition family. |
| `progress_outcome` | enum {`champion`, `runner_up`, `completed`, `eliminated`, `withdrawn`, `abandoned_or_void`, `in_progress`, `not_entered`} | Required column; value NULL unless established | Value + `progress_outcome_status` (Part 1 §2 tokens). | `champion`: won the competition (league: finished first; others: won the final). `runner_up`: lost the final. `completed`: a league season finished below first. `eliminated`: knocked out before the final. `in_progress` only for the current season. | Separates how the run ended from how far it went. |
| `stage_reached` | enum, normalized (P-5-3) | Required column; value NULL unless established | Value + `stage_reached_status`. | Applies to `knockout` and `group_and_knockout` rows; for `league` rows it is `not_applicable`. Values count back from the final (`final`, `semi_final`, `quarter_final`, `round_of_16`, `round_of_32`, `round_of_64`, `earlier_round`) plus `qualifying`, `group_stage`, `second_group_stage`, `league_phase`, `knockout_play_off`. | Furthest stage the club reached, whether or not it won there. |
| `raw_stage_name` | free text | Optional | None — as given by the source. | The round name exactly as the source states it (for example a numbered round), kept for traceability; never overwritten by normalization. | Same approach as `raw_competition_name`. |
| `final_position` | integer | Optional column; value NULL unless established | Value + `final_position_status`. | Applies to `league` rows (and to the table stage where a source reports a position); `1` = champion. A positive integer; at most `league_participants` when both exist. | `not_applicable` for pure knockout rows. |
| `league_participants` | integer | Optional | Value + `league_participants_status`. | Number of teams in the table; positive integer. | Gives `final_position` its context (for example 2nd of 22). |
| `progress_note` | free text | Optional | None — documented note. | Qualification: a third-place play-off, a walkover, a withdrawal, a disqualification, an abandoned season, or why a mapping to `stage_reached` is uncertain. No unsourced claims. | |
| `needs_review` | boolean | Required | None. | `true` when the normalized stage, the outcome or the season attribution cannot be established confidently; such rows are not published as verified. | Provenance fields per Part 1 §3 apply to every row. |

Illustrative mapping of the FIFA-style labels to the two columns (all illustrative, not real records):

| Label | `stage_reached` | `progress_outcome` |
|---|---|---|
| Won the final / champion | `final` | `champion` |
| Lost the final / reached the final | `final` | `runner_up` |
| Lost in the semi-finals | `semi_final` | `eliminated` |
| Lost in the quarter-finals | `quarter_final` | `eliminated` |
| Lost in the round of 16 | `round_of_16` | `eliminated` |
| Lost in an earlier round | `earlier_round` (round in `raw_stage_name`) | `eliminated` |
| Lost in the group stage | `group_stage` | `eliminated` |
| League season, 2nd place | `not_applicable` (`final_position` = 2) | `completed` |

### 5-2 — Validation and cross-dataset rules

1. **Key and references:** `(season_id, competition_code)` is unique; both must reference existing rows (season per Part 1 §1, competition per dataset 11).
2. **Format consistency:** `league` rows carry `final_position` and leave `stage_reached` as `not_applicable`; `knockout` and `group_and_knockout` rows carry `stage_reached` and leave `final_position` as `not_applicable` unless a source reports a table position.
3. **Outcome consistency:** `champion` requires `stage_reached` = `final` (non-league) or `final_position` = 1 (league); `runner_up` requires `stage_reached` = `final`; `eliminated` is not allowed with `stage_reached` = `final`; `completed` is allowed only on `league` rows with `final_position` above 1; `not_entered` requires `stage_reached` to be `not_applicable`.
4. **Agreement with honors:** a `champion` row for a competition and season must agree with the matching title in `mufc_honors.csv`, in both directions; a disagreement flags both rows for review and is never auto-corrected.
5. **Single-match trophies:** the Community Shield, UEFA Super Cup and Intercontinental Cup use `competition_format` = `knockout`, `stage_reached` = `final`, and `progress_outcome` of `champion` or `runner_up`.
6. **Counting back from the final:** `stage_reached` is assigned by counting rounds back from the final, whatever the round was called; where the number of rounds cannot be established the stage stays `unknown` and `needs_review` = `true`.
7. **No inference from players:** a player's appearance in a match or a final never establishes the club's stage or outcome; the dataset is filled only from club-level evidence.
8. **Unknown is not a result:** historical seasons without a documented round-by-round record keep `unknown` (Part 1 §2) and are never filled by estimation; absence of a row is never read as `not_entered`.
9. **Current season:** `in_progress` is allowed only for the current season and is replaced once the competition ends.
10. **Source traceability:** every published row has at least one linked `sources.csv` row (`target_dataset` = `mufc_competition_progress`, `target_row_key` = the key above); conflicting sources follow the Part 1 §3 conflict process.

### Decisions (Pass 5) — OWNER-APPROVED 2026-11-13

- **P-5-1 New club-level dataset — OWNER-APPROVED 2026-11-13.** *Recommend:* a new dataset `mufc_competition_progress.csv` at club grain, key `(season_id, competition_code)`, no player key. *Alternatives considered:* progress columns on `mufc_competition_stats.csv` — rejected: a club fact would repeat on every squad member's row and could disagree between rows; a lost-final flag on `mufc_finals.csv` — rejected: that dataset records player appearances, and a flag says nothing about earlier rounds.
- **P-5-2 Three formats, set per row — OWNER-APPROVED 2026-11-13.** *Recommend:* `league`, `knockout` and `group_and_knockout` (the owner's three formats), stored on each row because format changes by era. *Alternative considered:* a fixed format per competition family — rejected: the European Cup was knockout-only before 1991-92, then group-based, then league-phase.
- **P-5-3 Stage scale and raw names — OWNER-APPROVED 2026-11-13.** *Recommend:* a normalized `stage_reached` counted back from the final, plus the original round name in `raw_stage_name`. *Alternative considered:* the round names as sources give them — rejected: names and round counts differ by competition and era.
- **P-5-4 Stage and outcome kept separate — OWNER-APPROVED 2026-11-13.** *Recommend:* `stage_reached` (how far) and `progress_outcome` (how it ended), with the owner's FIFA-style labels mapped as in 5-1. *Alternative considered:* a single label such as "reached semi-final" — rejected: it cannot tell a loss in that round from an advance beyond it.
- **P-5-5 League shape — OWNER-APPROVED 2026-11-13.** *Recommend:* leagues use `final_position` and `league_participants`; no points column, because points systems changed over time. *Alternative considered:* a stage value for leagues — rejected: a league has no rounds.
- **P-5-6 Consistency with honors — OWNER-APPROVED 2026-11-13.** *Recommend:* validation rule 4 compares `champion` rows with `mufc_honors.csv` in both directions and flags mismatches. *Alternative considered:* storing the title in one place only — rejected: the player-level and club-level views each need it, and a check keeps them aligned.
- **P-5-7 Lost finals (U-28) — OWNER-APPROVED 2026-11-13.** *Recommend:* lost finals are carried as `runner_up` rows in this dataset, and `mufc_finals.csv` stays as defined in Part 2c. This resolves U-28. *Alternative considered:* adding lost finals and a result field to `mufc_finals.csv` — rejected: it would need match-level data (U-7, U-29) and still miss earlier rounds.
- **P-5-8 Registration and gating — OWNER-APPROVED 2026-11-13.** *Recommend:* after approval, register the dataset in Part 1 §4 (with the U-26 breakdown row), add a one-line note to SPEC §4.1 and to the Stage 1 "Working in parts" list in the execution plan, and gate data collection on Stage 2+ reconnaissance. *Alternative considered:* leaving the dataset only in Part 5 — rejected: the dataset list would then be incomplete.

### Unresolved questions (Pass 5)

- **U-40.** The normalized `stage_reached` values for qualifying rounds and for early eras (preliminary rounds, byes, replays, ties decided by lot) will be refined once Stage 2+ shows how sources describe them. No decision now.
- **U-41.** Which competitions and eras have round-by-round source coverage at all; until Stage 2+ establishes this, rows default to `unknown`. No decision now.

*End of Part 5 — sub-passes 5-1 and 5-2 drafted 2026-11-13; all proposals OWNER-APPROVED 2026-11-13.*

## Part 6 — club squad membership (owner addition 2026-11-13; extends SPEC §2.1 and §4.1)

**Status:** DRAFTED 2026-11-13 (Pass 6, started at the owner's direction). This block covers one new dataset, `mufc_squad_membership.csv`, that records which players belonged to the club's first-team squad each season and how often each was named in a matchday squad. It follows the owner's request that matchday squad inclusion be tracked and that a player simply listed on the squad for a season counts as a squad member, even if never named in a matchday squad (for example during a long absence). All proposals (P-6-1 to P-6-7) are OWNER-APPROVED 2026-11-13. No data has been collected; population is gated on Stage 2+ source reconnaissance (U-5 pattern).

### 6-1 — `mufc_squad_membership.csv` (new dataset)

One row = one player's documented membership of the club's first-team squad in one MUFC season. Key `(canonical_player_id, season_id)`; FK → dataset 1. A row exists where a source documents the player as part of the first-team squad for the season (a season squad list or an official registration list); such a listing alone is enough. Membership never implies an appearance, a start or minutes (SPEC §2.1 requirements 1 to 3), and it creates no row in `mufc_competition_stats.csv` (P-2a-6). A missing row is not evidence that the player was not a member. Conventions per Part 1: identifiers (§1), value states (§2, D-03, D-05), provenance (§3).

| Field | Type | Req/Opt | Value-state treatment | Validation rules | Notes |
|---|---|---|---|---|---|
| `canonical_player_id` | text, `P#####` (Part 1 §1, D-01) | Required — key component | None — identifier; no status column. | Must reference an existing dataset-1 row. | FK → dataset 1. |
| `season_id` | season_id `YYYY-YY` (Part 1 §1) | Required — key component | None — key. | Valid season_id, assigned per the U-1 ruling. | |
| `matchday_squad_inclusions` | integer | Required column; value NULL unless a state supports a number | Value + `matchday_squad_inclusions_status` + `matchday_squad_inclusions_precision` (D-05). | Number of competitive matches in the season (P-2a-5, all competitions combined) in which the player was named in the matchday squad, as a starter, a used substitute or an unused substitute. A verified `0` (status `zero`) means a squad member who was never named in a matchday squad; no evidence leaves the value `unknown`, never `0`; eras whose sources never recorded matchday squads are `not_tracked`. Where both are exact, the value is at least the player's appearances in dataset 2 for the season; a mismatch flags for review, never auto-corrected. | SPEC §2.1 "squad matchdays or matchday inclusions". Competition-level counts: U-43. |
| `squad_registration` | enum {`registered`, `not_registered`} | Optional column; value NULL unless documented | Value + `squad_registration_status` (Part 1 §2 tokens). | Whether a source documents the player on the club's registered squad list for the season; competition-specific registration lists are not held here (U-43). | SPEC §2.1 "registration status, where documented". |
| `squad_note` | free text | Optional; required when `matchday_squad_inclusions` is `0` | None — documented note. | The circumstances of the membership: for example a long absence and its nature, a mid-season arrival or departure, or a loan. Only source-documented circumstances; no unsourced claims. | Loans are recorded here, not in a separate field (owner, 2026-11-13). |
| `needs_review` | boolean | Required | None. | `true` when membership, the count or the circumstances cannot be established confidently; such rows are not published as verified. | Provenance fields per Part 1 §3 apply to every row. |

### 6-2 — Validation and cross-dataset rules

1. **Key and references:** `(canonical_player_id, season_id)` is unique; both reference existing rows (player per dataset 1, season per Part 1 §1). The player record must be `confirmed` or `candidate`: SPEC §1.3 limits the player universe to players with at least one competitive senior first-team appearance (in this or another season), so a record `excluded` under it cannot carry a row, and a `merged` record redirects to the survivor.
2. **Membership is not appearance:** no appearance, start, minute or availability value is inferred from membership, and the absence of matchday inclusions is not evidence of unavailability (SPEC §2.1 requirements 1 to 3).
3. **Count semantics:** `0` is allowed only with status `zero` and a `squad_note` stating the circumstances; missing evidence is `unknown` (or `not_tracked` for eras that never recorded matchday squads), never `0` (Part 1 §2).
4. **Appearances check:** where `matchday_squad_inclusions` is exact and the seasonal appearances in `mufc_seasonal_stats.csv` are exact, inclusions must be at least appearances, because a player cannot appear without being named; a mismatch flags both rows for review and is never auto-corrected.
5. **Appearance without membership:** a player with a seasonal row in `mufc_seasonal_stats.csv` and no membership row for the same season is reported as a coverage warning in the quality report; the membership row is never created automatically.
6. **Honors:** a `squad_member` `title_involvement` in `mufc_honors.csv` should have a membership row for that player and season; a missing row flags both for review. A membership row never creates an honors row (SPEC §2.3).
7. **Source traceability:** every published row has at least one linked `sources.csv` row (`target_dataset` = `mufc_squad_membership`, `target_row_key` = the key above); conflicting sources follow the Part 1 §3 conflict process.
8. **Coverage reporting:** coverage is reported by season and historical period; seasons without a usable squad list keep no rows, and absence is never read as non-membership.

### Decisions (Pass 6) — OWNER-APPROVED 2026-11-13

- **P-6-1 New dataset and membership rule — OWNER-APPROVED 2026-11-13.** *Recommend:* a new dataset `mufc_squad_membership.csv`, one row per player-season, key `(canonical_player_id, season_id)`; a documented listing on the first-team squad for the season is enough to establish membership, and rows exist only for players whose dataset-1 record is `confirmed` or `candidate`: a player who never made a competitive appearance falls outside the player universe (SPEC §1.3) and gets no row. *Alternatives considered:* squad-only rows in `mufc_competition_stats.csv` — rejected: P-2a-6 keeps that dataset to documented appearances, and registration is not availability (SPEC §2.1 requirement 3); a membership flag on `mufc_players.csv` — rejected: membership is per season, not per person.
- **P-6-2 Membership kept apart from appearances — OWNER-APPROVED 2026-11-13.** *Recommend:* nothing about appearances, starts, minutes or availability is inferred from a membership row, and the two datasets are tied only by the cross-checks in 6-2. *Alternative considered:* create membership rows automatically from appearance rows — rejected: it would invent membership evidence, and a missing row must stay distinguishable from non-membership.
- **P-6-3 Matchday inclusions at season level — OWNER-APPROVED 2026-11-13.** *Recommend:* one season total, all competitions combined, counting starters, used substitutes and unused substitutes; competition-level detail waits until sources show they record it (U-43), so the approved competition and seasonal tables are not widened. *Alternative considered:* add the count to `mufc_competition_stats.csv` now — rejected: it would reopen approved Part 2a and rarely have evidence per competition.
- **P-6-4 Members never named in a matchday squad — OWNER-APPROVED 2026-11-13.** *Recommend:* a listed member with no matchday inclusion is a normal row; a verified zero is stored as `zero` with a required `squad_note` explaining the circumstances, and a missing figure stays `unknown`. *Alternative considered:* leave such players out of the dataset — rejected: the owner wants them recorded as squad members.
- **P-6-5 Registration status — OWNER-APPROVED 2026-11-13.** *Recommend:* an optional `squad_registration` with the Part 1 §2 status column, held only where a source documents it, because SPEC §2.1 says "where documented"; competition-specific registration lists wait for U-43. *Alternative considered:* omit registration until sources show it — rejected: SPEC names it and the cost is one optional column.
- **P-6-6 Cross-checks — OWNER-APPROVED 2026-11-13.** *Recommend:* the appearances check, the honors check and the coverage warning in 6-2 flag for review and are never auto-corrected. *Alternative considered:* hard failures — rejected: coverage in early eras will be uneven.
- **P-6-7 Registration and gating — OWNER-APPROVED 2026-11-13.** *Recommend:* after approval, register the dataset in Part 1 §4, add a row to SPEC §4.1 and an item to the Stage 1 "Working in parts" list, and gate data collection on Stage 2+ reconnaissance. *Alternative considered:* leave it only in Part 6 — rejected: the dataset list would be incomplete.

### Unresolved questions (Pass 6)

- **U-42.** "Matches available for selection" (SPEC §2.1) and any other source-specific participation measure: no field now and no catch-all (the P-2a-29 rule extends to playing-time measures). Matches available would also be the denominator for the percentages deferred in U-11. Decided at Stage 2+ when sources show a consistent definition. No decision now.
- **U-43.** Competition-level matchday inclusions and competition-specific registration lists: held at season level now (P-6-3, P-6-5); a finer grain is added only if Stage 2+ shows sources record it. No decision now.

*End of Part 6 — sub-passes 6-1 and 6-2 drafted 2026-11-13; all proposals OWNER-APPROVED 2026-11-13.*

## Part 7 — matches, managers and staff, ownership and finance (owner addition 2026-12-04; extends SPEC §4.1)

**Status:** OWNER-APPROVED 2026-12-06. Drafted 2026-12-04 at the owner's direction and revised the same day after the owner's answers on staff scope (U-44) and money (U-47): academy, reserve and women's team head coaches added; no medical staff; all money in British pounds, no inflation adjustment. On 2026-12-06 the owner approved P-7-1 to P-7-14 and the provisional `competition_code` values used in `mufc_matches.csv`, and accepted sparse coaching-staff coverage before the Ferguson era as a known limitation (clubs had far fewer staff then). Datasets 16 to 25 are registered in Part 1 §4. Conventions per Part 1: identifiers (§1), value states (§2, D-03, D-05), provenance (§3). Examples in this part are illustrative; the published data is in `data/published/` (see `README_PART7.md`).

The owner asked for tables covering owners, ownership share, investment into the club, debt creation, overall debt burden, each football executive, each manager or head coach, and each member of the coaching staff, linked to the matches they were involved in. The dataset has no match grain yet (U-7), so this part also proposes a club-level match register that the links can point at.

### 7-0 — How people and owners link to matches (the core design)

**Recommend: dated intervals as the source of truth, plus one derived match-to-staff bridge.**

1. Every role and every shareholding is stored once, as a dated interval: a tenure (`mufc_staff_tenures.csv`) or a stake (`mufc_ownership_stakes.csv`), with a start date and an end date (NULL while current). Intervals are half-open: in force on date `d` when `start_date <= d` and (`end_date` is NULL or `d < end_date`).
2. A new club-level match register, `mufc_matches.csv`, gives every competitive first-team match a stable `match_id` and a `match_date`.
3. For people who take part on matchday (the manager or head coach and the first-team coaching staff), a bridge table `mufc_match_staff.csv` holds one row per match × person × role. It is generated from the tenures by the date rule (`link_basis` = `derived_from_tenure`) and then corrected by documented evidence (`link_basis` = `documented`), for example a caretaker named for one match, or an assistant who took charge while the manager was absent. Each match has exactly one person flagged `in_charge_of_team` (or a documented joint pair).
4. Owners and executives are joined to matches by the date rule alone and are not materialized per match. A shareholding or a chief executive's tenure does not vary from one match to the next, so a per-match copy would only repeat the interval thousands of times. Analysts get them with one documented join (7-9).
5. Club finances are annual. `mufc_club_finances.csv` has one row per financial year, mapped to a `season_id` (the club's financial year ends in the summer, so it lines up with a season), and joins to matches through `season_id`.

**Why not a date join for managers too?** Dates alone get the hard cases wrong: changeover days, caretaker spells measured in days, a manager absent through illness or injury while an assistant ran the team, and the early "secretary" era where sources disagree about who picked the side. The bridge makes the answer to "who managed this match?" explicit and auditable, and every exception carries its own source.

**Why not only a bridge?** Without the intervals, tenure lengths, gaps and overlaps cannot be checked, and owners would need thousands of repetitive rows. Keeping both, with the bridge derived from the intervals, means one fact is stored once and the per-match view stays reproducible (SPEC §4.2 rule 8).

**How this reaches players.** A player's match-level record (the future `mufc_match_stats.csv`, U-5) would join on `match_id`, so "players who played under manager X" is a join through `mufc_match_staff.csv`. Until match-level player data exists, players join at season level: `mufc_matches.csv` → `season_id` → datasets 2, 3, 6 and 15.

### 7-1 — `mufc_matches.csv` (new dataset 16, club-level match register)

One row = one competitive first-team match played (or scheduled and then abandoned or voided) by the club. Key `match_id`. No player FK. This is a club fact table only; player-level match data stays deferred (U-5, U-7).

| Field | Type | Req/Opt | Value-state treatment | Validation rules | Notes |
|---|---|---|---|---|---|
| `match_id` | text, `M#####` | Required — key | None — identifier. | Assigned in chronological order at first capture; never reused. | Surrogate: a date plus opponent is not always unique (replays, abandoned and restaged matches). |
| `season_id` | season_id `YYYY-YY` | Required | None — key. | Valid season_id. | |
| `competition_code` | text | Required | None — identifier. | Must reference a `competitions.csv` row with `participant_type` = `club`. | FK → dataset 11; with `season_id` joins dataset 14. |
| `match_date` | date, ISO 8601 | Required column | Value + `match_date_status` + `match_date_granularity` (`day`, `month`, `year`; named apart from the D-05 precision column). | A day-precise date is needed to derive staff links (7-5); rows without one keep `needs_review` = `true`. | |
| `match_status` | enum {`played`, `abandoned`, `void`, `expunged`, `awarded`} | Required | None — classification. | `abandoned` = stopped and replayed; `void` = annulled; `expunged` = removed from the record (for example a competition cancelled mid-season); `awarded` = result given without the match being completed. | Only `played` and `awarded` rows count toward results. |
| `counts_as_competitive` | boolean | Required | None. | `true` only for competitions in the P-2a-5 competitive scope; friendlies are out of scope. | Wartime and preseason handling follows the approved `competition_scope` rules. |
| `venue_type` | enum {`home`, `away`, `neutral`} | Required column | Value + `venue_type_status`. | | |
| `ground_name` | free text | Optional | Value + `ground_name_status`. | Name as used at the time. | A grounds reference table is proposed in Part 8. |
| `opponent_name` | free text | Required | None. | Normalized name of the opponent as it was at the time. | |
| `raw_opponent_name` | free text | Optional | None. | As given by the source. | Clubs reference table deferred (U-46). |
| `round_or_stage` | enum, as `stage_reached` in Part 5 | Optional column | Value + `round_or_stage_status`. | Uses the P-5-3 scale; league matches are `not_applicable`. | Lets each match tie to the progress row. |
| `raw_round_name` | free text | Optional | None. | | |
| `tie_marker` | enum {`single_match`, `first_leg`, `second_leg`, `replay_1`, …} | Optional | None. | Same vocabulary as `final_match_marker` (P-2c-7). | |
| `mufc_goals` / `opponent_goals` | integer | Required column; value NULL unless established | Value + status each. | Score at the end of play, including extra time where played; shootout kicks are not goals. | |
| `decided_by` | enum {`normal_time`, `extra_time`, `penalty_shootout`, `drawing_of_lots`, `away_goals`, `aggregate`, `not_applicable`} | Optional column | Value + `decided_by_status`. | `not_applicable` for league matches. | |
| `shootout_mufc` / `shootout_opponent` | integer | Optional | Value + status each; `not_applicable` without a shootout. | | |
| `result` | enum {`win`, `draw`, `loss`} | Required column | Value + `result_status`; `calculated` from the goals. | Result after extra time; a shootout does not change it (a shootout win is a `draw` here, with `decided_by` = `penalty_shootout`). | Keeps results comparable across eras. |
| `attendance` | integer | Optional | Value + `attendance_status` + `attendance_precision`. | | Often `unknown` or `at_least` in early eras. |
| `needs_review` | boolean | Required | None. | `true` when the date, score, status or attribution is uncertain. | Provenance per Part 1 §3. |

### 7-2 — `mufc_staff.csv` (new dataset 17, people who held club roles)

One row = one person who held at least one role in 7-3 at the club. Key `staff_id`. People who were also MUFC players keep both identities, linked.

| Field | Type | Req/Opt | Value-state treatment | Validation rules | Notes |
|---|---|---|---|---|---|
| `staff_id` | text, `S#####` | Required — key | None. | Never reused; merge and redirect rules as for `canonical_player_id` (Part 1 §1). | |
| `full_name` | text | Required | None. | | |
| `known_as` | text | Optional | None. | | |
| `date_of_birth` | date | Optional | Value + status + precision. | | Used for identity resolution only. |
| `canonical_player_id` | text, `P#####` | Optional | Value + status (`not_applicable` when not a former MUFC player). | Must reference dataset 1 when present; never set on name similarity alone (SPEC §3). | Covers player-managers and former players on the staff. |
| `owner_id` | text | Optional | As above. | Must reference dataset 21 when present. | For chairmen who were also owners. |
| `needs_review` | boolean | Required | None. | | |

### 7-3 — `staff_roles.csv` (new reference dataset 18)

One row = one normalized role. Key `role_code`. The title used at the time is kept on each tenure (`title_as_used`), so normalization never rewrites history (the SPEC §8.1 principle).

| Field | Type | Notes |
|---|---|---|
| `role_code` | text | For example `manager` (also covers "secretary" in the early era where the secretary ran the team, "team manager", "head coach"), `caretaker_manager`, `assistant_manager`, `first_team_coach`, `goalkeeping_coach`, `fitness_coach`, `set_piece_coach`, `chairman`, `chief_executive`, `director_of_football`, `technical_director`, `sporting_director`, `chief_scout`. |
| `role_name` | text | Display name. |
| `role_group` | enum {`head_of_team`, `coaching_staff`, `football_executive`} | With the tenure's `team_code`, drives which tenures enter the bridge: first-team `head_of_team` and `coaching_staff` do; `football_executive` does not (7-0 point 4). |
| `description` | text | What the role covers, and the scope boundary. |

Scope (owner ruling 2026-12-04, resolves U-44):
- **First team:** the manager or head coach, the coaching staff and the football executives.
- **Reserve and academy teams:** the head coach of each team and age level only (for example the reserves, under-23s, under-21s, under-18s), where a source documents one. Their assistants and other staff are out of scope.
- **Women's team:** the head coach only.
- **Medical staff:** out of scope (doctors, physiotherapists and similar roles get no `role_code`). Analysis staff are also out of scope.

Which team a tenure belongs to is held on the tenure (`team_code`, 7-4), so the same `manager` role serves every team.

**`teams.csv` (new reference dataset 25):** one row = one club team as it existed at the time. Key `team_code` (for example `first_team`, `reserves`, `u23`, `u21`, `u18`, `women`). Fields: `team_name` as used at the time, `team_type` {`first_team`, `reserve`, `academy`, `women`}, `age_level` (text, blank when none), and validity dates, because age levels were renamed and restructured over time (the SPEC §8.1 principle).

### 7-4 — `mufc_staff_tenures.csv` (new dataset 19)

One row = one continuous spell of one person in one role. Key `tenure_id` (`T#####`). A change of title or role starts a new row.

| Field | Type | Req/Opt | Value-state treatment | Validation rules | Notes |
|---|---|---|---|---|---|
| `tenure_id` | text, `T#####` | Required — key | None. | | |
| `staff_id` | text | Required | None. | FK → dataset 17. | |
| `role_code` | text | Required | None. | FK → dataset 18. | |
| `team_code` | text | Required | None. | FK → dataset 25. For `team_code` other than `first_team`, `role_group` must be `head_of_team`. Football executives use `first_team`. | |
| `title_as_used` | text | Required | None. | The title the club or source used ("secretary", "manager", "head coach", "interim head coach"). | |
| `appointment_type` | enum {`permanent`, `caretaker`, `interim`, `joint`} | Required column | Value + status. | | `joint` for documented shared charge. |
| `start_date` / `end_date` | date | `start_date` required column; `end_date` NULL while current | Value + status + `_granularity` (`day`, `month`, `year`, `season`) each. | Half-open interval (7-0). `end_date` > `start_date`. Two `head_of_team` tenures may overlap only with `appointment_type` = `joint`, or where a documented caretaker spell sits inside a permanent tenure. | Resolves the U-38 question for this table by giving dates their own status. |
| `end_reason` | enum {`resigned`, `dismissed`, `contract_ended`, `retired`, `died`, `moved_role`, `left_by_mutual_consent`, `current`, `unknown`} | Required | Value + status. | `current` only when `end_date` is NULL. | |
| `tenure_note` | free text | Optional | None. | Source-documented context only. | |
| `needs_review` | boolean | Required | None. | | |

Matches managed, wins and win rate are not stored here: they are calculated from datasets 16 and 20 (`calculated`, with a `derivation_rule`), so they cannot drift from the match record.

### 7-5 — `mufc_match_staff.csv` (new dataset 20, the bridge)

One row = one person in one `head_of_team` or `coaching_staff` role for one match. Key `(match_id, staff_id, role_code)`.

| Field | Type | Req/Opt | Value-state treatment | Validation rules | Notes |
|---|---|---|---|---|---|
| `match_id` | text | Required — key | None. | FK → dataset 16. | |
| `staff_id` | text | Required — key | None. | FK → dataset 17. | |
| `role_code` | text | Required — key | None. | FK → dataset 18; `role_group` must be `head_of_team` or `coaching_staff`, and the linked tenure's `team_code` must be `first_team`. | Reserve, academy and women's team coaches have tenures but no match links, because their matches are not in `mufc_matches.csv` (U-49). |
| `tenure_id` | text | Optional | None. | FK → dataset 19; required when `link_basis` = `derived_from_tenure`. | |
| `link_basis` | enum {`derived_from_tenure`, `documented`} | Required | None. | `derived_from_tenure` rows come only from the date rule; `documented` rows need their own `sources.csv` link. A documented row overrides a derived row for the same match and role. | |
| `in_charge_of_team` | boolean | Required column | Value + status. | Exactly one `true` per played match, or two with a `joint` tenure; zero `true` flags the match for review. | Answers "who managed this match?". |
| `absence_note` | free text | Optional | None. | When the tenure holder did not take charge (illness, injury, suspension), the reason as documented. | A touchline ban does not by itself remove charge. |
| `needs_review` | boolean | Required | None. | | |

### 7-6 — `mufc_owners.csv` (new dataset 21, owning entities)

One row = one entity that held shares in the club or its holding company. Key `owner_id` (`OW#####`, chosen so it does not clash with `observation_id`'s `O#####`).

| Field | Type | Req/Opt | Notes |
|---|---|---|---|
| `owner_id` | text | Required — key | |
| `owner_name` | text | Required | As the entity was named at the time. |
| `owner_type` | enum {`individual`, `family_group`, `company`, `public_shareholders`, `other_institution`} | Required | `public_shareholders` is one aggregate row for the free float, never a list of individual small shareholders. |
| `controlled_by_owner_id` | text | Optional | Links a holding company to the person or group behind it; FK → this table. |
| `staff_id` | text | Optional | Where the owner also held a club office. |
| `needs_review` | boolean | Required | |

### 7-7 — `mufc_ownership_stakes.csv` (new dataset 22, ownership share over time)

One row = one owner's holding over one period during which the percentage did not change. Key `stake_id` (`OS#####`). A change in percentage closes the row and opens a new one.

| Field | Type | Req/Opt | Value-state treatment | Notes |
|---|---|---|---|---|
| `stake_id` | text | Required — key | None. | |
| `owner_id` | text | Required | None. | FK → dataset 21. |
| `holding_entity` | text | Required | None. | Which company the shares are in (the club company, a plc, or a listed parent), because the legal top company changed over time. |
| `start_date` / `end_date` | date | Required / NULL while current | Value + status + precision each. | Half-open interval (7-0). |
| `equity_share_pct` | decimal (0–100) | Required column | Value + status + precision. | Share of economic ownership. |
| `voting_share_pct` | decimal (0–100) | Optional column | Value + status + precision. | Kept separate because share classes can carry different votes. |
| `control_role` | enum {`controlling`, `significant_minority`, `minority`, `public_float`} | Required column | Value + status. | |
| `stake_note` | free text | Optional | None. | |
| `needs_review` | boolean | Required | None. | |

Rule: for any date and `holding_entity`, the percentages of all stakes in force sum to at most 100; where they cannot be shown to sum to 100 the shortfall is reported as unknown, never assigned.

### 7-8 — `mufc_finance_events.csv` (new dataset 23, investment and debt creation) and `mufc_club_finances.csv` (new dataset 24, debt burden)

**`mufc_finance_events.csv`:** one row = one dated transaction. Key `event_id` (`FE#####`).

| Field | Type | Req/Opt | Value-state treatment | Notes |
|---|---|---|---|---|
| `event_id` | text | Required — key | None. | |
| `event_date` | date | Required column | Value + status + precision. | |
| `event_type` | enum {`share_purchase` (money to selling shareholders), `equity_investment` (new money into the club), `shareholder_loan`, `debt_raised`, `debt_refinanced`, `debt_repaid`, `dividend_paid`, `share_issue_to_public`} | Required | None. | Separates buying shares from others from putting money into the club, which is the distinction that "investment into the club" needs. |
| `owner_id` | text | Optional | None. | FK → dataset 21. |
| `amount_gbp` | decimal, whole pounds | Required column | Value + status + precision; `calculated` with a `derivation_rule` naming the exchange rate and its date when the source reported another currency. | The published figure, always in British pounds, nominal (no inflation adjustment; owner ruling 2026-12-04). |
| `reported_amount` / `reported_currency` | decimal / ISO 4217 code | Optional; required when the source reported a currency other than GBP | None — as reported. | Kept only so a conversion can be audited; never published as the headline figure. |
| `debt_borrower_entity` | text | Optional | None. | Which company carries the debt, so debt secured on the club can be told apart from debt held higher up an ownership chain. |
| `event_note` | free text | Optional | None. | |
| `needs_review` | boolean | Required | None. | |

**`mufc_club_finances.csv`:** one row = one financial year for one reporting entity. Key `(fiscal_year_id, reporting_entity)`; `fiscal_year_id` is `FY` + the year the financial year ends (`FY2024`).

| Field | Type | Value-state treatment | Notes |
|---|---|---|---|
| `fiscal_year_id`, `reporting_entity` | text | None — key. | |
| `period_end_date` | date | None. | |
| `season_id` | season_id | None. | The season the financial year covers; the join to matches. |
| `gross_debt` | decimal, whole pounds | Value + status + precision. | Borrowings as reported. |
| `cash` | decimal, whole pounds | Value + status + precision. | |
| `net_debt` | decimal, whole pounds | Value + status; `calculated` when derived from the two above. | |
| `finance_costs` | decimal, whole pounds | Value + status + precision. | Interest and other finance costs for the year. |
| `net_transfer_payables` | decimal, whole pounds | Value + status + precision. | Kept separate from borrowings, not added into debt. |
| `finance_note` | free text | None. | Changes of accounting basis or reporting entity. |
| `needs_review` | boolean | None. | |

All money columns in both tables are British pounds, nominal, never adjusted for inflation (owner ruling 2026-12-04). A figure the source reported in another currency is converted at a documented rate and marked `calculated`. Early eras without published accounts stay `unknown` or `not_tracked`; nothing is estimated.

### 7-9 — Validation and cross-dataset rules

1. **Keys and references:** every key is unique; every FK resolves.
2. **One person in charge:** each `played` match has exactly one `in_charge_of_team` = `true` row (two with a `joint` tenure); otherwise the match is flagged.
3. **Bridge reproducibility:** regenerating the `derived_from_tenure` rows from tenures and match dates must give the same rows; a difference flags review. `documented` rows are never overwritten by regeneration.
4. **Tenure coverage:** a played match with a day-precise date and no `head_of_team` link is reported as a coverage gap, never filled by guess.
5. **Date joins for owners and executives:** owner-to-match and executive-to-match joins use the half-open rule in 7-0 against `match_date`; a match whose date is not day-precise is not joined.
6. **Stakes sum:** the 100 per cent rule in 7-7.
7. **Results and progress:** a final in `mufc_matches.csv` must agree with the `champion` or `runner_up` row in dataset 14 and with `mufc_finals.csv`; disagreement flags, never auto-corrects.
8. **People and players:** a `canonical_player_id` on a staff row must not be inferred from name alone (SPEC §3).
9. **Money:** every published amount is in British pounds, nominal; a converted or summed figure is `calculated` with a `derivation_rule`, and a converted figure keeps its reported amount and currency for audit.
11. **Team scope:** only `first_team` tenures produce bridge rows; a reserve, academy or women's team tenure must have `role_group` = `head_of_team`.
10. **Source traceability:** every published row has at least one `sources.csv` link (`target_dataset`, `target_row_key`); conflicts follow Part 1 §3.

### Decisions (Pass 7) — OWNER-APPROVED 2026-12-06

- **P-7-1 Linking approach — OWNER-APPROVED 2026-12-06.** *Recommend:* dated intervals as the source of truth, a derived and evidence-corrected bridge for matchday staff, and date joins for owners and executives (7-0). *Alternatives considered:* date joins only — rejected: caretakers, absences and the secretary era make "who managed this match" wrong on exactly the matches people care about; an explicit per-match table for everyone — rejected: owners and executives would repeat on every match with no extra information.
- **P-7-2 Club-level match register — OWNER-APPROVED 2026-12-06.** *Recommend:* add `mufc_matches.csv` now as a club fact table, and keep player-match data deferred (U-5, U-7). This also gives finals their result and venue (U-29) and gives captaincy's match-level acting-captain count a future anchor. *Alternative considered:* link staff to seasons only — rejected: the owner asked for links to games.
- **P-7-3 Surrogate `match_id` — OWNER-APPROVED 2026-12-06.** *Recommend:* `M#####`. *Alternative considered:* a composite of date, competition and opponent — rejected: replays and restaged matches break uniqueness.
- **P-7-4 Result convention — OWNER-APPROVED 2026-12-06.** *Recommend:* `result` after extra time, shootouts recorded separately in `decided_by` and the shootout scores. *Alternative considered:* count a shootout win as a win — rejected: it mixes eras and inflates win rates.
- **P-7-5 Separate staff identities — OWNER-APPROVED 2026-12-06.** *Recommend:* `mufc_staff.csv` with an optional link to `canonical_player_id`. *Alternative considered:* add staff to `mufc_players.csv` — rejected: SPEC §1.3 limits that file to players with a competitive appearance.
- **P-7-6 Normalized role plus title used — OWNER-APPROVED 2026-12-06.** *Recommend:* `role_code` with `title_as_used` on each tenure, so "secretary", "manager" and "head coach" share one role without rewriting history. *Alternative considered:* separate roles for manager and head coach — rejected: the owner treats them as one role, and the label is kept anyway.
- **P-7-7 Staff scope (owner ruling 2026-12-04) — OWNER-APPROVED 2026-12-06.** First-team manager or head coach, coaching staff and football executives; the head coach of each reserve and academy team and age level where documented; the women's team head coach; no medical staff. Team held as `team_code` on each tenure, with a `teams.csv` reference (dataset 25). *Alternative considered:* separate roles per team (`u18_head_coach`, …) — rejected: age levels were renamed over time, and one role with a team code handles that.
- **P-7-8 Matches managed are calculated — OWNER-APPROVED 2026-12-06.** *Recommend:* no stored totals on tenures; totals come from datasets 16 and 20. *Alternative considered:* store source-reported totals — rejected, as in SPEC §8.6: source totals go to `sources.csv` as validation observations.
- **P-7-9 Owners as entities with a control chain — OWNER-APPROVED 2026-12-06.** *Recommend:* `mufc_owners.csv` with `controlled_by_owner_id` and one aggregate public-float row. *Alternative considered:* owner names as text on stakes — rejected: holding companies and the people behind them could not be joined.
- **P-7-10 Stake periods — OWNER-APPROVED 2026-12-06.** *Recommend:* a new row whenever the percentage changes, with equity and voting shares kept apart. *Alternative considered:* one row per owner with a current percentage — rejected: it loses the history the owner asked for.
- **P-7-11 Investment versus purchase — OWNER-APPROVED 2026-12-06.** *Recommend:* `mufc_finance_events.csv` with an `event_type` that separates money into the club from money to selling shareholders, and debt raised from debt refinanced or repaid. *Alternative considered:* a single "investment" figure per owner — rejected: it would mix the two and could not show debt creation.
- **P-7-12 Annual debt burden — OWNER-APPROVED 2026-12-06.** *Recommend:* `mufc_club_finances.csv` per financial year and reporting entity, with gross debt, cash, net debt, finance costs and transfer payables as separate columns. *Alternative considered:* a single "total debt" column — rejected: definitions differ by year and entity.
- **P-7-13 Money in pounds (owner ruling 2026-12-04) — OWNER-APPROVED 2026-12-06.** All published amounts in British pounds, nominal, with no inflation adjustment; amounts reported in another currency are converted at a documented rate and marked `calculated`, with the reported amount kept for audit. *Alternative considered:* publish in the reported currency — rejected by the owner.
- **P-7-14 Registration and gating — OWNER-APPROVED 2026-12-06.** *Recommend:* after approval, register datasets 16 to 25 in Part 1 §4, add rows to SPEC §4.1 and an item to the Stage 1 "Working in parts" list, then write schema models and tests in Stage 1B style; gate collection on Stage 2+ reconnaissance. *Alternative considered:* collect now — rejected: the project's stage rules require reconnaissance first.

### Unresolved questions (Pass 7)

- **U-44 (RESOLVED by owner ruling, 2026-12-04).** See P-7-7.
- **U-45.** Who counts as in charge in the early "secretary" era, where the committee or directors may have picked the team; decided at Stage 2+ from what sources say, with `needs_review` until then.
- **Known limitation (owner-accepted 2026-12-06).** Coaching-staff tenures before the Ferguson era are sparse. The owner accepted this because clubs employed far fewer coaching staff then; missing early assistants and trainers are not treated as a defect, and no row is invented to fill the gap.
- **U-46.** Whether to add a clubs (opponents) reference table; proposed later, once matches exist. Grounds are covered by the Part 8 club-history proposal (`part8_club_history.md`), which would replace `ground_name` here with a ground reference.
- **U-47 (RESOLVED by owner ruling, 2026-12-04).** No inflation adjustment; all money in British pounds (P-7-13).
- **U-48.** Which entity's accounts count as "the club" in each era (club company, plc, listed parent), and how to show debt held above the club, such as at a holding company; decided at Stage 2+ against the filings.
- **U-49.** Whether to add match registers for the reserve, academy and women's teams, so their head coaches can link to games as the first-team staff do. Not proposed now: their tenures are recorded, and they link to the club by date and season only.
- **U-50.** Which exchange-rate source to use for conversions to pounds (for example a central bank daily rate on the transaction date); decided at Stage 2+.

*End of Part 7 — drafted 2026-12-04; P-7-7 and P-7-13 recorded as owner rulings 2026-12-04; all proposals P-7-1 to P-7-14 and the competition codes OWNER-APPROVED 2026-12-06.*

## Appendix A - Register of unresolved schema decisions (consolidated 2026-11-13)

This register lists every open question U-1 to U-43 in one place, as the Stage 1 deliverable "list of unresolved schema decisions" requires. It summarizes the entries above; the Part that defines each question stays the authority. Status values: Resolved (decided), Deferred (the owner chose to wait), Open (waits on later-stage evidence). Count: 12 resolved, 1 deferred, 30 open.

| ID | Topic | Status | Where decided, or what it waits on |
|---|---|---|---|
| U-1 | Season attribution of bare years in the titles workbook | Resolved | Owner ruling 2026-10-25 (Part 1 section 5) |
| U-2 | `data_origin` value set against SPEC sections 6.1 to 6.4 | Resolved | 2026-11-13; the four values match the four SPEC layers |
| U-3 | `verification_status` and `confidence` enumerations; selection-rationale marker | Open | Stage 9 (reconciliation) and Stage 15 |
| U-4 | Keys of finals, honors and international honors | Resolved | P-2c-2, P-2c-7 (2026-10-29), P-3-6 (2026-11-13) |
| U-5 | Optional datasets and a seasons dimension table | Open | Stage 2+ reconnaissance; created only when sources support them |
| U-6 | Identity and metadata fields of `mufc_players.csv` | Resolved | Part 1b, 2026-10-25 |
| U-7 | Match-level grain | Open | Adopted only when reliable match-level data exists (Stage 2+) |
| U-8 | Competition category set | Resolved | Owner ruling 2026-10-27 |
| U-9 | Linking competition eras into families | Open | Stage 2+ reconnaissance |
| U-10 | Substitute appearances out | Open | Stage 2+ reconnaissance |
| U-11 | Derived playing-time percentages | Resolved | P-2a-28: no percentage field now |
| U-12 | Scope of world-level club events | Resolved | Owner ruling 2026-10-27 |
| U-13 | Scope of specific historical competitions | Resolved | Owner rulings 2026-10-27 |
| U-14 | Shootout kicks in goals | Open | Stage 2+ reconnaissance |
| U-15 | Era availability of shots and chances created | Open | Stage 2+ reconnaissance |
| U-16 | Match-level evidence for winning goals | Open | Depends on U-5 and U-7 |
| U-17 | Recording of penalties taken, scored and missed | Open | Stage 2+ reconnaissance |
| U-18 | Own-goal attribution to players | Open | Stage 2+ reconnaissance |
| U-19 | Era availability of key passes | Open | Stage 2+ reconnaissance |
| U-20 | Era availability of defensive metrics | Open | Stage 2+ reconnaissance |
| U-21 | Source definition variants of defensive metrics | Open | Stage 2+ reconnaissance |
| U-22 | Era availability of goalkeeping metrics | Open | Stage 2+ reconnaissance |
| U-23 | Definition variants of clean sheets and goals conceded | Open | Stage 2+ reconnaissance |
| U-24 | Yellow card counted before a second-yellow dismissal | Open | Stage 2+ reconnaissance |
| U-25 | Derived value when all inputs are zero | Resolved | Owner decision 2026-10-29 |
| U-26 | Registering the seasonal breakdown dataset | Resolved | 2026-11-13: added to Part 1 section 4 as dataset 13 |
| U-27 | Title date for league titles | Open | Stage 2+ reconnaissance |
| U-28 | Lost finals | Resolved | 2026-11-13: runner-up rows in the competition progress dataset (P-5-7) |
| U-29 | Starter status, minutes, result and venue of finals | Open | Depends on U-5 and U-7 |
| U-30 | Friendlies in international caps | Resolved | Owner decision 2026-11-13 (included) |
| U-31 | Competition scope for other confederations | Open | When such competitions are first needed |
| U-32 | `nations.csv` field definitions | Deferred | Owner decision 2026-11-13: define at Stage 12 |
| U-33 | Finer international finals dataset | Open | Stage 2+ reconnaissance |
| U-34 | The club's own youth system in early eras | Open | Stage 13 |
| U-35 | Provisional note-category set | Open | Stage 2+ reconnaissance |
| U-36 | Eligible match scope for acting-captain count ceilings | Open | After source reconnaissance and the pilot |
| U-37 | Calibration of captaincy review flags | Open | The pilot |
| U-38 | Status columns for captaincy dates | Open | The pilot |
| U-39 | Individual-award identifiers for international honors | Open | Stage 12 |
| U-40 | Stage values for qualifying and early rounds | Open | Stage 2+ reconnaissance |
| U-41 | Round-by-round source coverage by era | Open | Stage 2+ reconnaissance |
| U-42 | Matches available for selection and other source-specific participation measures | Open | Stage 2+ reconnaissance; no catch-all field |
| U-43 | Competition-level matchday inclusions and registration lists | Open | Stage 2+ reconnaissance |
| U-44 | Staff scope (academy, reserve and women's head coaches) | Resolved | Owner ruling 2026-12-04 (P-7-7) |
| U-45 | Who was in charge in the secretary era | Open | Stage 2+ reconnaissance; `needs_review` until then |
| U-46 | Clubs (opponents) reference table | Open | Proposed once matches exist; grounds go to Part 8 |
| U-47 | Inflation adjustment and currency | Resolved | Owner ruling 2026-12-04 (P-7-13): pounds, nominal |
| U-48 | Which entity's accounts count as the club in each era | Open | Stage 2+, against the filings |
| U-49 | Match registers for reserve, academy and women's teams | Open | Not proposed now |
| U-50 | Exchange-rate source for conversions to pounds | Open | Stage 2+ |

*End of Appendix A.*


## Part 8 — club history: identities, grounds, seasons and events (owner addition 2026-12-04; extends SPEC §2.6 and §4.1)

**Status:** APPROVED 2026-12-04 (drafted the same day) at the owner's direction ("Yes, please build that", in reply to the gaps review recommending club history tables). Proposals P-8-1 to P-8-12 OWNER-APPROVED 2026-12-04. First population built in Stage 3 from MUFCInfo match and history pages, with Wikipedia and Companies House for identity dates. Conventions per Part 1: identifiers (§1), value states (§2, D-03, D-05), provenance (§3). Every example below is illustrative, not a sourced record.

**Scope split with Part 7.** Part 7 (owner-approved 2026-12-06 and merged into this dictionary) owns matches (dataset 16), staff and tenures (17–20), owners, stakes and finance (21–24) and `teams.csv` (25), plus the opponents/clubs reference table (its U-46). Part 8 owns the club's own identity over time, its grounds, a season dimension and a club-level events timeline. Datasets 26–30. ID prefixes already taken and avoided here: `P`, `N`, `O`, `M`, `S`, `T`, `OW`, `OS`, `FE`.

**What is already covered elsewhere, and not repeated here.** League position, stage reached and outcome per competition and season are in dataset 14 (`mufc_competition_progress.csv`). Titles are in dataset 5. Player-level narrative is in dataset 9 (`mufc_historical_notes.csv`). Managers, owners and takeovers are Part 7 rows; events here point to them rather than repeating names or amounts.

### 8-0 — Design in one paragraph

Three reference tables give history its fixed points: who the club was (`mufc_club_identities.csv`), where it played (`grounds.csv`, `mufc_home_grounds.csv`) and which seasons exist (`mufc_seasons.csv`). One fact table, `mufc_club_events.csv`, records dated club-level events (founding, renaming, ground moves, the Munich air disaster, promotions and relegations, wartime suspension, takeovers, stadium development) and links each to the rows that hold the structured facts. A bridge, `mufc_club_event_players.csv`, says which players were involved in an event and how, so "players who survived Munich" is a query rather than a set of free-text notes. All intervals are half-open (`start_date <= d < end_date`, `end_date` NULL while current), matching Part 7.

### 8-1 — `mufc_club_identities.csv` (new dataset 26, reference)

One row = one name or organizational identity the club played under, for one period. Key `identity_code`. History is not rewritten: a match in 1890 belongs to the identity in force then (SPEC §1.2, §8.1 principle).

| Field | Type | Req/Opt | Value-state treatment | Validation rules | Notes |
|---|---|---|---|---|---|
| `identity_code` | text, upper snake case | Required — key | None — identifier. | Unique; never reused. | Illustrative: `NEWTON_HEATH_LYR`, `NEWTON_HEATH`, `MANCHESTER_UNITED`. |
| `official_name` | text | Required | None. | Name as used at the time. | |
| `short_name` | text | Optional | None. | | |
| `organization_type` | enum {`works_team`, `members_club`, `limited_company`, `plc`, `other`} | Required column | Value + `organization_type_status`. | `other` requires `identity_note`. | Legal ownership detail stays in Part 7. |
| `start_date` / `end_date` | reduced-precision ISO 8601 date (P-1b-1) | `start_date` required column; `end_date` NULL while current | Value + status each; precision is carried by the reduced-precision form (P-1b-1). | Periods must not overlap; consecutive periods should abut (a gap flags `needs_review`). | Founding dates are often disputed; `disputed` status per Part 1 §2. |
| `predecessor_identity_code` | text | Optional | None. | FK → this table; NULL only for the first identity. | |
| `change_event_id` | text, `CE#####` | Optional | None. | FK → dataset 29; the event that started this identity. | Link, don't duplicate. |
| `identity_note` | free text | Optional | None. | No unsourced claims. | |
| `needs_review` | boolean | Required | None. | | Provenance per Part 1 §3. |

### 8-2 — `grounds.csv` (new dataset 27, reference)

One row = one physical ground. Key `ground_code`. The same ground under a later name (sponsorship, renaming) stays one row; names over time go in `ground_names` (below). Opponents' grounds are included only when needed as a neutral or away venue reference (P-8-4).

| Field | Type | Req/Opt | Value-state treatment | Validation rules | Notes |
|---|---|---|---|---|---|
| `ground_code` | text, upper snake case | Required — key | None. | Unique; never reused. | Illustrative: `NORTH_ROAD`, `BANK_STREET`, `OLD_TRAFFORD`, `MAINE_ROAD`. |
| `primary_name` | text | Required | None. | The best-known name, for display only. | |
| `locality` | text | Optional | Value + `locality_status`. | Town or district as used at the time. | |
| `latitude` / `longitude` | decimal | Optional | Value + status each. | WGS84; `unknown` for lost grounds without an established site. | |
| `opened_date` / `closed_date` | reduced-precision date | Optional | Value + status each; precision is carried by the reduced-precision form (P-1b-1). | `closed_date` NULL while in use. | |
| `ground_note` | free text | Optional | None. | | |
| `needs_review` | boolean | Required | None. | | |

**`ground_names.csv` (child of dataset 27):** one row = one name a ground carried in one period. Key `(ground_code, start_date)`. Lets a match in any year show the name used then.

| Field | Type | Req/Opt | Value-state treatment | Validation rules | Notes |
|---|---|---|---|---|---|
| `ground_code` | text | Required — key | None. | FK → dataset 27. | |
| `ground_name` | text | Required | None. | Name as used at the time. | |
| `start_date` / `end_date` | reduced-precision date | `start_date` required (key) | Value + status each. | Half-open; names of one ground do not overlap. | |

**`ground_capacities.csv` (child of dataset 27):** one row = one documented capacity figure in force from a date. Key `(ground_code, effective_date)`. Record attendances are not stored here: they are derived from `mufc_matches.csv` (P-8-10).

| Field | Type | Req/Opt | Value-state treatment | Validation rules | Notes |
|---|---|---|---|---|---|
| `ground_code` | text | Required — key | None. | FK → dataset 27. | |
| `effective_date` | reduced-precision date | Required (key) | Value + status. | | |
| `capacity` | integer | Required column | Value + status + precision (D-05). | Positive integer; early figures are often estimates (`at_least`). | |
| `capacity_basis` | enum {`official`, `licensed`, `estimated`, `other`} | Required | None. | | |

### 8-3 — `mufc_home_grounds.csv` (new dataset 28)

One row = one period in which the club's first team used one ground as home. Key `(ground_code, start_date)`. A period can be temporary (for example a ground-share after war damage), so more than one row can be in force only when `home_ground_type` differs.

| Field | Type | Req/Opt | Value-state treatment | Validation rules | Notes |
|---|---|---|---|---|---|
| `ground_code` | text | Required — key | None. | FK → dataset 27. | |
| `start_date` / `end_date` | reduced-precision date | `start_date` required | Value + status each; precision is carried by the reduced-precision form (P-1b-1). | Half-open. At most one `primary` row in force on any date. | |
| `home_ground_type` | enum {`primary`, `temporary`, `occasional`} | Required | None. | `temporary` = the club's home for a period while its primary ground was unusable; `occasional` = individual home fixtures moved elsewhere. | |
| `team_code` | text | Required | None. | FK → Part 7 dataset 25; `first_team` unless documented otherwise. | Reserve and women's home grounds can be added without a new table. |
| `reason_event_id` | text, `CE#####` | Optional | None. | FK → dataset 29. | For example the event that forced a move. |
| `needs_review` | boolean | Required | None. | | |

**Proposed change to Part 7 (P-8-5):** `mufc_matches.csv` gains `ground_code` (FK → dataset 27, value + status), keeping `ground_name` as the raw source text. For `home` matches a missing `ground_code` can be derived from the primary or temporary row in force on `match_date` (`calculated`, rule id recorded), and a documented exception overrides it.

### 8-4 — `mufc_seasons.csv` (new dataset 30, season dimension; resolves part of U-5)

One row = one club season in scope. Key `season_id`. A missing row means a season is not in scope, never that nothing happened. Placed after events in numbering only because it was added last; it is referenced by every seasonal dataset.

| Field | Type | Req/Opt | Value-state treatment | Validation rules | Notes |
|---|---|---|---|---|---|
| `season_id` | season_id `YYYY-YY` | Required — key | None. | Valid season_id (Part 1 §1). | |
| `season_type` | enum {`regular`, `wartime`, `abandoned`, `in_progress`} | Required | None. | `wartime` = official competition suspended and regional or wartime competitions played; `abandoned` = the season started and was voided (for example the 1939-40 Football League season, illustrative). | Ties to P-2a-5 `competition_scope`, which decides whether wartime matches count. |
| `start_date` / `end_date` | reduced-precision date | Optional | Value + status each. | Dates of the first and last competitive first-team match; `calculated` from dataset 16 once matches exist. | |
| `identity_code` | text | Required | None. | FK → dataset 26; the identity in force at `start_date`. A mid-season change is flagged with `needs_review` and an event. | |
| `primary_ground_code` | text | Optional | Value + status; `calculated` from dataset 28. | FK → dataset 27. | |
| `league_competition_code` | text | Optional | Value + status (`not_applicable` before league football). | FK → dataset 11; the league the club played in that season. | Position and outcome stay in dataset 14 (no duplication). |
| `league_tier` | integer | Optional | Value + status. | 1 = top division of the English pyramid at the time. | Makes promotions and relegations queryable across renamed divisions. |
| `season_note` | free text | Optional | None. | | |
| `needs_review` | boolean | Required | None. | | |

### 8-5 — `mufc_club_events.csv` (new dataset 29, club-level events timeline)

One row = one dated, documented event in club history. Key `event_id` (`CE#####`, assigned in chronological order at first capture, never reused). Events record what happened and why it matters; structured facts live in the linked rows.

| Field | Type | Req/Opt | Value-state treatment | Validation rules | Notes |
|---|---|---|---|---|---|
| `event_id` | text, `CE#####` | Required — key | None. | Unique; never reused. | `CE` avoids the taken prefixes. |
| `event_date` | reduced-precision date (P-1b-1) | Optional | Value + `event_date_status`; precision is carried by the reduced-precision form. | At least one of `event_date` and `event_season` whenever either can be established (SPEC §2.6 req. 3). | |
| `event_end_date` | reduced-precision date | Optional | As above. | For events with a duration (a wartime suspension, a ground rebuild). | |
| `event_season` | season_id | Optional | Value + status. | FK → dataset 30. | |
| `event_category` | enum, provisional (P-8-7) | Required | None. | One token; `other` requires the reason in `event_text`. | |
| `event_title` | text, at most 80 characters | Required | None. | Neutral wording; no promotional language. | Illustrative: "Club renamed Manchester United". |
| `event_text` | free text | Required | None. | Fact-based, concise, attributable (SPEC §2.6 reqs 1, 4, 5). | |
| `historical_significance` | free text, one sentence | Required | None. | | Same rule as dataset 9. |
| `linked_match_id` | text, `M#####` | Optional | None. | FK → dataset 16. | |
| `linked_competition_code` / `linked_season_id` | text / season_id | Optional | None. | FK → datasets 11 / 30; with both set, joins dataset 14. | Promotion and relegation events point here. |
| `linked_ground_code` | text | Optional | None. | FK → dataset 27. | |
| `linked_identity_code` | text | Optional | None. | FK → dataset 26. | |
| `linked_staff_id` / `linked_tenure_id` | text | Optional | None. | FK → Part 7 datasets 17 / 19. | Manager appointments: the tenure is the fact; an event is created only when the change is historically significant (P-8-8). |
| `linked_owner_id` / `linked_stake_id` / `linked_finance_event_id` | text | Optional | None. | FK → Part 7 datasets 21 / 22 / 23. | Takeovers point to the stake and finance rows; amounts are never repeated here. |
| `needs_review` | boolean | Required | None. | | Provenance in `sources.csv` with `target_dataset` = `mufc_club_events`. |

### 8-6 — `mufc_club_event_players.csv` (bridge, part of dataset 29)

One row = one player's involvement in one club event. Key `(event_id, canonical_player_id, involvement_code)`.

| Field | Type | Req/Opt | Notes |
|---|---|---|---|
| `event_id` | text | Required | FK → dataset 29. |
| `canonical_player_id` | text | Required | FK → dataset 1. |
| `involvement_code` | enum, provisional {`died`, `survived`, `injured`, `career_ended`, `participant`, `scorer`, `captain`, `other`} | Required | `other` requires `involvement_note`. |
| `involvement_note` | free text | Optional | |
| `player_note_id` | text, `N#####` | Optional | FK → dataset 9 when the player's own note describes the same event. |
| `needs_review` | boolean | Required | |

**Proposed change to Part 3 (P-8-9):** `mufc_historical_notes.csv` gains optional `linked_event_id` (FK → dataset 29), so a player note about a club event points to it (SPEC §2.6 req. 7, link don't duplicate).

### 8-7 — Validation and cross-dataset rules

1. Keys unique; every FK resolves, including Part 7 targets once those datasets exist.
2. Identity periods (26) do not overlap; every `season_id` in dataset 30 maps to exactly one identity at its start date.
3. At most one `primary` home-ground row in force on any date for a team (28).
4. Every identity change and every primary ground change has a matching event in dataset 29 (`name_change`, `ground_move`), and the dates agree at their shared precision; a mismatch flags both rows.
5. A `promotion` or `relegation` event's `league_tier` change must agree with dataset 30 for the two seasons either side.
6. Events never carry statistics, scores or money; those belong to the linked rows. A reviewer check rejects numerals in `event_title` other than dates and ordinals.
7. Nothing is inferred: an empty event bridge for a player is not evidence of non-involvement.
8. MUFCInfo-derived rows carry `source` = `mufcinfo` and are credited per the owner's permission of 2026-11-21 (see `docs/SOURCES_PERMISSIONS.md`).

### Decisions (Part 8) — proposed, awaiting owner

- **P-8-1 Club identity table — OWNER-APPROVED 2026-12-04.** *Recommend:* one row per name or organizational identity with half-open dates. *Alternative:* a single `club_name` column on seasons; rejected, because a change can fall mid-season and the predecessor chain is lost.
- **P-8-2 Grounds as a reference table, with names and capacities as child tables — OWNER-APPROVED 2026-12-04.** *Recommend* as above. *Alternative:* one row per ground name; rejected, because the same pitch would appear as several grounds.
- **P-8-3 Home-ground periods separate from grounds — OWNER-APPROVED 2026-12-04.** *Recommend:* dataset 28 with `primary`, `temporary`, `occasional`. *Alternative:* `opened`/`closed` dates on grounds alone; rejected, because the club shared grounds it did not own.
- **P-8-4 Grounds scope — OWNER-APPROVED 2026-12-04.** *Recommend:* every ground the club used as home, plus neutral venues of finals and replays when matches need them. Other clubs' grounds wait for Part 7's clubs table.
- **P-8-5 Ground reference on matches — OWNER-APPROVED 2026-12-04.** *Recommend:* add `ground_code` to `mufc_matches.csv` (Part 7) alongside the raw `ground_name`.
- **P-8-6 Season dimension — OWNER-APPROVED 2026-12-04.** *Recommend:* dataset 30 as the single list of in-scope seasons, with `season_type` and `league_tier`. League results stay in dataset 14.
- **P-8-7 Event categories (provisional) — OWNER-APPROVED 2026-12-04.** `founding`, `name_change`, `organizational_change`, `ground_move`, `ground_development`, `disaster`, `promotion`, `relegation`, `competition_entry`, `competition_withdrawal`, `wartime_suspension`, `ownership_change`, `manager_change`, `financial_crisis`, `club_record`, `first_or_last`, `other`.
- **P-8-8 Selectivity — OWNER-APPROVED 2026-12-04.** *Recommend:* an event row only when the change is historically significant on its own; routine appointments and transfers stay as tenure or player rows. This keeps the timeline from becoming a general web-research project (SPEC §2.6 closing paragraph).
- **P-8-9 Player-event bridge and note link — OWNER-APPROVED 2026-12-04.** *Recommend* the bridge (8-6) plus `linked_event_id` on dataset 9.
- **P-8-10 Club records are derived, not stored — OWNER-APPROVED 2026-12-04.** *Recommend:* record wins, defeats and attendances are calculated from `mufc_matches.csv` when it is populated, as a derived `mufc_club_records.csv` with a rule id. No hand-entered records.
- **P-8-11 Numbering — OWNER-APPROVED 2026-12-04.** Datasets 26 (identities), 27 (grounds, with `ground_names.csv` and `ground_capacities.csv`), 28 (home grounds), 29 (events, with the player bridge), 30 (seasons).
- **P-8-12 Source crediting — OWNER-APPROVED 2026-12-04.** *Recommend:* MUFCInfo is credited in the README, in `sources.csv` registry metadata and on every published release, as the condition of the owner's permission.

### Unresolved questions (Part 8)

- **U-51.** The founding date and the precise status of the early works team (Newton Heath LYR) are disputed in the literature; Stage 2 reconnaissance decides which sources are compared. No decision now.
- **U-52.** Whether the women's team history (disbanded and refounded) gets its own identity rows or only `team_code` rows in Part 7. No decision now.
- **U-53.** Whether to include non-competitive milestones (tours, testimonials, notable friendlies) as events; recommended out of scope unless the owner asks.


## Part 9 — Player match appearances (dataset 31)

**Status:** OWNER-APPROVED 2026-12-04. Model: `src/schema/match_appearances.py`.

### 9-1 — `mufc_match_appearances.csv` (new dataset 31)

One row = one player's participation in one competitive first-team match (started, or came on as a substitute). Key `(match_id, canonical_player_id)`. FKs to `mufc_matches.csv` (Part 7) and dataset 1. Unused substitutes get no row. Season and competition totals in dataset 2 are sums of these rows (rule `LINEUP_SUM_v1`).

| Field | Type | Required | Value state | Rules | Notes |
|---|---|---|---|---|---|
| `match_id` | text `M#####` | Required — key | None. | FK → `mufc_matches.csv`. | |
| `canonical_player_id` | text `P#####` | Required — key | None. | FK → dataset 1. | |
| `season_id` | text `YYYY-YY` | Required | None. | Equals the match's `season_id`. | Denormalized for filtering. |
| `competition_code` | text | Required | None. | Equals the match's `competition_code`. | Denormalized for filtering. |
| `role` | enum {`starter`, `substitute`} | Required | None. | | |
| `shirt_number` | text | Optional | None. | As printed in the source line-up. | |
| `goals` | integer ≥ 0 | Required | None. | Own goals excluded (P-2a-13). Where an early line-up lacks goal minutes, the player page's higher tally is used. | |
| `sent_off` | boolean | Required | None. | | |
| `substitution_detail` | text | Optional | None. | Raw source text, e.g. "ON for X 67'". | |
| `sub_on_minute` | integer | Optional | None. | Substitutes only. | |
| `minutes` | integer | Optional | Value + `minutes_status` + `minutes_precision` (D-05). | Calculated (rule `MINUTES_FROM_LINEUP_v1`): starters from 0, substitutes from `sub_on_minute`, to the minute substituted off or the end of the match (90, or 120 after extra time). Stoppage time is not counted. Sent-off players and substitutions without a minute → `unknown`. Cup matches where extra time is not recorded either way → precision `at_least`. | Season sums in dataset 2 use `partial` when any match's minutes are unknown. |


## Part 10 — External player-season statistics (dataset 32)

**Status:** Requested by the owner 2026-12-05 ("Create a new table (seasonal player data) if it makes sense"). Model: `src/schema/external_season_stats.py`.

### 10-1 — `external_player_season_stats.csv` (new dataset 32)

One row = one outside source's figures for one player, season and competition group, stored exactly as the source reports them. It is a cross-check table: datasets 2–4 are not overwritten from it. First source: Wikipedia season pages ("Squad statistics") and player pages (club career table, Manchester United first-team rows only). Key `(source, source_page_type, source_player_ref or source_player_name, season_id, raw_competition_label)`. Differences against the MUFCInfo-derived tables are listed for review in `wiki_comparison.csv`.

| Field | Type | Required | Value state | Rules | Notes |
|---|---|---|---|---|---|
| `canonical_player_id` | text `P#####` | Optional | None. | Present exactly when `match_status` = `matched`. | FK → dataset 1. |
| `match_status` | enum {`matched`, `unmatched`, `ambiguous`} | Required | None. | Matched on the linked article first, then name within the season's players. | Unmatched rows are mostly squad members with no competitive appearance. |
| `source` | text | Required | None. | e.g. `wikipedia`. | |
| `source_page_type` | enum {`season_page`, `player_page`} | Required | None. | | |
| `source_url` | text (https) | Required | None. | | |
| `source_player_ref` | text | Optional | None. | Source's own identifier (Wikipedia article title). | One of ref or name is required. |
| `source_player_name` | text | Optional | None. | Name as printed. | |
| `season_id` | text `YYYY-YY` | Required | None. | | |
| `competition_group` | enum {`league`, `fa_cup`, `league_cup`, `europe`, `other`, `non_league`, `total`} | Required | None. | `non_league` = competitions outside this dataset's competitive scope (e.g. the Football Alliance). | |
| `raw_competition_label` | text | Required | None. | Column heading as printed (e.g. "Rumbelows Cup"). | |
| `appearances` | integer | Optional | Value + status + precision (D-05). | On season pages using the "starts(sub)" format, = starts + substitute appearances. | |
| `starts` | integer | Optional | Value + status + precision. | Only where the source separates substitute appearances; else `not_tracked`. | |
| `substitute_appearances` | integer | Optional | Value + status + precision. | As above. | |
| `goals` | integer | Optional | Value + status + precision. | | |
| `yellow_cards` | integer | Optional | Value + status + precision. | Season-page "Discipline" column, total rows only; else `not_tracked`. | |
| `red_cards` | integer | Optional | Value + status + precision. | As above. | |
| `needs_review` | boolean | Required | None. | `true` when the row is not matched. | |


## Part 11 — Individual awards (datasets 33–36)

**Status:** Requested by the owner 2026-12-05 ("a table with individual awards … at domestic, European and international levels", including player of the match for every match). Proposed; decisions P-11-1 to P-11-6 below await owner approval. Model: `src/schema/individual_awards.py`. Build: `tools/awards/`.

Sources: MUFCInfo is primary where it has the award (Sir Matt Busby Player of the Year list from 1971-72; Ballon d'Or winners). Everything else comes from Wikipedia award lists (`/wiki/` pages only, CC BY-SA) and the Wikipedia article for each United final. Transfermarkt is not used. Credit MUFCInfo when the data is shared.

### 11-1 — `mufc_award_types.csv` (dataset 33, reference)

One row = one award that a United player or staff member can win. The catalogue also lists awards with no permitted source yet (`collection_status` = `not_collected`), so gaps are visible.

| Field | Type | Required | Value state | Rules | Notes |
|---|---|---|---|---|---|
| `award_id` | text `AW###` | Required | None. | Unique. | AW001–AW019 club, AW020–AW069 domestic, AW070–AW099 European, AW100+ international. |
| `award_name` | text | Required | None. | Current name. | |
| `former_names` | text | Optional | None. | Earlier names with their seasons. | |
| `awarding_body` | text | Required | None. | | |
| `award_level` | enum {`club`, `domestic`, `european`, `international`} | Required | None. | | |
| `award_category` | enum {`player_of_season`, `player_of_month`, `player_of_week`, `young_player`, `team_selection`, `top_scorer`, `top_assists`, `goalkeeper`, `goal_award`, `save_award`, `manager_award`, `match_award`, `tournament_award`, `hall_of_fame`, `lifetime_achievement`, `special`} | Required | None. | | |
| `recipient_type` | enum {`player`, `manager`, `group`, `any`} | Required | None. | | |
| `team_scope` | text team code | Required | None. | FK → `teams.csv` (`first_team`, `reserves`, `academy`, `women`). | |
| `award_period` | enum {`season`, `calendar_year`, `month`, `week`, `match`, `tournament`} | Required | None. | | |
| `first_awarded` | text `YYYY` or `YYYY-YY` / `YYYY-MM` | Optional | None. | Blank when unknown. | |
| `last_awarded` | text | Optional | None. | Blank = still awarded. | |
| `records_placings` | boolean | Required | None. | `true` when the source ranks runners-up. | |
| `primary_source` | text | Optional | None. | `mufcinfo`, `wikipedia` or `premierleague`. | |
| `source_pages` | text | Optional | None. | `;`-separated page titles. Required unless `not_collected`. | |
| `collection_status` | enum {`collected`, `partial`, `not_collected`} | Required | None. | `partial`/`not_collected` require `coverage_note`. | |
| `coverage_note` | text | Optional | None. | Why coverage is incomplete. | |

### 11-2 — `mufc_individual_awards.csv` (dataset 34)

One row = one award won, one ranked placing, one team-of-the-year selection, or one hall-of-fame induction by a United player or staff member. Club-level awards list every winner; external awards list only rows where the source's club column names Manchester United, except career awards (hall of fame, lifetime/merit/tribute) which list United people whenever inducted, with `while_at_club` saying whether they were still at the club.

| Field | Type | Required | Value state | Rules | Notes |
|---|---|---|---|---|---|
| `award_record_id` | text `AR#####` | Required | None. | Unique; reassigned on rebuild (sorted by season, award). | |
| `award_id` | text `AW###` | Required | None. | FK → dataset 33. | |
| `award_variant` | text | Optional | None. | Sub-award or name in use (e.g. "Best Goalkeeper", "Sharp Manchester United Player of the Year"). | |
| `season_id` | text `YYYY-YY` | Required | None. | Season the award belongs to. | |
| `season_id_status` | enum {`observed`, `calculated`} | Required | None. | `calculated` for calendar-year awards (season ending in that year, rule `AWARD_YEAR_TO_SEASON_ENDING_v1`) and month awards (August–December → season starting that year). | |
| `award_year` | text `YYYY` | Optional | None. | Calendar year as printed. | |
| `award_month` | text `YYYY-MM` | Optional | None. | Month awards only. | |
| `award_date` | date | Optional | None. | Match awards: the match date. | |
| `match_id` | text `M#####` | Optional | None. | FK → `mufc_matches.csv`. Set for match awards and for goal/save awards when the source dates the goal. | |
| `team_code` | text | Required | None. | FK → `teams.csv`. | |
| `recipient_type` | enum {`player`, `manager`, `group`} | Required | None. | `group` = a squad award (e.g. PFA Merit Award to the 1968 European Cup team). | |
| `canonical_player_id` | text `P#####` | Optional | None. | FK → dataset 1. Blank for women's and staff awards. | Women's players are not in `mufc_players.csv` yet. |
| `staff_id` | text `S#####` | Optional | None. | FK → `mufc_staff.csv`. Never both ids. | |
| `recipient_name` | text | Required | None. | As printed by the source. | |
| `recipient_link_method` | text | Optional | None. | `wiki_link`, `name`, `mufcinfo_player_page`, `mufcinfo_lineup`, `united_lineup_surname`, `not_in_players_table`, `group_award`, `curated_name` (premierleague.com rows, player id checked against the name), `unmatched`, `ambiguous`. | |
| `while_at_club` | enum {`true`, `false`, `unknown`} | Required | None. | Players: season within first/last United season. Staff: overlaps a tenure. | |
| `result` | enum {`winner`, `second`, `third`, `ranked`, `team_selection`, `inductee`, `special_award`} | Required | None. | `ranked` requires `placing_rank`. | |
| `placing_rank` | integer | Optional | None. | | |
| `position_in_award` | text | Optional | None. | Team selections: `goalkeeper`, `defender`, `midfielder`, `forward`. | |
| `stat_value` | number | Optional | Value + `stat_value_status` ∈ {`observed`, `not_applicable`}. | Goals, clean sheets, assists or points behind the award, as printed. | |
| `stat_unit` | text | Optional | None. | Required with a value. | |
| `club_text` | text | Optional | None. | Club cell as printed (shows shared or mid-season moves). | |
| `source` | text | Required | None. | `mufcinfo`, `wikipedia` or `premierleague`. | |
| `source_url` | text | Required | None. | | |
| `secondary_source` | text | Optional | None. | | |
| `secondary_source_url` | text | Optional | None. | | |
| `data_origin` | enum (§3) | Required | None. | | |
| `verification_status` | enum (§3) | Required | None. | `corroborated` when MUFCInfo and Wikipedia agree. | |
| `needs_review` | boolean | Required | None. | Requires `review_reason`. Required when a first-team player row has no player id. | |
| `review_reason` | text | Optional | None. | | |
| `notes` | text | Optional | None. | | |

### 11-3 — `mufc_player_of_the_match.csv` (dataset 35)

One row = one player-of-the-match award found for a United match, including awards that went to an opponent. Coverage is partial: no permitted source lists a player of the match for every match (see 11-4 and P-11-4).

| Field | Type | Required | Value state | Rules | Notes |
|---|---|---|---|---|---|
| `potm_record_id` | text `PM#####` | Required | None. | Unique. | |
| `match_id` | text `M#####` | Required | None. | FK → `mufc_matches.csv`. | |
| `match_date` | date | Required | None. | | |
| `season_id` | text | Required | None. | | |
| `competition_code` | text | Required | None. | | |
| `award_label` | text | Required | None. | As printed ("Man of the Match", "UEFA Man of the Match", "Fans' Man of the Match", "MOTM (MUFCInfo match note)"). | |
| `awarded_by` | text | Required | None. | `UEFA`, `fan vote` or `not stated`. | |
| `recipient_name` | text | Optional | None. | | |
| `recipient_club` | text | Optional | None. | | |
| `is_mufc_player` | enum {`true`, `false`, `unknown`} | Required | None. | | |
| `canonical_player_id` | text | Optional | None. | Only for United players in that match's line-up. | |
| `source` | text | Required | None. | | |
| `source_url` | text | Required | None. | | |
| `verification_status` | enum (§3) | Required | None. | | |
| `needs_review` | boolean | Required | None. | `true` for pre-1980 finals (may be retrospective picks) and for notes where the player was inferred. | |
| `review_reason` | text | Optional | None. | | |

### 11-4 — `mufc_award_coverage.csv` (dataset 36)

One row = one award and one season in which the award existed (from `first_awarded` to `last_awarded` or 2025-26). Says whether a United person won it, nobody from United won it, or it was not collected, so "no row in dataset 34" is never mistaken for "no award".

| Field | Type | Required | Value state | Rules | Notes |
|---|---|---|---|---|---|
| `award_id` | text | Required | None. | FK → dataset 33. Key with `season_id`. | |
| `season_id` | text | Required | None. | | |
| `coverage_status` | enum {`mufc_recipient`, `no_mufc_recipient`, `partial`, `not_collected`} | Required | None. | `mufc_recipient` ⇔ `mufc_records` ≥ 1. | |
| `mufc_records` | integer | Required | None. | Rows in dataset 34 for this award and season. | |
| `note` | text | Optional | None. | For player of the match: matches covered out of matches played. | |

### 11-5 — Validation and cross-dataset rules

1. Keys unique: `award_record_id`, `potm_record_id`, (`award_id`, `season_id`) in dataset 36.
2. FKs: `award_id` → 33; `canonical_player_id` → 1; `staff_id` → `mufc_staff.csv`; `match_id` → `mufc_matches.csv`.
3. Build check: per award, the count of United winners equals the source page's own "by club" total where it has one (checked 2026-12-05 for 24 awards; all equal).

### Decisions (Pass 11) — P-11-1 and P-11-2 OWNER-APPROVED 2026-12-05; others proposed

- **P-11-1** (OWNER-APPROVED 2026-12-05: "Only MUFC awards or International (such as FIFA) awards should count … No 'other' club awards should be counted nor tracked.") Scope: club and international awards won while at United, plus career honours (halls of fame, lifetime/merit/tribute awards) for anyone who played for or managed United, flagged with `while_at_club`. Awards won at other clubs are not included or tracked. "At United" for national-team tournament awards = played for United in the season containing the tournament.
- **P-11-2** (OWNER-APPROVED 2026-12-05) Calendar-year awards (Ballon d'Or to 2021, FIFA awards, halls of fame) take the season ending in that year (`calculated`).
- **P-11-3** Ranked placings (2nd, 3rd, finalist ranks) are kept where the source ranks them.
- **P-11-4** Player of the match for every match: no permitted source has it. Filled from Wikipedia final articles (48 of 83 finals) and MUFCInfo match notes that say "MOTM" (34 matches). Owner agreed 2026-12-05 to allow manutd.com and premierleague.com, and the network was opened 2026-12-06. manutd.com answers automated requests with a Cloudflare "Attention Required" check, so it is not used (anti-bot checks are not bypassed). premierleague.com carries Manchester United club articles from 2025 onward; their titles and summaries (the bodies are drawn by script) name the club's fan-vote Player of the Match, Player and Goal of the Month and Goal of the Season, men's and women's. These are transcribed in `tools/awards/premierleague_curated.csv`, one row per article with its URL and publication date (from the site map). Seasons before 2025 remain uncollected for these club awards.
- **P-11-5** Women's, academy and reserve awards are included with blank `canonical_player_id` where the person is not in `mufc_players.csv`.
- **P-11-6** FIFA World Cup, European Championship and Club World Cup awards are collected for players who played for United that season: official awards, the World Cup fans' Dream Team, and (flagged) the 1966 France Football/L'Équipe Golden Ball pick. Media all-star teams are not collected.
- **P-11-7** Premier League Player of the Matchweek (AW060) is an official award from 2025-26 (it replaced the catalogue's earlier 'no official weekly award' entry). Winners come from the premierleague.com list for each season; a United winner is linked to the club's Nth league match of the season for matchweek N (checked against each article's publication date). New catalogue entries: AW011 club Goal of the Month, AW012 Women Player of the Month, AW013 Women Goal of the Month, AW014 Women Goal of the Season, AW015 Women Player of the Match (fan vote), AW061 Premier League Under-18 Player of the Season, AW062 WSL Goal of the Month. In `mufc_award_coverage.csv`, the current season (2026-27) is listed only for awards already won by a United player, as `partial` with note 'season in progress'; club awards with no known first edition list only the seasons that have a record.
- **P-11-8** OWNER-APPROVED 2026-12-06: hall-of-fame and lifetime honours given to former United players are kept, with `while_at_club` = `false` so they can be filtered out.

## Part 12 — Player movements and wages (datasets 37 and 39)

**Status:** Requested by the owner 2026-12-05 ("the way players are acquired is important … academy, bought from another club and at what price, their wages per week, free transfer, temporary loaned player"). Assists, asked for in the same message, are Part 13 (PR 11); dataset 38 is not used. Decisions P-12-1 to P-12-6 OWNER-APPROVED 2026-12-06. Model: `src/schema/transfers.py`. Build: `tools/transfers/`.

Sources: MUFCInfo is primary. Each MUFCInfo player page has a "Signing Info" line and a "Farewell" line (free text) that the build parses into movement rows. Wikipedia is secondary: the In/Out/Loan in/Loan out tables of the season articles (1984-85 onward) and the "Senior career" rows of player infoboxes (loans and wartime guest spells away from United). Wikipedia never overwrites a MUFCInfo value; it fills a fee MUFCInfo leaves blank, adds movements MUFCInfo does not record (loans out, youth players who never played), and is noted when it differs. Transfermarkt is not used. All money is GBP nominal, no inflation adjustment.

### 12-1 — `mufc_player_transfers.csv` (dataset 37)

One row = one movement of one player into, out of, or within (professional contract) the club. Players with two spells have rows for each spell. Loans out are one row with `loan_end_date`; loans in are two rows (arrival and `loan_in_ended`), as MUFCInfo writes them.

| Field | Type | Required | Value state | Rules | Notes |
|---|---|---|---|---|---|
| `transfer_id` | text `TR#####` | Required | None. | Unique; reassigned on rebuild (sorted by player, date). | |
| `canonical_player_id` | text `P#####` | Optional | None. | FK → dataset 1. Blank only when `player_link_status` is `not_in_players_table` or `ambiguous`. | Youth and reserve players who never played for the first team are kept without an id. |
| `player_name` | text | Required | None. | Players table name when linked, else as printed. | |
| `player_link_status` | enum {`mufcinfo_player_page`, `wikipedia_name`, `wikipedia_initial_surname`, `wikipedia_article`, `not_in_players_table`, `ambiguous`} | Required | None. | `mufcinfo_player_page` for MUFCInfo rows only. | How the row was tied to a player. |
| `spell_number` | integer | Optional | None. | MUFCInfo rows: 1 for the first spell, 2 for the second. | |
| `direction` | enum {`in`, `out`, `contract`} | Required | None. | `contract` only for `signed_professional`. | |
| `movement_type` | enum {`academy_trainee`, `signed_professional`, `permanent_transfer`, `free_transfer`, `loan_in`, `loan_in_ended`, `loan_made_permanent`, `loan_out`, `wartime_guest`, `re_signed`, `returned_from_retirement`, `non_contract`, `released`, `contract_expired`, `contract_cancelled`, `retired`, `died`, `suspended`, `joined_armed_forces`, `unknown`} | Required | None. | Must fit `direction`. | `free_transfer` in = signed as a free agent / out of contract. `academy_trainee` = joined as a trainee/apprentice. |
| `movement_date` | text `YYYY-MM-DD`, `YYYY-MM` or `YYYY` | Optional | Date + `movement_date_precision` ∈ {`day`, `month`, `year`, `unknown`}. | Blank when precision is `unknown`. | |
| `season_id` | text `YYYY-YY` | Optional | None. | Season the date falls in (July–June). | |
| `counterparty_club` | text | Optional | None. | Other club as printed. Blank for academy, release and retirement rows. | |
| `counterparty_opponent_id` | text `OPP####` | Optional | None. | FK → `mufc_opponents.csv` (PR 8) when the club has played United. | |
| `loan_end_date` | text | Optional | None. | Loans only. | |
| `fee_gbp` | integer | Optional | Value + `fee_status` ∈ {`reported`, `free`, `undisclosed`, `swap`, `not_recorded`, `not_applicable`, `reported_non_gbp`}. | Whole pounds. Required for `reported`; 0 for `free`; blank otherwise. | `not_recorded` = MUFCInfo prints "£" with no amount (common before 1960). |
| `fee_status` | enum | Required | None. | See `fee_gbp`. | |
| `add_ons_gbp` | integer | Optional | None. | Add-ons or appearance clauses when the source gives an amount. | |
| `fee_note` | text | Optional | None. | Swap players, "rising to", joint deals, as printed. | |
| `fee_source` | enum {`mufcinfo`, `wikipedia`} | Optional | None. | Required when `fee_gbp` is set. | |
| `source` | enum {`mufcinfo`, `wikipedia`} | Required | None. | Where the row came from. | |
| `source_url` | text | Required | None. | | |
| `source_text` | text | Optional | None. | The source text the row was read from. | |
| `secondary_source` | enum | Optional | None. | Set when Wikipedia also has the movement. | |
| `secondary_source_url` | text | Optional | None. | | |
| `secondary_fee_text` | text | Optional | None. | Wikipedia's fee cell as printed. | |
| `corroboration_status` | enum {`primary_only`, `secondary_only`, `corroborated`, `conflict`, `filled_from_secondary`} | Required | None. | `conflict` keeps MUFCInfo's fee (fees within 10% count as corroborated). | |
| `needs_review` | boolean | Required | None. | | |
| `review_note` | text | Optional | None. | Required when `needs_review` is true. | |

### 12-2 — `mufc_player_wages.csv` (dataset 39)

One row = one weekly wage paid by United to a player, as published. Only figures a permitted source states are kept; nothing is estimated.

| Field | Type | Required | Value state | Rules | Notes |
|---|---|---|---|---|---|
| `wage_record_id` | text `WG####` | Required | None. | Unique. | |
| `canonical_player_id` | text `P#####` | Required | None. | FK → dataset 1. | |
| `player_name` | text | Required | None. | | |
| `wage_gbp_per_week` | integer | Required | None. | Basic weekly wage, GBP nominal. | |
| `wage_context` | text | Required | None. | e.g. `signing`, `contract_extension`, `loan_signing`, `professional_contract`. | |
| `amount_status` | enum {`reported`, `reported_circa`, `reported_by_player`} | Required | None. | | |
| `effective_date` | text | Optional | Date + `effective_date_precision`. | | |
| `season_id` | text | Optional | None. | | |
| `source` | enum | Required | None. | | |
| `source_url` | text | Required | None. | | |
| `source_quote` | text | Required | None. | | |

### Decisions (Part 12) — OWNER-APPROVED 2026-12-06

- **P-12-1** Movements get their own table (not the squad table), one row per movement, so two spells, loans out and back, and fees fit.
- **P-12-2** MUFCInfo "£" with no amount is `not_recorded`, not zero. Wikipedia fills it where it has a figure (`filled_from_secondary`).
- **P-12-3** Youth players who left without a first-team game are kept with a blank player id (`not_in_players_table`), for academy-pathway analysis.
- **P-12-4** Assists are not in this part: see Part 13 (PR 11), which supersedes the assist table first proposed here.
- **P-12-5** Wages: only figures stated in a permitted source are kept; no estimates.
- **P-12-6** Wartime guest spells (1915–19, 1939–46) from Wikipedia infoboxes are kept as `wartime_guest`.

## Part 13 — Goal assists (datasets 40–42; owner request 2026-12-06)

`mufc_goal_assists.csv` (one row per United goal whose assist, or lack of one, a source states), `mufc_assist_coverage.csv` (per season) and `mufc_assist_totals_reported.csv` (totals as a source states them). Column meanings, sourcing rules and status values are in `tools/assists/GOAL_ASSISTS.md`. Season and career `assists` in datasets 3 and later stay `not_tracked`: the goal-level table is partial and must not be summed into totals. A goal with no row has an unknown assist, never zero. Since 2026-12-09 the 2017-18 Premier League rows also come from the Wyscout public event data set (CC BY 4.0, `source_types` = `wyscout_event_data`; owner-approved); `tools/assists/GOAL_ASSISTS.md` gives the credit and cross-check. The written assist definition (owner-approved 2026-12-09, following Opta's Goal Assist definition: no assist after a save, block or woodwork rebound; none for own goals, direct free kicks, direct corners or penalties; one per goal, no second assists) and the `video_review` source type (`evidence_status` = `observed`, observer credited, footage reference and time only) are in `tools/assists/GOAL_ASSISTS.md`.

## Part 14 — Research release packages and extracts (owner approval 2026-12-06)

The owner approved a research release on 2026-12-06: themed packages in CSV, Parquet and SQLite, a match modelling table and network edge lists, CC BY 4.0, `CITATION.cff` and a datasheet. `tools/release/build_release.py` builds `release/` from `data/published/` and `data/review/`; it adds no new source data. Package membership and primary keys are in `tools/release/packages.py`, and `release/TABLES.md` and `release/manifest.csv` list every table with its row count. Package CSVs are byte-identical copies of the published files, so Parts 1 to 13 define their columns. Parquet and SQLite types are inferred per column: identifiers, codes and URLs stay text; `true`/`false` become booleans (SQLite 0/1); whole numbers become integers; a column becomes a date only if every value is a full ISO date. Blank values become nulls, and each `_status` column still says why a value is blank.

### 14-1 — `research/match_model` (one row per match; key `match_id`)

All 6,637 matches, so filter on `counts_as_competitive`. Features use only facts fixed before kick-off or results from strictly earlier dates. Form, season, head-to-head and manager records count official matches only (`counts_as_competitive` = true and a result recorded); rest days and player experience count every played match. A match on a date shared with another match does not see that match.

| Column | Meaning |
|---|---|
| `match_id`, `match_date`, `match_date_granularity`, `season_id`, `match_category`, `counts_as_competitive`, `match_status`, `competition_code`, `raw_round_name`, `club_name_at_time`, `venue_type`, `ground_name`, `opponent_id`, `ownership_period_id` | As in `mufc_matches` |
| `year`, `month`, `day_of_week` | From `match_date`; month and ISO weekday (1 = Monday) blank when only the year is known |
| `competition_category`, `competition_scope` | From `competitions` |
| `opponent_country`, `opponent_team_level` | From `mufc_opponents` |
| `ownership_era`, `ownership_structure` | From `mufc_ownership_periods` |
| `manager_staff_id`, `manager_role_code`, `manager_link_basis` | The person with `in_charge_of_team` = true in `mufc_match_staff` |
| `manager_prior_matches` | Matches of any category this person had been in charge of before this date |
| `manager_prior_official_matches`, `manager_prior_official_ppg` | His earlier official matches and points per game (3 for a win, 1 for a draw, whatever the era's rules) |
| `days_since_last_match`, `days_since_last_official_match` | Days since the previous played match, and the previous official one |
| `season_prior_official_matches`, `season_prior_official_ppg`, `season_prior_goal_difference` | Official record so far in this season, all competitions |
| `form5_*`, `form10_*` | Over the last 5 and 10 official matches: `matches`, `wins`, `draws`, `losses`, `ppg`, `goals_for_avg`, `goals_against_avg` |
| `h2h_prior_official_matches`, `h2h_prior_wins`, `h2h_prior_draws`, `h2h_prior_losses`, `h2h_last_result`, `h2h_days_since_last_meeting` | Earlier official meetings with the same `opponent_id` |
| `lineup_available` | Whether the starting XI is recorded |
| `starters_listed`, `starters_with_birth_date`, `starters_mean_age_years` | Size of the recorded XI, how many have a full birth date, and their mean age on the day |
| `starters_mean_prior_appearances`, `starters_total_prior_appearances`, `starters_debutants`, `starters_total_prior_goals` | Earlier recorded appearances and goals of the starters; a debutant has none |
| `captain_player_id`, `captain_status` | Observed captain, from `mufc_match_captains` (104 matches) |
| `season_captain_in_xi_player_id` | The season's club captain when he started; a proxy, since captain lists can reflect mid-season changes |
| `target_result`, `target_points_3pt`, `target_mufc_goals`, `target_opponent_goals`, `target_goal_difference`, `target_decided_by` | Outcomes. Never use as features. In shootout matches `target_result` normally records the score after extra time (24 of 26 are draws) |

Substitutes are left out of the line-up features because who came on is decided during the match.

### 14-2 — Network extracts

| Table | Key | Columns |
|---|---|---|
| `research/player_coappearance_edges` | `player_id_a`, `player_id_b` (a < b) | `matches_together`, `official_matches_together`, `both_started`, `seasons_together`, `first_match_date`, `last_match_date`. Two players are linked when both appear in a match's line-up rows (starters and used substitutes) |
| `research/player_manager_edges` | `canonical_player_id`, `staff_id` | `appearances`, `official_appearances`, `starts`, `goals`, `first_match_date`, `last_match_date` under that person in charge |
| `research/player_nodes` | `canonical_player_id` | Identity, `player_scope` when present, position, nationality, birth date, first and last season, academy flag, `match_appearances_in_line_ups` |
| `research/manager_nodes` | `staff_id` | Name, `canonical_player_id` if he also played, `matches_in_charge`, first and last match dates |

Wartime matches have no line-ups, so they add no edges.

## Part 15 — Shares, market value and dividends (datasets 43–50; owner request 2026-12-06)

Requested by the owner on 2026-12-06: share price, shares outstanding and market value, for debt-to-equity analysis and for correlation with ownership and results, plus dividends including those the owners took while the club was private. Built by `tools/stock/build.py` from figures transcribed in `tools/stock/curated.py`; column meanings, rules and gaps are in `tools/stock/README_STOCK.md` (copied to `data/published/README_STOCK.md`). All eight tables are in the `ownership_finance` release package.

| # | Table | One row is | Key |
|---|---|---|---|
| 43 | `mufc_share_listings.csv` | a listing era: LSE 1991–2005, unlisted 2005–2012, NYSE (MANU) from 2012 | `listing_id` |
| 44 | `mufc_share_capital.csv` | one share class on one date, with votes per share and equity and voting percentages | `share_capital_id` |
| 45 | `mufc_share_prices.csv` | one sourced price (year end, year high or low, offer, tender, last sale) | `price_obs_id` |
| 46 | `mufc_market_value.csv` | one market value: price x shares (`calculated`) or a value a source states | `market_value_id` |
| 47 | `mufc_dividends.csv` | one LSE-era dividend, or one fiscal year's dividends in the private and NYSE eras | `dividend_id` |
| 48 | `mufc_share_transactions.csv` | one share issue, split, offer, sale, tender or subscription | `share_txn_id` |
| 49 | `mufc_owner_payouts.csv` | one payment between the club and its owners (dividend, fee, loan, bond interest, owners' share-sale proceeds) | `payout_id` |
| 50 | `mufc_fiscal_year_equity.csv` | one fiscal year: shares, Class B voting share, year-end price and market value, debt, dividends | `fiscal_year_id` |

Rules: money in pounds, nominal (owner rule). Dollar figures keep the dollar original beside the pounds value, converted at that day's FRED DEXUSUK rate, with `fx_usd_per_gbp` and `fx_source` on the row. LSE prices and dividends are as printed; `split_factor` and the `_split_adjusted` columns put them on the post-1997 share basis. NYSE market value prices both classes at the Class A price. Daily prices are not published because commercial price feeds forbid redistribution (Tiingo and Twelve Data confirmed in December 2026 that a public file needs a paid licence); `tools/stock/fetch_daily.py` builds a daily series with match-day flags on the user's own machine, with the user's own free Tiingo or Twelve Data key or a downloaded CSV (output in the git-ignored `data/local/`). `owner_id` values are from `mufc_owners.csv`; `fiscal_year_id` joins `mufc_club_finances.csv` and, through `period_end_date`, the season the year ends.
