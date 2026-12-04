# Review notes — Spec and Execution Plan

## 1. Why the agent read everything

The plan told it to. `EXECUTION_PLAN.md` §4 step 1 said "Read `Spec.md` and this execution plan", and the §9 task-prompt template began the same way. Together the two files are about 25,000 tokens, so a 32K context cannot hold them plus the system prompt and tool output. This is the main thing I fixed. A standing instruction file in your harness may say the same; if you have one, replace it with the new `AGENTS.md`.

## 2. What you are getting

```
AGENTS.md                  short standing rules (about 45 lines)
PROJECT_STATE.md           seeded from the audit
docs/SPEC.md               cleaned, renumbered, captaincy made consistent
docs/EXECUTION_PLAN.md     cleaned, reading rules fixed, per-stage "Spec sections to read"
docs/INDEX.md              section -> line ranges for both documents
tools/make_index.py        regenerates INDEX.md after any edit
```

Renames: `Spec.md` -> `docs/SPEC.md`; `OPENCODE_EXECUTION_PLAN.md` -> `docs/EXECUTION_PLAN.md`. "OpenCode" is replaced by "the agent" everywhere.

The files are not much shorter (about 4% less text). The saving comes from the index and the per-stage reading lists: a typical stage now reads 2K-6K tokens of documents instead of 25K.

## 3. Formatting repairs (no meaning changed)

- Removed the export artifacts: every `*`, `-`, backtick, `.`, `>` and `|` had a stray backslash, headings were wrapped in bold (`**## 1.**`), and every line was separated by a blank line.
- Fixed a garbled character sequence in the plan's task template (`&#x4E;UMBE&#x52;` -> `[NUMBER]`).

## 4. Substantive edits (please confirm)

**SPEC.md**
- Renumbered duplicate headings: second §5.5 is now §5.6, and Source Reconnaissance is §5.7; second §10.3 is now §10.4, with Historical Event Validation §10.5 and Quality Reporting §10.6.
- Added `mufc_seasonal_captaincy.csv` to the §4.1 published-datasets table. It was defined in §2.7 but missing from the list.
- Captaincy added where the other domains already appear: §13 Expected Deliverables, §15 Success criteria (new item 15; the old 15 is now 16), §16 Final Scope.
- §5.5 now points to §5.7 so the two reconnaissance sections read as one process.

**EXECUTION_PLAN.md**
- §4 step 1 and §9 template: read `AGENTS.md`, `PROJECT_STATE.md`, and only the current stage plus its listed Spec sections.
- Every stage has a "Spec sections to read" line.
- Rule 7 and the separate Firecrawl section are merged into one tool-neutral rule (the Firecrawl wording assumed OpenCode's setup).
- Stage 0: also identify stray files and version-control status, recommending but not performing changes, and no moving or renaming files.
- Stage 1: split into passes (shared conventions, club domains, international/academy/notes, captaincy). Added Part 1B, schema implementation, after the dictionary is approved. **The original plan had no stage that builds the typed models**, although Spec §11.1 requires them.
- Completion report capped at about 60 lines; added a note to split stages when context fills up.

## 5. Corrections to the audit and to my earlier advice

- **Academy field:** the audit called `mufc_academy_graduate: Optional[bool]` the wrong shape. Spec §2.5 specifies exactly true / false / null, so the field is fine. What is missing is the classification policy and evidence fields.
- **"Honours" wording:** the audit could not find it in the spec. The domain is §2.3 "Titles Won", and the plan's Stage 11 names the outputs `mufc_honors.csv` and `mufc_finals.csv`. Question G5 is answered.
- **Stage numbering:** the audit treated "Stage 3+" as pilot collection. In the plan, Stage 3 is the canonical player inventory and the pilot is Stage 5.
- **Order of work:** the audit's "Stage 1 completion and foundation repair" and my steps 4-6 (extend `models.py` with captaincy and other domains) put code before the data dictionary. The plan requires the dictionary first and also expects a Stage 0 `PROJECT_INVENTORY.md`, which nobody has produced. My steps 1-2 (git baseline, `PROJECT_STATE.md`) are still fine. The `KNOWN_ZERO` fix moves to Part 1B.

## 6. Things I noticed but did not change

- Spec §11.3 asks for a machine-readable state manifest; the plan uses only `PROJECT_STATE.md`. Either add a small JSON file or accept the markdown file as "equivalent".
- Stage 5 (pilot) asks for a lot: all domains plus six captaincy scenarios. Consider authorizing it in two parts.
- Spec §2.3 says a seasonal titles dataset already exists. The audit did not find it in this repository.
- The spec's benchmark players (Charlton, Rooney, Giggs) are fine, but §10.4 says the expected values need documented sources; that work belongs to Stage 15.

## 7. Revised order of work

1. Baseline: `git init`, `.gitignore`, snapshot commit; then drop in these files and commit.
2. Stage 0: write `docs/PROJECT_INVENTORY.md` (reuse the audit; locate the titles dataset; classify captaincy work).
3. Stage 1, pass 1 to 4: data dictionary, reviewed after each pass.
4. Stage 1B: consolidate the schema, fix the minutes bug, pin dependencies, tests.
5. Stage 2 only after you have reviewed scraping terms.

## 8. Questions for you

1. Where is the existing seasonal titles dataset?
2. Are you happy with the renames and the `docs/` layout?
3. Do you approve the substantive edits in §4 (especially the captaincy additions to §4.1, §13, §15 and §16)?
