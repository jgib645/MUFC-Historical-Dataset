## Part 8 — club history: identities, grounds, seasons and events (owner addition 2026-12-04; extends SPEC §2.6 and §4.1)

**Status:** PROPOSAL drafted 2026-12-04 at the owner's direction ("Yes, please build that", in reply to the gaps review recommending club history tables). Not yet merged into `docs/DATA_DICTIONARY.md`. Proposals P-8-1 to P-8-12 await owner decision. No data has been collected; population is gated on Stage 2+ source reconnaissance (U-5 pattern). Conventions per Part 1: identifiers (§1), value states (§2, D-03, D-05), provenance (§3). Every example below is illustrative, not a sourced record.

**Scope split with Part 7.** Part 7 (`part7_matches_staff_ownership.md`) owns matches (dataset 16), staff and tenures (17–20), owners, stakes and finance (21–24) and `teams.csv` (25), plus the opponents/clubs reference table (its U-46). Part 8 owns the club's own identity over time, its grounds, a season dimension and a club-level events timeline. Datasets 26–30. ID prefixes already taken and avoided here: `P`, `N`, `O`, `M`, `S`, `T`, `OW`, `OS`, `FE`.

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

**`ground_names` (child of dataset 27, published as `ground_names.csv`):** one row = one name a ground carried in one period. Key `(ground_code, start_date)`. Fields: `ground_name`, `start_date`, `end_date`, each date with its status. Lets a match in any year show the name used then.

**`ground_capacities` (child of dataset 27, published as `ground_capacities.csv`):** one row = one documented capacity figure in force from a date. Key `(ground_code, effective_date)`. Fields: `capacity` (integer, value + status + precision per D-05, since early figures are often estimates), `capacity_basis` enum {`official`, `licensed`, `estimated`, `other`}. Record attendances are not stored here: they are derived from `mufc_matches.csv` (P-8-10).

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

- **P-8-1 Club identity table.** *Recommend:* one row per name or organizational identity with half-open dates. *Alternative:* a single `club_name` column on seasons; rejected, because a change can fall mid-season and the predecessor chain is lost.
- **P-8-2 Grounds as a reference table, with names and capacities as child tables.** *Recommend* as above. *Alternative:* one row per ground name; rejected, because the same pitch would appear as several grounds.
- **P-8-3 Home-ground periods separate from grounds.** *Recommend:* dataset 28 with `primary`, `temporary`, `occasional`. *Alternative:* `opened`/`closed` dates on grounds alone; rejected, because the club shared grounds it did not own.
- **P-8-4 Grounds scope.** *Recommend:* every ground the club used as home, plus neutral venues of finals and replays when matches need them. Other clubs' grounds wait for Part 7's clubs table.
- **P-8-5 Ground reference on matches.** *Recommend:* add `ground_code` to `mufc_matches.csv` (Part 7) alongside the raw `ground_name`.
- **P-8-6 Season dimension.** *Recommend:* dataset 30 as the single list of in-scope seasons, with `season_type` and `league_tier`. League results stay in dataset 14.
- **P-8-7 Event categories (provisional).** `founding`, `name_change`, `organizational_change`, `ground_move`, `ground_development`, `disaster`, `promotion`, `relegation`, `competition_entry`, `competition_withdrawal`, `wartime_suspension`, `ownership_change`, `manager_change`, `financial_crisis`, `club_record`, `first_or_last`, `other`.
- **P-8-8 Selectivity.** *Recommend:* an event row only when the change is historically significant on its own; routine appointments and transfers stay as tenure or player rows. This keeps the timeline from becoming a general web-research project (SPEC §2.6 closing paragraph).
- **P-8-9 Player-event bridge and note link.** *Recommend* the bridge (8-6) plus `linked_event_id` on dataset 9.
- **P-8-10 Club records are derived, not stored.** *Recommend:* record wins, defeats and attendances are calculated from `mufc_matches.csv` when it is populated, as a derived `mufc_club_records.csv` with a rule id. No hand-entered records.
- **P-8-11 Numbering.** Datasets 26 (identities), 27 (grounds, with `ground_names.csv` and `ground_capacities.csv`), 28 (home grounds), 29 (events, with the player bridge), 30 (seasons).
- **P-8-12 Source crediting.** *Recommend:* MUFCInfo is credited in the README, in `sources.csv` registry metadata and on every published release, as the condition of the owner's permission.

### Unresolved questions (Part 8)

- **U-51.** The founding date and the precise status of the early works team (Newton Heath LYR) are disputed in the literature; Stage 2 reconnaissance decides which sources are compared. No decision now.
- **U-52.** Whether the women's team history (disbanded and refounded) gets its own identity rows or only `team_code` rows in Part 7. No decision now.
- **U-53.** Whether to include non-competitive milestones (tours, testimonials, notable friendlies) as events; recommended out of scope unless the owner asks.
