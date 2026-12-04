# SPEC — Historical Manchester United Player Dataset

**Document type:** Authoritative Project Specification (what the project must deliver; the *how* and *when* are in `EXECUTION_PLAN.md`)

**Status:** Requirements baseline — captaincy integrated

**Primary purpose:** Build a comprehensive, historically grounded, reproducible, open-source dataset of Manchester United players, their club careers, their complete senior international careers, and their historical significance.

---

## 1. Project Overview

### 1.1 Objective

Build, validate, document, and publish a comprehensive historical dataset of Manchester United players, covering the club's history from Newton Heath LYR through the present.

The dataset will describe each player's individual performance for Manchester United, supplemented by their complete senior international career, academy status, club captaincy, titles won, and notable historical events.

The dataset must support statistical analysis, historical research, player comparisons, data visualization, and future research applications.

The project should prioritize accuracy, traceability, consistent definitions, and honest representation of historical data limitations over superficial completeness.

### 1.2 Guiding Principle

**The dataset is club-centric but player-contextual.**

- Club performance statistics are restricted to Manchester United, including its historical identity as Newton Heath LYR where applicable.
- International career information covers the player's complete senior international career, including periods before, during, and after their Manchester United tenure.
- Player metadata provides the identity and background necessary to connect the two careers.
- Historical notes preserve important events and context that cannot be adequately represented by numerical statistics.

The dataset must not incorporate an individual's performances for other clubs into their Manchester United career totals.

For example, a player's appearances, goals, minutes, and honors at Sporting CP, Real Madrid, Juventus, or Al-Nassr must not be counted as Manchester United club performance.

### 1.3 Historical Coverage

The intended coverage begins with Newton Heath LYR and extends through the most recent season or date supported by the project.

The player universe should include every identifiable player who made at least one competitive senior first-team appearance for Manchester United or its historical predecessor.

Players with incomplete historical statistics must remain eligible for inclusion. Missing statistics must not be grounds for excluding an otherwise eligible player.

Historical coverage, statistical completeness, and confidence must be measured separately.

---

## 2. Core Data Domains

The dataset is organized around seven principal domains.

1. Playing Time
2. Game Performance
3. Titles Won
4. International Career
5. Manchester United Academy Graduate
6. Historical Notes and Notable Events
7. Club Captaincy

Player identity, source provenance, validation information, and data-quality metadata support these domains across the entire dataset.

### 2.1 Domain One: Playing Time

**Objective:** Measure how much a player participated in Manchester United football, at career, seasonal, competition, and match levels where data is available.

Potential fields include:

- Squad membership and registration status, where documented.
- Season and competition.
- Competitive appearances.
- Starting appearances.
- Substitute appearances, including appearances as a substitute.
- Substitute appearances out, where recorded.
- Minutes played.
- Percentage of available or playable minutes.
- Matches available for selection, where documented.
- Squad matchdays or matchday inclusions, where documented.
- Starting XI percentage.
- Other reliable source-specific participation measures.

#### Requirements

1. Preserve the distinction between squad membership, matchday selection, appearance, start, and minutes played.
2. Do not treat these concepts as interchangeable.
3. Do not assume that squad registration means the player was available for every match.
4. Calculate rates and percentages only when their numerator and denominator are defined and supported.
5. Record the denominator used for any calculated percentage.
6. Retain the original source definition of source-specific playing-time metrics.
7. Distinguish competitive appearances from friendlies, testimonials, and other noncompetitive events.

The dataset should support the comparison of players with similar appearance totals but different levels of actual participation.

### 2.2 Domain Two: Game Performance

**Objective:** Capture a player's measurable contributions and disciplinary record while representing Manchester United.

Potential fields include:

**Attacking performance**

- Goals.
- Assists.
- Winning goals, when match-level evidence supports the classification.
- Shots and shots on target.
- Penalties taken.
- Penalties scored.
- Penalties missed.
- Own goals.
- Key passes.
- Chances created.
- Other documented attacking metrics.

**Defensive performance**

- Tackles.
- Interceptions.
- Clearances.
- Blocks.
- Other documented defensive metrics.

**Goalkeeping performance**

- Saves.
- Clean sheets.
- Goals conceded.
- Penalties saved.
- Other documented goalkeeper metrics.

**Disciplinary performance**

- Yellow cards.
- Second-yellow dismissals.
- Straight red cards.
- Total red cards, where definitions permit reliable calculation.

**Other performance measures**

- Any additional relevant metric supported by sufficiently reliable sources and a documented definition.

#### Requirements

1. Performance metrics must be attributable exclusively to Manchester United matches when stored in the MUFC club domain.
2. Preserve competition and season attribution whenever the source supports it.
3. Preserve raw values and source definitions before normalization.
4. Do not infer a player's performance from team results alone.
5. Do not derive winning goals, assists, clean sheets, or other match-dependent metrics without adequate supporting evidence.
6. Where match-level information is available, use it to support aggregate calculations and validation.
7. Apply position-specific metrics where appropriate without requiring every player to have every metric.

Historical data availability varies substantially. Modern metrics such as tackles, shots, and key passes may not exist for older eras.

**Absence of a recorded statistic must not be interpreted as evidence of zero performance.**

### 2.3 Domain Three: Titles Won

**Objective:** Record the recognized team titles and honors associated with a player's Manchester United career.

Potential fields include:

- Player identifier.
- Season.
- Competition or title name.
- Title category.
- Competition edition or year, where applicable.
- Title-winning date, where relevant.
- Player's relationship to the winning squad.
- Source and verification status.

Title categories may include:

- Domestic league championships.
- Domestic cup competitions.
- European club competitions.
- International club competitions.
- Super cups and community shield-type competitions.
- Other recognized senior team honors.

#### Existing Seasonal Titles Dataset

A seasonal titles dataset already exists and should be treated as a reusable project input.

The intended process is:

1. Inspect and document the existing titles dataset.
2. Validate its season and competition definitions.
3. Normalize its fields where necessary without destroying original values.
4. Associate titles with eligible Manchester United player seasons.
5. Preserve the source and derivation of each player-title association.
6. Validate the resulting associations before publication.

The titles dataset should be reused rather than unnecessarily scraping and independently recreating the same information for every player.

#### Important Distinction

Winning a team title does not necessarily mean that a player appeared in the winning final or made a substantial on-field contribution to the competition.

Where evidence supports it, distinguish:

- Member of the title-winning squad.
- Recorded appearance in the competition.
- Appearance in the final.
- Goal or assist in the final.
- Other documented contribution.

Do not invent eligibility rules or claim participation solely because a player appears in a season roster.

Where squad membership or title eligibility cannot be established confidently, flag the association for review.

### 2.4 Domain Four: International Career

**Objective:** Capture each player's complete senior international career, independently of their Manchester United employment dates.

International data is a separate domain and must not be restricted to the player's United years.

For example, a player who represented their country before joining Manchester United and continued after leaving the club must retain that entire international history.

The international domain follows the same conceptual structure as the club domain:

- International Playing Time.
- International Game Performance.
- International Honors.

#### International Playing Time

Potential fields include:

- National team.
- International competition or tournament.
- Year or season.
- Senior international caps.
- Starts, where available.
- Substitute appearances.
- Minutes played.
- Tournament appearances.
- Other documented participation measures.

#### International Game Performance

Potential fields include:

- Goals.
- Assists.
- Winning goals, where reliably documented.
- Shots and shots on target.
- Penalties taken, scored, and missed.
- Defensive statistics.
- Goalkeeping statistics.
- Clean sheets.
- Goals conceded.
- Yellow cards and red cards.
- Other documented performance metrics.

#### International Honors

Potential fields include:

- National team.
- Competition or tournament.
- Edition or year.
- Honor or achievement.
- Final or placement.
- Title-winning status.
- Player participation, where documented.
- Source and verification status.

Examples include the FIFA World Cup, UEFA European Championship, Copa América, Africa Cup of Nations, AFC Asian Cup, and other recognized senior international competitions.

#### International Scope Rules

1. Include the player's complete senior international career, not just international matches played during their United tenure.
2. Include international activity before, during, and after their United career.
3. Keep international statistics separate from club statistics.
4. Do not include club performances for other clubs.
5. Use senior national-team football as the default scope.
6. Exclude youth internationals, B teams, unofficial internationals, and Olympic-team appearances unless a future specification explicitly expands the scope.
7. Distinguish senior national-team caps from appearances in particular tournaments.
8. Do not assume that a tournament title means the player appeared in that tournament.
9. Preserve uncertainty when historical international records are incomplete or conflicting.

### 2.5 Domain Five: Manchester United Academy Graduate

**Objective:** Identify whether a player qualifies as a Manchester United academy graduate.

The published player record must provide a simple classification:

`mufc_academy_graduate`

Allowed values:

- `true`
- `false`
- `null` when the classification cannot be established reliably.

Although the desired public presentation is Yes/No, the underlying data must support an unknown state rather than forcing an unsupported answer.

Supporting metadata should include, where available:

- Academy classification.
- Evidence source.
- Source URL.
- Relevant academy or youth-system dates.
- Notes about historical classification.
- Verification status.

#### Classification Requirements

1. Establish a documented definition of academy graduate before classifying the full player population.
2. Apply the same definition consistently across eras.
3. Do not automatically classify every player who appeared for the youth team as a graduate without considering the agreed definition.
4. Do not assume that a player signed as a teenager was necessarily developed by the United academy.
5. Flag ambiguous historical cases for review.
6. Preserve the reasoning and evidence behind each determination.

The classification policy must be documented in the data dictionary and applied consistently before large-scale enrichment begins.

### 2.6 Domain Six: Historical Notes and Notable Events

**Objective:** Preserve historically significant information about a player's Manchester United career that cannot be fully represented through numerical statistics.

Examples include:

- Survived the Munich Air Disaster of 1958.
- Member of the Busby Babes.
- Scored a decisive goal in a historically important final.
- Captained the club during a significant period.
- Made a notable debut or farewell appearance.
- Returned to football following a serious injury.
- Played a defining role in a historic title-winning campaign.
- Established a notable club record.
- Achieved a significant first or last in club history.
- Made an important contribution to a landmark match or event.

#### Suggested Fields

- `note_id`
- `canonical_player_id`
- `event_date` or `event_season`
- `note_category`
- `note_text`
- `historical_significance`
- `source`
- `source_url`
- `verification_status`
- `confidence`

#### Requirements

1. Notes must be fact-based, relevant, and attributable to evidence.
2. Distinguish verified facts from disputed or uncertain historical claims.
3. Preserve dates or seasons whenever they can be established.
4. Keep notes concise and useful for research.
5. Avoid unsourced anecdotes, speculative claims, and promotional language.
6. Permit multiple notes per player.
7. Where a note describes a match, title, or event already represented in another dataset, use linked identifiers where possible rather than duplicating structured statistics.
8. Do not require every player to have a historical note.

This domain should add historical context without becoming an unrestricted biography or general-purpose web-research project.

---

### 2.7 Domain Seven: Club Captaincy

**Objective:** Record recognized Manchester United senior first-team captaincy by season, while preserving the distinctions among seasonal (including co-)captaincy, vice-captaincy, and match-level acting captaincy.

Captaincy is a historical leadership attribute, not a performance statistic. It must be represented independently of appearances, starts, goals, honors, and other player statistics.

The dataset must distinguish between:

- **Season-level captaincy and co-captaincy:** the player was a recognized first-team captain during some or all of that season; where evidence documents a shared appointment, co-captain status is recorded in its own independent field.
- **Vice-captaincy:** the player held a documented vice-captain role during the season, independently of any captain status.
- **Match-level acting captaincy:** the player served as captain for a particular match without necessarily being the season's appointed or recognized captain (or co-captain).
- **Wearing the armband:** evidence that a player wore the armband in one match does not, by itself, establish any of the seasonal roles above.

#### Seasonal Club Captaincy Dataset

Add `mufc_seasonal_captaincy.csv` to the proposed published datasets. It should contain one record per player per Manchester United season for which captaincy information is relevant or available, using the canonical player identifier and canonical season identifier.

Recommended fields include:

- `player_id` — canonical player identifier.
- `season_id` — canonical Manchester United season identifier.
- `seasonal_captain` — Yes, No, or Unknown. Recognized senior first-team captain at some point during the season.
- `seasonal_co_captain` — Yes, No, or Unknown. Documented shared (co-)captain appointment during the season; recorded independently of the other two seasonal role fields.
- `seasonal_vice_captain` — Yes, No, or Unknown. Documented vice-captain role during the season; recorded independently of the other two seasonal role fields.
- `captaincy_start_date` — start date of a documented appointment in any of the three seasonal roles, if known.
- `captaincy_end_date` — end date of a documented appointment in any of the three seasonal roles, if known.
- `matches_as_acting_captain` — verified matches in which the player specifically served as acting captain, if calculable from match-level evidence; never inferred from season-level status.
- `matches_as_acting_captain_status` — complete, partial, unknown, or not tracked.
- `captaincy_source_ids` — references to supporting source records.
- `captaincy_notes` — relevant qualification, ambiguity, role transitions, or historical context.

The final field names may be adjusted during schema design, but these distinctions and information must be preserved.

#### Captaincy Definitions and Interpretation Rules

1. `seasonal_captain = Yes` means credible evidence establishes that the player held recognized senior first-team captain status at some point during that season. It does not mean the player captained every match.
2. The same evidentiary standard applies to `seasonal_co_captain` and `seasonal_vice_captain`: a value of No is assigned only when sufficient evidence supports that conclusion under the project's documented research standard, and Unknown means the available evidence is insufficient to classify reliably.
3. The three seasonal role fields are independent: a documented appointment in one role does not automatically set any of the others. Where evidence documents shared or successive appointments within a season, record each supported role rather than collapsing them into a single status.
4. A player who served as acting captain in one or more matches must not automatically be classified as the season's appointed or recognized captain (or co-captain); verified acting appearances belong only in `matches_as_acting_captain`.
5. Where captaincy changed during a season, retain available appointment dates and role details through `captaincy_start_date`, `captaincy_end_date`, and `captaincy_notes`. Do not force the season into a single appointment that obscures a documented change or transition.
6. Do not infer match counts. Count a match as an acting-captained match only when supported by sufficiently reliable match-level evidence; never infer from appearances, starts, squad seniority, or seasonal role.
7. Do not assume that every player who wore the armband in a match held any of the three seasonal roles.
8. If match-level evidence covers only some matches, record the count as partial rather than presenting it as a complete season total.
9. If historical sources do not track acting-captain appearances consistently, record the limitation explicitly (in `matches_as_acting_captain_status` or `captaincy_notes`). Do not turn missing evidence into a zero.

#### Captaincy Sources and Provenance

During source reconnaissance, investigate whether the project's existing sources—including Transfermarkt, StretfordEnd.co.uk, MUFCInfo.com, match reports, official club histories, and other credible historical references—provide evidence of season-level captaincy and co-captaincy appointments, vice-captaincy, role transitions (including mid-season changes), or match-level acting captaincy.

Do not assume any source supports all fields or all historical periods. Record source coverage, definitions, known gaps, and access restrictions. Every sourced captaincy claim must be traceable to its source. Where sources disagree, preserve the conflicting evidence and send the issue to the project's reconciliation or review process rather than silently selecting a value.

#### Captaincy Validation Requirements

- Each seasonal captaincy record must reference a valid canonical player and season.
- Multiple sources for the same player-season must not create duplicate canonical records.
- Conflicting captaincy claims must be flagged for review.
- A player may have `seasonal_captain = No` while having verified acting-captain appearances in `matches_as_acting_captain`; the seasonal role fields and match-level counts describe different concepts.
- Match counts must be non-negative integers when reported numerically.
- Complete match-level counts must not exceed the number of eligible matches in the corresponding defined scope.
- When match-level source records exist for a defined scope, `matches_as_acting_captain` must not exceed the count of documented captaincy appearances (acting or otherwise) in that same scope.
- Partial, unknown, and not-tracked counts must remain distinguishable from zero.
- Derived totals must document their calculation method and evidence coverage.
- Historical periods with incomplete records must be identified in the quality report.

Captaincy coverage must be evaluated by season and historical period. Do not claim complete historical match-level captaincy coverage unless the evidence supports that claim.

Captaincy research and implementation must follow the staged execution plan. Do not begin broad match-by-match captaincy collection during project inventory or schema design. First establish available sources, data structures, definitions, and feasibility. Then implement and test the feature in a representative pilot before scaling it across the historical dataset.

---

## 3. Player Identity and Metadata

Every player must have a stable canonical identifier independent of any external website's player ID.

Suggested fields include:

- `canonical_player_id`
- `display_name`
- `full_name`, where reliably documented
- `date_of_birth`
- `place_of_birth`
- `nationality`
- `primary_position`
- `secondary_positions`
- `preferred_foot`, where available
- `height_cm`, where available
- `mufc_debut_date`, where available
- `mufc_last_appearance_date`, where available
- `mufc_first_season`
- `mufc_last_season`
- `mufc_academy_graduate`
- `identity_verification_status`

Additional useful fields include:

- Known aliases and name variants.
- External source identifiers.
- Source-specific profile URLs.
- Player record status.
- Relevant identity notes.

### Identity Resolution

The same individual may appear under different names, spellings, titles, or identifiers across sources.

Identity resolution must consider evidence such as:

- Name and known aliases.
- Date of birth.
- Position.
- Career dates.
- Club history.
- Source-specific player identifiers.

Do not merge records based solely on similar names.

Ambiguous matches must be flagged for review rather than resolved through unsupported guesses.

A player's canonical identifier must remain stable even when a source changes its URL or display name.

---

## 4. Statistical Grain and Dataset Structure

The dataset should use related tables with clearly defined levels of detail rather than placing every field into a single oversized CSV.

The principal grains are:

- Player.
- Player-season.
- Player-competition-season.
- Player-match, when reliable match-level data is available.
- Player-title association.
- Player-international-career or international season.
- Player-international competition or tournament.
- Player-historical note.
- Source observation and reconciliation record.

### 4.1 Required Published Datasets

The following are the intended logical outputs. Physical filenames may be adjusted to match the final repository conventions.

| Dataset | Purpose |
|---|---|
| `mufc_players.csv` | Canonical player identity and metadata |
| `mufc_seasonal_stats.csv` | MUFC playing time and performance by player-season |
| `mufc_competition_stats.csv` | MUFC statistics by player, season, and competition |
| `mufc_finals.csv` | Documented MUFC final appearances and final-specific events |
| `mufc_honors.csv` | MUFC title and honor associations |
| `mufc_seasonal_captaincy.csv` | Recognized club captaincy by player-season (see §2.7) |
| `mufc_competition_progress.csv` | Club-level progress and result in each competition each season (owner addition 2026-11-13; defined in `DATA_DICTIONARY.md` Part 5) |
| `mufc_squad_membership.csv` | Club squad membership by player-season and matchday squad inclusions (owner addition 2026-11-13; defined in `DATA_DICTIONARY.md` Part 6) |
| `international_careers.csv` | Complete senior international career statistics |
| `international_honors.csv` | International tournament honors and achievements |
| `mufc_historical_notes.csv` | Historically significant player events and notes |
| `sources.csv` | Source references and provenance metadata |

Additional datasets may be created where they improve data integrity or make the outputs easier to analyze.

Examples include:

- `mufc_match_stats.csv`
- `international_seasonal_stats.csv`
- `international_competition_stats.csv`
- `player_source_identities.csv`
- `data_conflicts.csv`
- `review_queue.csv`
- `data_quality_report.csv`

These additions should be driven by actual source capabilities and demonstrated analytical needs.

### 4.2 Data Grain Rules

1. Each dataset must document what one row represents.
2. Primary keys and relationships must be explicitly defined.
3. Player-level, seasonal, competition-level, and match-level statistics must not be mixed without clear identifiers.
4. Aggregates must be calculated from appropriately granular validated records whenever possible.
5. The same underlying performance must not be counted twice because it appears in overlapping source tables.
6. Competition and season identifiers must be normalized consistently.
7. The international domain must remain distinguishable from the MUFC club domain.
8. All derived values must be reproducible from documented inputs and rules.

---

## 5. Data Sources and Source Strategy

The primary source set consists of:

1. Transfermarkt.
2. StretfordEnd.co.uk.
3. MUFCInfo.com.
4. Existing project datasets, including the seasonal titles dataset.
5. Additional authoritative sources when needed to resolve specific questions.

### 5.1 Transfermarkt

**Primary role:** Structured player records, modern seasonal statistics, competition-level performance, and available historical player information.

The project should investigate the availability of:

- Player identifiers and profiles.
- MUFC seasonal squad records.
- Competition-specific appearances and performance.
- Minutes and playing-time measures.
- Available disciplinary and other performance statistics.
- Transfermarkt's historical coverage and field definitions.

Transfermarkt must not automatically be treated as complete or authoritative for every era or metric.

### 5.2 StretfordEnd.co.uk

**Primary role:** Independent Manchester United historical information, including older player records, appearances, seasons, and other available historical statistics.

The project should determine:

- Available player and season coverage.
- Historical statistical depth.
- Page structures and identifiers.
- Field definitions.
- Areas of agreement and disagreement with other sources.

### 5.3 MUFCInfo.com

**Primary role:** Independent Manchester United historical records and additional evidence for player identities, appearances, goals, competitions, and other available information.

The project should determine:

- Available player and season coverage.
- Historical statistical depth.
- Page structures and identifiers.
- Field definitions.
- Areas of agreement and disagreement with other sources.

### 5.4 Existing Project Data

Existing local datasets must be inventoried before equivalent information is collected again.

The seasonal titles dataset is a required input to the title-association workflow.

Other existing datasets may be reused after their structure, definitions, coverage, and reliability have been assessed.

Existing data must not be silently assumed correct merely because it is already present in the project directory.

### 5.5 Captaincy Source Reconnaissance

Captaincy source reconnaissance must establish which sources can support evidence for the three independent seasonal roles — appointments (`seasonal_captain`), documented co-captaincy (`seasonal_co_captain`), and vice-captaincy (`seasonal_vice_captain`) — as well as role transitions (including mid-season changes) and match-level acting captaincy, across different historical periods. Investigate Transfermarkt, StretfordEnd.co.uk, MUFCInfo.com, match reports, official club histories, and other credible historical references as appropriate.

Do not assume that a source's general player or season coverage implies complete captaincy coverage. Record captaincy-specific field definitions, historical gaps, source restrictions, and evidence quality.

Captaincy reconnaissance is a discovery exercise, not authorization to begin broad match-by-match captaincy collection. It is part of the general reconnaissance in §5.7.

---

### 5.6 Source Access and Collection

Data collection must:

- Respect applicable website terms, robots directives, access restrictions, and reasonable request rates.
- Prefer documented APIs, downloadable datasets, or permitted page access where available.
- Use caching, checkpoints, and resumable extraction to avoid unnecessary repeated requests.
- Stop and report access restrictions rather than attempting to bypass CAPTCHAs, access controls, or anti-bot protections.
- Preserve source URLs and relevant retrieval metadata.
- Avoid inventing data to compensate for inaccessible pages.

The implementation must be designed to recover safely from interruptions and temporary failures.

### 5.7 Source Reconnaissance

Before large-scale collection, the project must establish what each source can actually provide.

The reconnaissance stage should examine representative players from multiple eras, including early club history, the interwar period, the Busby era, the late twentieth century, and the modern era.

Its output should document:

- Available source pages and identifiers.
- Coverage by era and metric.
- Relevant page structures and navigation.
- Data definitions and inconsistencies.
- Access limitations.
- Likely completeness.
- Collection feasibility.
- Recommended role for each source.

Reconnaissance is a discovery exercise, not authorization to begin scraping the entire player population.

---

## 6. Raw Data, Normalization, and Provenance

The project must preserve a clear separation between source evidence and processed results.

### 6.1 Raw Data

Raw data contains the source observations as collected, including source-specific field names and values.

Raw records should be retained in a reproducible form where permitted, such as structured JSON or equivalent source-specific snapshots.

Suggested organization:

- `data/raw/transfermarkt/`
- `data/raw/stretfordend/`
- `data/raw/mufcinfo/`
- `data/raw/other/`

The original values must remain recoverable after normalization.

Where redistribution of raw source material is restricted, retain only the information and evidence that may lawfully be stored and published.

### 6.2 Normalized Data

Normalized data applies consistent names, identifiers, units, season formats, competition classifications, and statistical definitions.

Normalization must not destroy the original source values.

Examples include:

- Standardized player identifiers.
- Consistent season labels.
- Standardized competition categories.
- Minutes stored as numeric values where the source supports conversion.
- Consistent disciplinary categories.
- Consistent units for height.
- Standardized null and unknown-value handling.

### 6.3 Reconciled Data

Reconciled data combines eligible source observations after identity resolution, definition checks, and conflict review.

It must preserve sufficient information to identify:

- Which source records contributed.
- Which value was selected.
- Why it was selected.
- Whether the value was directly observed, calculated, or manually adjudicated.
- Whether conflicting evidence remains.

### 6.4 Derived Data

Derived data includes career totals, percentages, rates, normalized measures, and other calculations produced from validated source records.

Every important derivation must have a documented formula and appropriate input requirements.

Derived records must be reproducible without repeating the entire web collection process.

### 6.5 Provenance Fields

Where applicable, source observations and published records should support:

- `source`
- `source_url`
- `source_player_id`
- `source_record_id`
- `retrieved_at`
- `source_last_checked`
- `data_origin`
- `verification_status`
- `confidence`
- `derivation_rule`
- `conflict_status`

The precise field names may be refined in the data dictionary, but the underlying capabilities are required.

---

## 7. Missing Values and Statistical Interpretation

Historical sports data requires strict handling of incomplete information.

The project must distinguish between at least these conditions:

- **Observed zero:** Evidence supports a value of zero.
- **Unknown or unavailable:** The value cannot be established from the available evidence.
- **Not tracked:** The statistic was not recorded by the source or was not historically available.
- **Not applicable:** The metric does not apply to that record.
- **Calculated:** The value was derived from other data.
- **Disputed:** Credible sources provide conflicting values.

A published CSV may represent several of these conditions with `NULL` or empty fields, but the internal representation and documentation must preserve their meanings.

### Rules

1. Missing historical statistics must not be converted to zero for convenience.
2. A source's blank field must not automatically be interpreted as zero.
3. A missing assist total must not be interpreted as evidence that the player recorded no assists.
4. A metric that was not historically tracked must not be represented as a verified zero.
5. Calculated values must be identifiable as calculated.
6. Unsupported values must remain unknown until adequate evidence is found.
7. Where the publication format cannot express every missing-data state directly, the data dictionary must explain the encoding.

These distinctions are essential for fair comparisons across different eras.

---

## 8. Normalization and Calculation Rules

### 8.1 Competition Normalization

Preserve the original competition name and map it to a standardized competition identity.

Where useful, maintain:

- Raw competition name.
- Normalized competition name.
- Competition category.
- Competition edition or era-specific title.
- Relevant governing body.
- Season or year.

Historical competition names must not be rewritten as though the modern competition structure existed throughout the club's history.

### 8.2 Minutes

Convert minutes into a consistent numeric representation only when the source value can be interpreted reliably.

Document handling of:

- Whole minutes.
- Added-time notation.
- Approximate values.
- Unknown values.
- Source-specific conventions.

Do not assume that every source uses the same minutes convention.

### 8.3 Starts and Substitute Appearances

Starts and substitute appearances should be sourced directly whenever possible.

The formula:

`starts = appearances - substitute appearances in`

must **not** be applied universally.

It may be used only when the source's definitions, coverage, and counting rules have been verified for the relevant dataset and period. Any resulting value must be marked as calculated and its derivation documented.

Substitute appearances in and substitute appearances out are different events and must not be conflated.

### 8.4 Red Cards

Where source definitions are compatible, total red cards may be derived from:

`total red cards = second-yellow dismissals + straight red cards`

The project must confirm that the source categories are mutually exclusive and consistently defined before applying the calculation.

Retain the component values where available.

### 8.5 Percentages and Rates

Playing-time percentages, starting rates, goal rates, and similar measures require explicit denominators.

For example, a percentage of playable minutes requires a defensible definition of:

- Minutes played.
- Total minutes available or eligible to be played.
- Applicable matches and competitions.
- Treatment of injuries, suspensions, and incomplete records, if relevant.

If the denominator cannot be established, the rate must remain unavailable.

### 8.6 Career Aggregates

Career totals should normally be calculated from validated seasonal or competition-level records.

Where source-reported career totals are also available, they may be retained as independent validation observations.

Do not add overlapping career totals and seasonal totals together.

### 8.7 Era-Specific Metrics

Metrics should be collected when reliable evidence exists, not forced into artificial uniformity across all eras.

The schema should permit fields to be populated for modern players while remaining legitimately unknown for older players.

---

## 9. Source Reconciliation and Conflict Resolution

Different sources may report different values for the same player, season, competition, or event.

The project must not silently overwrite conflicting observations.

For each material conflict, preserve:

- Player and record identifiers.
- Metric or field in dispute.
- Each source's reported value.
- Source references.
- Relevant differences in definitions or coverage.
- Selected value, if resolved.
- Resolution rationale.
- Review status.

### Resolution Principles

1. Compare definitions before comparing numbers.
2. Check whether sources cover the same competitions, seasons, and match types.
3. Prefer evidence appropriate to the specific metric and historical period.
4. Use independent sources to validate important historical records.
5. Do not automatically treat a majority vote as proof of correctness.
6. Resolve conflicts through documented deterministic rules when the evidence supports them.
7. Place unresolved material conflicts into a review queue.
8. Do not fabricate certainty where the evidence remains ambiguous.

The project should support three practical outcomes:

- Resolved.
- Unresolved and awaiting review.
- Unresolved but published with an explicitly documented qualification, where appropriate.

---

## 10. Historical Completeness and Validation

Validation must address both the correctness of individual values and the completeness of the overall player population.

### 10.1 Player Coverage

Validate the canonical player inventory against available historical records from the source set.

Investigate:

- Missing players.
- Duplicate identities.
- Name variants.
- Players appearing in one source but not others.
- Inconsistent debut and final-appearance dates.
- Historical records that are incomplete or difficult to verify.

### 10.2 Statistical Validation

Perform checks appropriate to each dataset, including:

- Duplicate primary keys.
- Invalid player references.
- Invalid season or competition references.
- Negative appearances, minutes, goals, or other impossible values.
- Starts exceeding appearances.
- Substitute appearances exceeding appearances where the definitions make this impossible.
- Implausible playing-time percentages.
- Totals inconsistent with underlying seasonal records.
- Career totals inconsistent with validated component records.
- Invalid or inconsistent disciplinary totals.
- Duplicate title associations.
- International statistics incorrectly included in MUFC aggregates.
- Club statistics from other clubs incorrectly included in MUFC aggregates.

These checks must account for the actual definitions and limitations of the data. They should flag suspect records rather than blindly reject every historical anomaly.

### 10.3 Captaincy Validation

Captaincy-specific validation must include:

- Valid canonical player and season references.
- Duplicate detection across multiple sources for the same player-season.
- Conflict detection for competing captaincy claims.
- Recognition of the three independent seasonal role fields — `seasonal_captain`, `seasonal_co_captain`, and `seasonal_vice_captain` — each restricted to Yes, No, or Unknown; a documented appointment in one role must not automatically set any other field.
- Separation of seasonal role status from match-level acting captaincy: `seasonal_captain = No` remains compatible with verified acting-captain appearances in `matches_as_acting_captain`.
- Non-negative numeric match counts where reported.
- Scope checks ensuring complete match-level counts do not exceed the number of eligible matches in the corresponding defined scope; when match-level source records exist for a defined scope, `matches_as_acting_captain` must not exceed the count of documented captaincy appearances (acting or otherwise) in that same scope.
- Preservation of partial, unknown, and not-tracked counts without converting them to zero; these states remain distinguishable from a known count of zero. `matches_as_acting_captain_status` is limited to the approved closed value-state tokens (observed, zero, unknown, not_tracked, not_applicable, calculated, disputed), while completeness precision — complete or partial coverage of a reported count — belongs in the separate `matches_as_acting_captain_precision` qualifier column.
- Documentation of derivation rules and evidence coverage for calculated captaincy totals.
- Identification of historical periods with incomplete captaincy evidence.

Captaincy coverage must be reported by season and historical period and must not be described as complete unless the evidence supports that claim.

---

### 10.4 Benchmark Validation

Use independently documented benchmark players spanning multiple eras.

Initial examples should include:

- Sir Bobby Charlton.
- Wayne Rooney.
- Ryan Giggs.

Additional examples should be selected to cover different positions, eras, statistical profiles, and source-coverage conditions.

Benchmark checks must document:

- The expected value.
- The source used to establish it.
- The dataset value.
- The comparison rule.
- The result.
- Any known qualification or definition difference.

Benchmarks should not be hard-coded as unquestionable truths without recording their evidence.

### 10.5 Historical Event Validation

Notable events, final appearances, honors, and historical notes require appropriate supporting evidence.

Claims with significant historical importance should receive stronger verification than routine metadata.

### 10.6 Quality Reporting

The project must report, at minimum:

- Number of canonical players.
- Number of players with verified identities.
- Coverage by era.
- Coverage by source.
- Availability of each major metric.
- Proportion of directly observed versus derived values.
- Number of unresolved conflicts.
- Number of records awaiting review.
- Validation failures and warnings.
- Known limitations of the published release.

Completeness must be measured by field and era, not merely by the number of populated rows.

---

## 11. Software Architecture and Reproducibility

The implementation should use a modular pipeline with distinct responsibilities.

Expected logical components include:

1. Source reconnaissance and source adapters.
2. Canonical player inventory.
3. Identity resolution.
4. Raw data extraction.
5. Parsing and normalization.
6. Cross-source reconciliation.
7. Statistical aggregation.
8. Titles and honors association.
9. Historical notes.
10. Validation and quality reporting.
11. Dataset export and publication.

The precise module layout and technology choices should be established in the implementation plan rather than dictated unnecessarily by this requirements document.

### 11.1 Python and Data Models

Python is the preferred implementation language unless reconnaissance identifies a compelling reason to use another language for a specific component.

Pydantic or an equivalent schema-validation system should be considered for enforcing record structure, types, and field constraints.

The project should use explicit models for distinct record types instead of a single universal record with ambiguous fields.

### 11.2 Browser Automation

Playwright or another appropriate browser automation framework may be used when permitted and technically necessary.

Collection components should support:

- Configurable request delays.
- Caching.
- Checkpointing.
- Resumable execution.
- Retry limits.
- Clear logging.
- Structured failure records.
- Source-specific parsing.
- Safe interruption and restart.

The implementation must respect source access restrictions and must not attempt to evade protective controls.

### 11.3 Local Project State

The project should maintain a machine-readable manifest or equivalent state record describing:

- Current project stage.
- Completed stages.
- Inputs and outputs.
- Validation results.
- Unresolved issues.
- Approved next actions.
- Relevant configuration and schema versions.

This state record supports resumability and prevents an agent from confusing partial work with completed work.

### 11.4 Reproducibility

The project should record:

- Software and dependency versions.
- Configuration settings.
- Schema version.
- Data extraction date.
- Transformation rules.
- Validation results.
- Dataset release version.

Where source access is unavailable, downstream processing and validation should still be runnable against preserved, permitted raw observations.

---

## 12. Development and Execution Boundaries

This document defines the complete project requirements. It does not authorize a single agent task to implement the entire project at once.

Development must follow a separate staged execution plan.

### Required Development Principles

1. Each execution task must have a narrow, explicit objective.
2. Each task must specify its inputs and expected outputs.
3. Each task must define acceptance criteria.
4. Tasks must stop at their stated boundaries.
5. Downstream work must not begin until its dependencies have passed their required validation gates.
6. Ambiguous requirements must be reported rather than silently guessed.
7. The agent must not expand scope without approval.
8. Existing working code and validated data must not be overwritten unnecessarily.
9. Major schema or architecture changes must be documented.
10. Each stage must produce evidence of completion.

### Recommended Development Sequence

The separate execution plan should organize work approximately as follows:

1. Project and existing-file inventory.
2. Requirements and schema definition.
3. Source reconnaissance.
4. Canonical player inventory.
5. Player identity resolution.
6. Representative end-to-end pilot.
7. Transfermarkt extraction.
8. StretfordEnd extraction.
9. MUFCInfo extraction.
10. Source reconciliation.
11. Normalization and statistical aggregation.
12. Titles and honors association.
13. International career enrichment.
14. Academy classification.
15. Historical notes and event enrichment.
16. Quality assurance and historical validation.
17. Publication preparation.
18. Final release review.

The sequence may be adjusted when dependencies or source capabilities require it. Any material change must be documented.

The representative pilot should cover multiple eras and demonstrate the full pipeline before broad collection is authorized.

---

## 13. Publication and Open-Source Requirements

The final project should provide usable, well-documented, versioned data files suitable for analysis and redistribution to the extent permitted by the applicable source terms and data rights.

### Expected Deliverables

- Canonical player dataset.
- MUFC seasonal statistics.
- MUFC competition-level statistics.
- MUFC finals and honors.
- MUFC seasonal club captaincy.
- Complete senior international career statistics.
- International honors.
- Historical notes.
- Source and provenance information.
- Data dictionary.
- Methodology and source documentation.
- Data-quality and validation report.
- Versioned release metadata.

### Documentation Requirements

Publication documentation must explain:

- Historical scope.
- Player inclusion criteria.
- Definitions of appearances, starts, minutes, and other metrics.
- Competition normalization.
- Missing-value conventions.
- Derived calculations.
- Academy graduate classification.
- International career scope.
- Source selection and reconciliation.
- Known historical gaps.
- Data-quality limitations.
- Update and release procedures.
- Applicable licensing and redistribution limitations.

The project must not describe the dataset as exhaustive or fully verified unless the supporting evidence warrants that claim.

---

## 14. Risks and Mitigations

### 14.1 Incomplete Historical Records

**Risk:** Older eras may lack minutes, assists, starts, or detailed competition-level records.

**Mitigation:** Preserve available statistics, distinguish missing from zero, use independent historical sources, and report coverage gaps explicitly.

### 14.2 Conflicting Sources

**Risk:** Sources may report different totals because of coverage, definitions, or historical uncertainty.

**Mitigation:** Preserve raw observations, reconcile systematically, document resolution decisions, and maintain a review queue.

### 14.3 Website Access Restrictions

**Risk:** Source sites may limit automated access or change their page structures.

**Mitigation:** Respect access rules, use rate limiting and caching, checkpoint progress, record failures, and design independent source adapters.

### 14.4 Identity Ambiguity

**Risk:** Historical name variants and incomplete metadata may cause false merges or duplicate players.

**Mitigation:** Use canonical IDs, multiple matching attributes, explicit confidence, and manual review for ambiguous identities.

### 14.5 Misleading Cross-Era Comparisons

**Risk:** Modern statistical coverage may create the false impression that older players recorded zero in metrics that were never tracked.

**Mitigation:** Preserve null and not-tracked states, report coverage by era, and document source limitations.

### 14.6 Incorrect Title Associations

**Risk:** A player may be credited with a title simply because they played for the club in the relevant season.

**Mitigation:** Define eligibility rules, use the existing seasonal titles dataset, validate squad associations, and distinguish title membership from actual competition or final participation.

### 14.7 Excessive Agent Scope

**Risk:** The coding agent may attempt multiple complex stages simultaneously, creating tangled code and difficult-to-audit results.

**Mitigation:** Use a separate execution plan, one bounded task at a time, explicit acceptance criteria, checkpoints, and approval gates.

### 14.8 Unverified Narrative Claims

**Risk:** Historical notes may introduce inaccurate or poorly sourced anecdotes.

**Mitigation:** Require source evidence, retain uncertainty, and use stronger verification for significant claims.

---

## 15. Definition of Project Success

The project is successful when it produces a well-documented, reproducible, and historically useful dataset that meets the following standards:

1. The eligible Manchester United player population is established and validated to the extent permitted by available historical evidence.
2. Every player has a stable canonical identity.
3. MUFC club statistics contain only the player's Manchester United performance.
4. International records cover the player's complete senior international career, independently of club affiliation.
5. Playing Time and Game Performance are distinct, consistently defined domains.
6. Titles are associated through documented rules and reusable seasonal title data.
7. Academy graduate status is supported by an explicit classification policy and evidence.
8. Historical notes are meaningful, sourced, and distinguishable from structured statistics.
9. Missing, unknown, derived, and disputed values are not silently conflated.
10. Material source conflicts are resolved or explicitly recorded.
11. Aggregates are reproducible from validated underlying data.
12. Quality and historical coverage are measured and reported.
13. Published datasets, methodology, and data dictionary are versioned and documented.
14. The collection process is resumable and does not require restarting all work after an interruption.
15. Club captaincy is recorded by season, keeps recognized, vice-, and acting captaincy distinct, and discloses its evidence coverage.
16. The repository's staged execution process prevents unapproved scope expansion.

The objective is not to pretend that every historical statistic can be recovered. It is to produce the most reliable and transparent dataset that the available evidence supports.

---

## 16. Final Scope Statement

This project will create a comprehensive historical record of Manchester United players by combining:

- Their individual Manchester United playing time and on-field performance.
- The titles and honors associated with their United careers.
- Their complete senior international playing time, performance, and honors.
- Their Manchester United academy graduate classification.
- Their recognized club captaincy by season.
- Documented historical notes and notable events.

The dataset will cover Newton Heath LYR and Manchester United history through the most recent supported season, while acknowledging that the depth and reliability of historical statistics vary by era.

All data collection, normalization, reconciliation, and publication must preserve source provenance and distinguish documented facts from calculations, missing information, and unresolved uncertainty.

**This specification defines what the project must ultimately deliver. Implementation is governed by the separate staged execution plan (`EXECUTION_PLAN.md`), with explicit dependencies, acceptance criteria, and validation gates.**

---
