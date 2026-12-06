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
