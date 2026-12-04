# EXECUTION PLAN — Historical Manchester United Player Dataset

**Document type:** Agent Execution and Project Control Plan

**Project specification:** `SPEC.md`

**Status:** Requirements baseline — club captaincy integrated

**Primary objective:** Build the historical Manchester United player dataset, including club captaincy, through small, verifiable, sequential stages.

---

## 1. Purpose

This document governs how the coding agent executes the project defined in `SPEC.md`.

`SPEC.md` defines the dataset's objectives, scope, data domains—including Club Captaincy—source strategy, statistical rules, and publication requirements.

This document defines the implementation sequence, permitted work, stage deliverables, acceptance criteria, and rules for proceeding.

The objective is to prevent an AI coding agent from attempting the entire project in one operation.

**The agent must complete one authorized stage at a time. It must not automatically begin the next stage when the current stage finishes.**

## 2. Controlling Documents

The following documents govern the project:

1. `SPEC.md` — authoritative project requirements.
2. `EXECUTION_PLAN.md` — execution sequence and stage controls.
3. `DATA_DICTIONARY.md` — field definitions, data types, statistical meanings, and missing-value conventions.
4. `PROJECT_STATE.md` — current stage, completion status, outputs, validation results, and unresolved issues.
5. `AGENTS.md` — short standing instructions loaded by the agent harness; it summarizes §3 and §4 below. If it ever disagrees with this plan, this plan controls.

File locations are listed in `AGENTS.md`. `docs/INDEX.md` maps every section of `SPEC.md` and this plan to line ranges so that a task can read only what it needs.

The data dictionary and project state may be created during early stages if they do not already exist.

If a requirement in the execution plan appears to conflict with `SPEC.md`, stop and report the conflict. Do not silently choose one interpretation.

The project specification takes precedence over implementation convenience.

## 3. Mandatory Agent Operating Rules

These rules apply to every stage.

### Rule 1: One stage at a time

Work only on the explicitly authorized stage.

Do not begin downstream tasks, even if they appear straightforward or could be completed using the same code.

### Rule 2: Inspect before changing

Before modifying existing files, inspect the relevant project structure, code, configuration, and data.

Do not assume the project directory is empty.

Do not overwrite existing work without identifying the affected files and establishing that the change is necessary.

### Rule 3: Define the boundaries

Before implementation, identify:

- The authorized objective.
- Relevant inputs.
- Expected outputs.
- Files permitted to change.
- Acceptance criteria.
- Dependencies.
- Known uncertainties.

If a required decision is missing, record it and ask for clarification when it affects correctness or scope.

### Rule 4: Preserve existing work

Do not delete, replace, or restructure unrelated files.

Do not perform broad refactoring merely because a different architecture is preferred.

If a destructive or large-scale change appears necessary, explain why and obtain approval before proceeding.

### Rule 5: No silent scope expansion

Do not add extra features, sources, metrics, dependencies, or project stages without authorization.

Optional improvements may be proposed in the stage report, but they must not be implemented unless they are within the approved scope.

### Rule 6: Do not fabricate data

Never invent player identities, source records, statistics, honors, historical events, URLs, or validation results.

If evidence is unavailable or conflicting, record the limitation.

### Rule 7: Respect source access restrictions

- Use only permitted collection methods.
- Do not bypass CAPTCHAs, authentication, paywalls, access controls, or anti-bot protections.
- If a source blocks access, stop collecting from that source, record the failure, and report the alternatives.
- Web research tools (for example a Firecrawl MCP server, if configured) may be used when page extraction or source discovery materially helps the current stage. Use them only within the approved source strategy; they do not expand the stage's scope or the approved source list.
- Prefer authoritative sources. Preserve source URLs, retrieval dates where available, and raw evidence separately from normalized or reconciled data.
- Cross-check important statistics and historical claims. Record conflicting evidence for review rather than silently choosing a value.
- If a tool is unavailable or a source cannot be accessed, report the limitation and use another permitted method where appropriate.
- Never claim a source was retrieved unless the retrieval actually succeeded.

### Rule 8: Test before claiming success

Report only tests that were actually executed.

Distinguish between:

- Tests passed.
- Tests failed.
- Tests not run.
- Tests blocked by missing inputs or dependencies.

Do not report a stage as complete merely because the code has been written.

### Rule 9: Stop at the stage boundary

After producing the required deliverables and running the required checks:

1. Update `PROJECT_STATE.md`.
2. Produce the stage completion report.
3. List unresolved issues and recommended next actions.
4. Stop.

Do not begin the next stage until the user explicitly authorizes it.

### Rule 10: Keep work auditable

Prefer small, focused changes that can be reviewed and tested.

Record significant implementation decisions and their rationale.

Do not hide failures by suppressing errors, weakening validation, or silently skipping problematic records.

---

## 4. Stage Execution Protocol

Every stage must follow the same basic workflow.

1. Read `AGENTS.md` and `PROJECT_STATE.md` (if present).
2. Read **only** this plan's section for the authorized stage, plus the `SPEC.md` sections that stage lists under **Spec sections to read**. Do not read either document in full; use `docs/INDEX.md` to find line ranges.
3. Confirm that the stage is authorized and its prerequisites are satisfied.
4. Inspect relevant existing files and data.
5. State the intended changes and outputs.
6. Implement only the authorized work.
7. Run the stage's required tests and validation.
8. Record the results and any unresolved issues.
9. Update `PROJECT_STATE.md`.
10. Produce a completion report and stop.

If a stage needs a Spec section it did not list, read that section and note it in the completion report.

If a prerequisite is missing, a requirement is ambiguous, or a material failure occurs, do not proceed as if the stage passed.

A stage may be marked `BLOCKED`, `FAILED`, or `NEEDS_REVIEW` rather than forcing completion.

## 5. Project Stage Sequence

The project is divided into the following stages.

| Stage | Name | Primary deliverable |
|---|---|---|
| 0 | Project Inventory and Readiness | Repository inventory and initial project state |
| 1 | Schema and Data Dictionary | Approved logical schema and field definitions |
| 2 | Source Reconnaissance | Source capability and coverage report |
| 3 | Canonical Player Inventory | Initial MUFC player universe |
| 4 | Identity Resolution | Canonical player identity mapping |
| 5 | Representative End-to-End Pilot | Validated small-scale working pipeline |
| 6 | Transfermarkt Adapter | Transfermarkt extraction component |
| 7 | StretfordEnd Adapter | StretfordEnd extraction component |
| 8 | MUFCInfo Adapter | MUFCInfo extraction component |
| 9 | Reconciliation and Normalization | Integrated, normalized source records |
| 10 | Playing-Time and Performance Aggregation | Validated MUFC statistical datasets, including captaincy-match aggregation where supported |
| 11 | Titles, Finals, and Honors | Validated MUFC titles and final records |
| 12 | International Career | Complete senior international career datasets |
| 13 | Academy Classification | Evidence-backed academy status |
| 14 | Historical Notes | Verified notable events and notes |
| 15 | Quality Assurance and Historical Validation | Quality report and resolved or documented issues |
| 16 | Publication Preparation | Documented release-ready datasets |
| 17 | Final Release Review | Approved release package |

The stages are a default sequence, not a requirement to implement unavailable functionality. Adjustments may be proposed when source reconnaissance reveals necessary changes, but changes to the sequence must be documented and approved.

---

## 6. Stage Specifications

### Stage 0 — Project Inventory and Readiness

**Objective:** Understand the current repository and establish the initial project state without starting implementation.

**Spec sections to read:** §1, §5.4, §2.3 ("Existing Seasonal Titles Dataset"), §2.7 (intro and definitions).

#### Authorized work

- Inspect the project directory and relevant subdirectories.
- Identify existing source code, configuration, documentation, datasets, and scripts.
- Locate the existing seasonal titles dataset.
- Identify existing player datasets or historical research files.
- Identify available development tools and dependencies.
- Check whether `SPEC.md`, this plan, the data dictionary, or project state already exists.
- Identify potential file conflicts, missing prerequisites, and relevant existing work.
- Recommend a suitable project directory structure.
- Inspect whether the current project contains any captaincy-related schema fields, models, tables, source adapters, historical records, match-level captain identifiers, tests, logs, documentation, or assumptions equating wearing the armband with season-level recognized captaincy.
- Classify existing captaincy-related work using `REUSE`, `ADAPT`, `REPLACE`, or `UNASSESSED`.
- Identify stray, temporary, or duplicate files (for example debugging scripts) and recommend, but do not perform, cleanup.
- Report whether version control is in place. If not, recommend initializing it with a baseline snapshot of the current state; do this only with user approval.

#### Restrictions

- Do not scrape websites.
- Do not create a full scraper.
- Do not implement the complete schema.
- Do not modify or delete existing datasets.
- Do not move, rename, or delete any file; recommend instead.
- Do not start building the player universe.
- Do not install new dependencies unless explicitly authorized.

#### Deliverables

- `PROJECT_INVENTORY.md`
- Initial `PROJECT_STATE.md`, if not already present.
- A concise readiness report.
- Recommended next actions.

#### Acceptance criteria

- Existing files and datasets relevant to the project are identified.
- The seasonal titles dataset is located or explicitly reported as missing.
- Existing work that must be preserved is documented.
- Potential blockers are identified.
- No unapproved destructive changes have occurred.

**Stop condition:** Report the inventory and wait for approval to begin Stage 1.

### Stage 1 — Schema and Data Dictionary

**Objective:** Translate `SPEC.md` into a precise, implementable data model.

**Spec sections to read:** §2 (all domains), §3, §4, §6.5, §7, §8. This is most of the spec, so work in parts (see the note under this stage).

#### Authorized work

- Define logical entities and their relationships.
- Define primary and foreign keys.
- Define the intended row grain for each dataset.
- Define required and optional fields.
- Define types, units, enumerations, and validation rules.
- Specify the distinction between zero, unknown, not tracked, not applicable, calculated, and disputed values.
- Define provenance requirements.
- Define academy classification policy options and identify decisions requiring user approval.
- Define how source-specific values map to normalized fields.
- Identify fields that require additional source reconnaissance before implementation.
- Add Club Captaincy as a required domain.
- Define canonical player and season identifiers for captaincy records.
- Define three independent seasonal role fields — `seasonal_captain`, `seasonal_co_captain`, and `seasonal_vice_captain` — each as Yes/No/Unknown, per `SPEC.md` §2.7.
- Retain appointment dates (`captaincy_start_date`, `captaincy_end_date`) where available.
- Define verified `matches_as_acting_captain` and its evidence coverage/completeness status.
- Preserve distinctions among seasonal (including co-)captain, vice-captain, and match-level acting captain.
- Define zero, unknown, partial, and not-tracked semantics.
- Add `mufc_seasonal_captaincy.csv` to the schema and data dictionary.
- Define source provenance and notes for ambiguous or disputed captaincy claims.

#### Deliverables

- `DATA_DICTIONARY.md`
- Logical schema documentation.
- Proposed table relationships.
- List of unresolved schema decisions.

#### Working in parts

Stage 1 is large. Author the data dictionary in passes, one group per authorization, reading only that group's Spec sections each time:

1. Shared conventions: identity (§3), missing-value semantics (§7), provenance (§6.5), dataset grain (§4).
2. MUFC club domains: playing time, performance, titles (§2.1–§2.3).
3. International career, academy, historical notes (§2.4–§2.6).
4. Club captaincy (§2.7), including `mufc_seasonal_captaincy.csv`.
5. Club competition progress (owner addition, 2026-11-13): `mufc_competition_progress.csv`, a club-level dataset (see `DATA_DICTIONARY.md` Part 5).
6. Club squad membership (owner addition, 2026-11-13): `mufc_squad_membership.csv`, a club-level dataset (see `DATA_DICTIONARY.md` Part 6).

Each pass appends to `DATA_DICTIONARY.md` and stops for review.

#### Part 1B — Schema implementation (separate authorization)

Only after the data dictionary is approved: implement the typed record models (Pydantic or equivalent, per `SPEC.md` §11.1) in `src/schema/`, with unit tests, a dependency manifest with pinned versions, and a single canonical schema module (retire or archive any competing drafts with approval). Acceptance: the models match the approved dictionary field for field; zero, unknown, not-tracked, not-applicable, calculated, and disputed values are distinguishable in code; every test is executed and reported.

#### Acceptance criteria

- Every required published dataset has a documented purpose and row grain.
- Required fields and key relationships are defined.
- Missing-value semantics are explicit.
- Derived values can be distinguished from source observations.
- International and MUFC club records cannot be accidentally conflated.
- Academy classification rules are explicit or clearly identified as awaiting approval.

**Stop condition:** Present the schema for review. Do not begin source extraction.

### Stage 2 — Source Reconnaissance

**Objective:** Determine what Transfermarkt, StretfordEnd, and MUFCInfo can realistically contribute.

**Spec sections to read:** §5 (all), §6.1, §2.7 ("Captaincy Sources and Provenance").

#### Authorized work

- Inspect permitted pages, documentation, and available structured data.
- Investigate source-specific player identifiers and navigation.
- Examine representative players from different historical eras.
- Record available fields, coverage, definitions, and limitations.
- Determine whether relevant data is accessible through permitted methods.
- Examine likely pagination, page structures, and data formats.
- Assess source reliability by metric and era.
- Identify existing project data that can be reused.
- Evaluate sources for seasonal captain appointments (`seasonal_captain`), documented co-captaincy (`seasonal_co_captain`), vice-captaincy (`seasonal_vice_captain`), mid-season role transitions, match-level acting captaincy, and historical coverage gaps.
- Assess Transfermarkt, StretfordEnd.co.uk, MUFCInfo.com, and other credible sources where necessary.
  - **MUFCInfo.com** — registered candidate source by owner ruling 2026-10-27 (documentation only; not reviewed or approved for scraping). Reconnaissance checklist:
    a) Terms of use and robots.txt review (gate for any fetching);
    b) Coverage: earliest season, competitions, and which fields it offers (appearances, goals, debuts, honors, captaincy, international data);
    c) How it identifies players (ID/URL pattern) for `player_source_identities.csv` (P-1b-2, optional dataset, U-5);
    d) Overlap and likely conflicts with Transfermarkt and StretfordEnd.co.uk.
- Separate evidence for season-level appointment from evidence for match-level captaincy; do not assume one implies the other.

#### Restrictions

- No full-scale scraping.
- No broad automated collection of the player population.
- No anti-bot circumvention.
- No assumption that every source supports every field.

#### Deliverables

- `SOURCE_RECONNAISSANCE.md`
- Representative source samples, where permitted.
- Source capability matrix.
- Known access restrictions and data gaps.
- Recommended extraction strategy.

#### Acceptance criteria

- Each required source has been assessed.
- Historical coverage and limitations are documented.
- The seasonal titles dataset has been assessed.
- Collection feasibility is established.
- Major ambiguities affecting schema or implementation are identified.

**Stop condition:** Present the report and wait for approval to build the canonical player inventory.

### Stage 3 — Canonical Player Inventory

**Objective:** Establish the initial population of eligible Manchester United players.

**Spec sections to read:** §1.3, §3, §5.1–§5.4, §10.1.

#### Authorized work

- Gather candidate player identities from approved sources.
- Identify players with at least one competitive senior first-team appearance for Manchester United or Newton Heath LYR.
- Preserve source-specific identifiers and references.
- Record source evidence for inclusion.
- Flag apparent duplicates and incomplete identities.

#### Restrictions

- Do not collect detailed performance statistics.
- Do not enrich full biographies.
- Do not calculate career totals.
- Do not infer missing player identities.

#### Deliverables

- Initial canonical player inventory.
- Source membership records.
- Inventory coverage report.
- Duplicate and ambiguity queue.

#### Acceptance criteria

- Every included candidate has supporting source evidence.
- Inclusion criteria are applied consistently.
- Uncertain cases are flagged.
- Source identifiers are retained.
- Duplicate candidates are not silently merged.
- Captaincy claims, where present, reference canonical player and season identifiers and are not inferred from seniority, appearances, starting status, or squad membership.

**Stop condition:** Report the inventory and unresolved population gaps.

### Stage 4 — Identity Resolution

**Objective:** Resolve source records to canonical player identities.

**Spec sections to read:** §3 ("Identity Resolution"), §10.1.

#### Authorized work

- Match source identities using documented attributes.
- Compare names, aliases, dates of birth, positions, and career dates where available.
- Establish canonical identifiers.
- Record match confidence and supporting evidence.
- Separate uncertain matches into a review queue.

#### Restrictions

- Do not merge records solely because names are similar.
- Do not invent missing dates or identities.
- Do not erase source identifiers.

#### Deliverables

- Canonical identity mapping.
- Source-to-player crosswalk.
- Unresolved identity queue.
- Identity validation report.

#### Acceptance criteria

- Every accepted source mapping references a valid canonical player.
- Merges are evidence-backed.
- Ambiguous matches remain unresolved rather than guessed.
- Canonical identifiers are stable and unique.
- Source-specific names, historical names, and role descriptions do not create duplicate player identities.

**Stop condition:** Present identity coverage and unresolved cases.

### Stage 5 — Representative End-to-End Pilot

**Objective:** Demonstrate the entire intended pipeline on a small, diverse set of players before scaling.

**Spec sections to read:** §4, §6, §7, §8, §9, §2.7 (definitions).

#### Authorized work

- Select a manageable sample spanning multiple eras and positions.
- Run the approved collection workflow for available fields.
- Normalize and reconcile pilot records.
- Produce provisional playing-time and performance statistics.
- Test title associations, international records, and historical notes where data is available.
- Validate outputs and record gaps.
- Include captaincy in the pilot where suitable evidence exists, testing a recognized captain, a documented co-captaincy, a vice-captain, an acting captain who was not the recognized season captain, a captaincy change (including a mid-season role transition), incomplete match-level evidence, conflicting source claims, and an unestablished captaincy season. If real evidence cannot test a scenario, document the gap.

#### Restrictions

- Do not scale to the entire player population.
- Do not treat pilot results as proof of full historical coverage.
- Do not bypass unresolved data-model decisions.

#### Deliverables

- Pilot dataset.
- End-to-end workflow.
- Automated tests.
- Pilot quality report.
- List of required design or implementation changes.

#### Acceptance criteria

- The workflow is repeatable.
- Source observations remain traceable.
- Missing values are handled correctly.
- Club and international statistics remain separate.
- Aggregates can be reproduced from underlying records.
- Known conflicts and limitations are visible.
- The workflow can resume after interruption.
- Captaincy evidence remains traceable and distinguishes season-level status from match-level service.

**Stop condition:** Obtain approval before expanding collection.

### Stage 6 — Transfermarkt Adapter

**Objective:** Implement the approved Transfermarkt collection component.

**Spec sections to read:** §5.1, §5.6, §6.1, §11.2.

#### Authorized work

- Implement only the source functions established during reconnaissance.
- Parse relevant player and seasonal data.
- Preserve raw observations and source references.
- Add rate limiting, caching, checkpoints, logging, and bounded retries.
- Add automated parser and normalization tests.
- Capture captaincy information only where the source actually provides relevant evidence and collection is permitted; preserve raw wording, dates, definitions, and source references needed for review.

#### Restrictions

- Do not implement the other source adapters.
- Do not begin full reconciliation or final aggregation.
- Do not bypass source access restrictions.

#### Deliverables

- Transfermarkt adapter.
- Parser tests.
- Representative raw observations, where permitted.
- Extraction and coverage report.

#### Acceptance criteria

- Supported fields are extracted consistently.
- Unsupported or missing fields are reported.
- Failures are recorded rather than silently discarded.
- Interrupted collection can resume safely.
- Automated tests pass.

**Stop condition:** Report coverage and failures for review.

### Stage 7 — StretfordEnd Adapter

**Objective:** Implement the approved StretfordEnd collection component.

**Spec sections to read:** §5.2, §5.6, §6.1, §11.2.

Use the same bounded process as Stage 6, adapted to StretfordEnd's actual structure and coverage. Capture captaincy only where the source provides relevant evidence; do not manufacture unsupported captaincy fields.

#### Deliverables

- StretfordEnd adapter.
- Parser tests.
- Permitted representative raw observations.
- Extraction and coverage report.

**Acceptance criteria:** Source records are traceable, parser behavior is tested, failures are visible, and collection respects access restrictions.

**Stop condition:** Report coverage and failures for review.

### Stage 8 — MUFCInfo Adapter

**Objective:** Implement the approved MUFCInfo collection component.

**Spec sections to read:** §5.3, §5.6, §6.1, §11.2.

Use the same bounded process as Stage 6, adapted to MUFCInfo's actual structure and coverage. Capture captaincy only where the source provides relevant evidence; do not manufacture unsupported captaincy fields.

#### Deliverables

- MUFCInfo adapter.
- Parser tests.
- Permitted representative raw observations.
- Extraction and coverage report.

**Acceptance criteria:** Source records are traceable, parser behavior is tested, failures are visible, and collection respects access restrictions.

**Stop condition:** Report coverage and failures for review.

### Stage 9 — Reconciliation and Normalization

**Objective:** Integrate source observations into a consistent, auditable normalized dataset.

**Spec sections to read:** §6.2–§6.3, §7, §8.1, §9, §2.7 (definitions).

#### Authorized work

- Apply canonical identity mappings.
- Normalize names, seasons, competitions, units, and statistical categories.
- Compare overlapping source observations.
- Detect duplicates and conflicts.
- Apply approved resolution rules.
- Produce review queues for unresolved discrepancies.
- Preserve original values and source references.
- Reconcile captaincy claims across the three independent seasonal role fields (`seasonal_captain`, `seasonal_co_captain`, and `seasonal_vice_captain`), including appointment status, dates, and `matches_as_acting_captain`, while preserving competing source evidence and approved resolution rationale.
- Keep match-level acting-captain evidence separate from season-level recognized captain status; neither may be inferred automatically from the other.

#### Restrictions

- Do not silently overwrite conflicting source observations.
- Do not convert unknown values to zero.
- Do not calculate final career totals before the underlying records pass the required checks.

#### Deliverables

- Normalized source records.
- Reconciliation outputs.
- Conflict and review reports.
- Normalization tests.

#### Acceptance criteria

- Source records map to canonical identities.
- Original values remain recoverable.
- Transformation rules are documented.
- Conflicts are resolved or explicitly recorded.
- Duplicate records are identified.
- Missing-value semantics are preserved.

**Stop condition:** Report reconciliation results and unresolved conflicts.

### Stage 10 — Playing-Time and Performance Aggregation

**Objective:** Produce validated Manchester United playing-time and game-performance datasets.

**Spec sections to read:** §2.1, §2.2, §2.7 (match counts), §7, §8, §10.2.

#### Authorized work

- Normalize playing-time and performance measures.
- Aggregate validated seasonal and competition records.
- Calculate career totals where supported.
- Calculate rates and percentages only with documented denominators.
- Apply approved derivation rules.
- Compare calculated totals against independent source-reported totals.
- Validate statistical relationships.
- Where sufficiently reliable match-level evidence exists, calculate the verified seasonal `matches_as_acting_captain`, documenting scope, counting method, exclusions, and its evidence coverage/completeness status.
- Avoid double-counting matches and do not calculate a complete total from a partial match set; partial coverage must remain explicitly marked.

#### Restrictions

- MUFC career statistics must include only MUFC performance.
- Do not invent historical metrics.
- Do not apply the starts formula universally.
- Do not infer winning goals without appropriate match evidence.

#### Deliverables

- `mufc_seasonal_stats.csv`
- `mufc_competition_stats.csv`
- Additional approved statistical tables.
- Aggregation tests.
- Statistical coverage report.

#### Acceptance criteria

- Aggregates are reproducible.
- Metric definitions are documented.
- Impossible or suspicious values are flagged.
- Unknown and not-tracked values remain distinct from observed zeros.
- Career totals are consistent with their validated underlying records.

**Stop condition:** Report statistical coverage and exceptions.

### Stage 11 — Titles, Finals, and Honors

**Objective:** Associate Manchester United players with documented team titles and relevant finals.

**Spec sections to read:** §2.3, §5.4, §14.6.

#### Authorized work

- Reuse and validate the existing seasonal titles dataset.
- Join titles to player seasons according to approved eligibility rules.
- Collect and normalize final appearances where supported.
- Record final-specific goals and assists only when evidence exists.
- Distinguish squad membership from competition participation and final appearances.
- Keep captaincy separate from titles and honors while allowing joins through canonical player and season identifiers.

#### Deliverables

- `mufc_honors.csv`
- `mufc_finals.csv`
- Title-association validation report.
- Unresolved title and participation cases.

#### Acceptance criteria

- Title associations follow documented rules.
- Duplicate associations are detected.
- Season and competition identifiers are consistent.
- Final appearances and final-specific events are evidence-backed.
- Uncertain squad eligibility is flagged.

**Stop condition:** Report associations and unresolved cases.

### Stage 12 — International Career

**Objective:** Build each player's complete senior international career dataset.

**Spec sections to read:** §2.4.

#### Authorized work

- Resolve national-team identities.
- Collect available senior international playing-time records.
- Collect available international performance metrics.
- Collect tournament and international honor records.
- Preserve international career activity before, during, and after the MUFC tenure.
- Normalize competitions and years.
- Validate international aggregates.

#### Restrictions

- Do not restrict international records to the player's United years.
- Do not add international statistics to MUFC club totals.
- Do not include youth or unofficial international records unless separately authorized.

#### Deliverables

- `international_careers.csv`
- `international_honors.csv`
- Additional approved international statistical tables.
- International coverage report.
- Unresolved identity and statistical conflicts.

#### Acceptance criteria

- International and club statistics are separate.
- Scope rules are applied consistently.
- Available source evidence is retained.
- Missing values and conflicts are documented.
- International aggregates are reproducible.

**Stop condition:** Report coverage and known international data limitations.

### Stage 13 — Academy Classification

**Objective:** Apply the approved definition of Manchester United academy graduate.

**Spec sections to read:** §2.5.

#### Authorized work

- Collect supporting academy evidence.
- Apply the approved classification policy.
- Record evidence and source references.
- Identify historical cases requiring review.

#### Deliverables

- Updated player metadata.
- Academy evidence records.
- Classification report.
- Unresolved academy cases.

#### Acceptance criteria

- Every classification follows the documented policy.
- Unknown classifications remain unknown.
- Evidence is traceable.
- Ambiguous cases are not silently classified.

**Stop condition:** Report classification coverage and exceptions.

### Stage 14 — Historical Notes

**Objective:** Build a concise, evidence-backed record of historically significant player events.

**Spec sections to read:** §2.6, §10.5.

#### Authorized work

- Identify notable events relevant to each player's Manchester United career.
- Collect appropriate supporting sources.
- Record dates, seasons, event categories, and evidence.
- Link notes to existing player, match, final, or title identifiers where possible.
- Flag disputed claims.

#### Restrictions

- Do not generate unrestricted biographies.
- Do not add unsourced anecdotes.
- Do not duplicate structured statistics as narrative notes without adding historical context.

#### Deliverables

- `mufc_historical_notes.csv`
- Source references.
- Historical-note validation report.

#### Acceptance criteria

- Notes are relevant, concise, and supported by evidence.
- Material claims are verifiable.
- Uncertain claims are clearly identified.
- Multiple notes can be linked to one player without duplicating player records.

**Stop condition:** Report coverage and unresolved claims.

### Stage 15 — Quality Assurance and Historical Validation

**Objective:** Conduct integrated validation across the full dataset.

**Spec sections to read:** §10 (all), §2.7 ("Captaincy Validation Requirements").

#### Authorized work

- Validate schema and relationships.
- Test duplicate detection.
- Check statistical consistency.
- Validate benchmark players across multiple eras.
- Check cross-domain separation.
- Assess historical coverage and source completeness.
- Review unresolved conflicts and missing data.
- Generate a consolidated quality report.
- Validate captaincy records for player-season integrity, duplicate/conflict traceability, separation of all three independent seasonal role fields (`seasonal_captain`, `seasonal_co_captain`, and `seasonal_vice_captain`) from match-level acting captaincy, non-negative integer counts, documented match scope, and explicit zero/unknown/partial/not-tracked semantics.
- Where match-level source records exist for a defined scope, verify that `matches_as_acting_captain` does not exceed the count of documented captaincy appearances (acting or otherwise) in that same scope.
- Do not treat absence of a captaincy record as evidence that a player was not captain; report coverage limitations by season and historical period.

#### Deliverables

- Automated validation suite.
- `data_quality_report.csv` or equivalent structured report.
- Benchmark results.
- Known limitations report.
- Prioritized issue list.

#### Acceptance criteria

- All critical integrity checks pass.
- Any remaining failures are documented and assessed.
- No known critical club/international data contamination remains.
- Historical coverage limitations are explicit.
- Release-blocking issues are identified.

**Stop condition:** Present the quality report and obtain approval to prepare publication files.

### Stage 16 — Publication Preparation

**Objective:** Prepare the validated datasets and documentation for public release.

**Spec sections to read:** §4.1, §6.5, §13.

#### Authorized work

- Generate publication files.
- Validate column names, types, identifiers, and relationships.
- Finalize the data dictionary.
- Prepare methodology and source documentation.
- Prepare licensing and attribution information.
- Generate release metadata and quality reports.
- Verify that outputs can be regenerated.
- Include `mufc_seasonal_captaincy.csv` in publication preparation and verify its schema, provenance, disputed/incomplete evidence handling, and historical coverage disclosures.

#### Deliverables

- Release candidate datasets.
- Final documentation.
- Data dictionary.
- Source and methodology documentation.
- Release manifest.
- Reproducibility instructions.

#### Acceptance criteria

- All required outputs exist.
- Files pass schema and integrity checks.
- Documentation accurately describes coverage and limitations.
- Source terms and redistribution constraints have been reviewed.
- Release outputs can be regenerated from the approved pipeline.

**Stop condition:** Present the release candidate for final review.

### Stage 17 — Final Release Review

**Objective:** Confirm that the release candidate meets project requirements.

**Spec sections to read:** §13, §15.

#### Authorized work

- Review release artifacts and quality reports.
- Verify required datasets and documentation.
- Confirm known limitations are disclosed.
- Confirm no unresolved release-blocking defects remain.
- Produce the final release checklist.
- Verify the captaincy dataset is internally consistent, source-traceable, explicit about incomplete evidence, and does not describe match-level acting-captain coverage as comprehensive unless supported by the evidence.

#### Deliverables

- Release review report.
- Final acceptance checklist.
- Recommended version number and release notes.

#### Acceptance criteria

- All required artifacts are present.
- Quality and scope requirements are met.
- Remaining limitations are disclosed.
- The user explicitly approves the release.

**Stop condition:** Do not publish, upload, or distribute the dataset until publication is explicitly authorized.

---

## 7. Project State Management

`PROJECT_STATE.md` is the authoritative record of execution progress.

It should contain:

- Current stage.
- Stage status.
- Last updated timestamp.
- Completed stages.
- Approved next stage.
- Inputs inspected.
- Files created or modified.
- Tests executed and results.
- Validation status.
- Unresolved issues.
- Decisions requiring user input.
- Known blockers.

### Allowed Stage Statuses

- `NOT_STARTED`
- `IN_PROGRESS`
- `BLOCKED`
- `NEEDS_REVIEW`
- `FAILED`
- `COMPLETE`
- `APPROVED`

`COMPLETE` means the stage's work and acceptance checks have been performed.

`APPROVED` means the user has reviewed the results and authorized progression where required.

These statuses must not be treated as interchangeable.

### State Update Requirements

At the end of each stage, the agent must:

1. Record the work performed.
2. List files created, changed, or deleted.
3. Record tests and validation results.
4. Identify unresolved issues.
5. Set the stage status accurately.
6. Recommend the next action.
7. Stop for review.

Do not mark a stage `APPROVED` on the user's behalf.

---

## 8. Standard Stage Completion Report

At the end of each authorized stage, provide a concise report (aim for under 60 lines) in this format:

### Stage

Stage number and name.

### Objective

What the stage was intended to accomplish.

### Results

What was completed.

### Files Changed

Files created, modified, or deleted.

### Tests and Validation

Commands or checks actually executed and their results.

### Coverage

Relevant counts, coverage measures, and limitations.

### Unresolved Issues

Outstanding conflicts, ambiguities, failures, or decisions.

### Acceptance Criteria

For each criterion, mark `PASS`, `FAIL`, or `NOT TESTED`.

### Project State

Current stage status and state-file location.

### Recommendation

The next proposed stage and why it is ready, or what must be resolved first.

**The report must end with a clear statement that execution has stopped pending authorization.**

---

## 9. Standard Task Prompt

Use this template when authorizing work. Large stages may be authorized in parts (see §10); say which part.

> Read `AGENTS.md` and `PROJECT_STATE.md`.
>
> Execute **Stage [NUMBER]: [STAGE NAME] only**. Read only that stage's section in `EXECUTION_PLAN.md` and the `SPEC.md` sections it lists. Do not read either document in full.
>
> Follow the mandatory operating rules.
>
> Before making changes, inspect the relevant existing files and state your planned actions.
>
> Work only within the stage's authorized scope. Do not start later stages, add unrelated features, or silently expand scope.
>
> Preserve existing work and raw source evidence. Do not invent data or claim unexecuted tests passed.
>
> If a required decision is missing, a prerequisite is not met, or a material conflict arises, stop and report it rather than guessing.
>
> Produce the stage's deliverables, run its acceptance checks, update `PROJECT_STATE.md`, and give the standard completion report.
>
> **Stop after this stage. Do not proceed until I explicitly authorize the next stage.**

---

## 10. Recovery and Failure Handling

If a stage fails or is interrupted:

1. Inspect the current project state.
2. Identify which operations completed successfully.
3. Determine whether partial outputs are valid and recoverable.
4. Preserve logs, raw observations, and failure information.
5. Resume from a verified checkpoint where safe.
6. Do not repeat destructive operations or duplicate collected records.
7. Report any uncertain state before continuing.

If a source becomes unavailable, continue only with tasks that do not depend on that source and that remain within the authorized stage. Do not silently substitute invented or unapproved sources.

If the schema must change, document the reason, identify affected datasets and tests, and request approval for material changes.

If a task proves too large, or the agent's context is filling up, split it into smaller subtasks within the same stage and record the split in `PROJECT_STATE.md`. Do not solve the problem by starting unrelated stages simultaneously.

---

## 11. Definition of Execution Success

The execution process is successful when:

- The agent works in bounded, reviewable increments.
- Each stage has explicit inputs, outputs, and acceptance criteria.
- Existing work is preserved.
- Data collection is resumable and auditable.
- Source conflicts and historical gaps are visible.
- Data models and transformations remain consistent with `SPEC.md`.
- Automated checks demonstrate correctness rather than merely confirming that code runs.
- The user retains control over scope changes, stage progression, and publication.

**The agent's goal is not to maximize the amount of code written in one session. Its goal is to produce reliable, tested, documented project increments that can safely become the foundation for the next stage.**
