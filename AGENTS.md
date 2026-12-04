# AGENTS.md — Standing instructions

Project: build the historical Manchester United player dataset (Newton Heath LYR to present) in small, verified stages. **One authorized stage per task. Stop at the stage boundary.**

## Files

| File | Purpose |
|---|---|
| `docs/SPEC.md` | Authoritative requirements (what to deliver) |
| `docs/EXECUTION_PLAN.md` | Stage definitions, rules, completion report format |
| `docs/INDEX.md` | Section-to-line-range map for both documents |
| `PROJECT_STATE.md` | Current stage, statuses, open decisions (update at the end of every stage) |
| `docs/PROJECT_INVENTORY.md` | Created in Stage 0 |
| `docs/DATA_DICTIONARY.md` | Created in Stage 1 |

## Reading rules (most important)

1. **Never read `SPEC.md` or `EXECUTION_PLAN.md` in full.** Together they are about 25,000 tokens.
2. Read in this order: this file, `PROJECT_STATE.md`, `docs/INDEX.md`, then the authorized stage's section of `EXECUTION_PLAN.md`, then only the `SPEC.md` sections that stage lists under "Spec sections to read".
3. Use your file-read tool's line-range option with the numbers in `docs/INDEX.md`. If a range looks wrong, find headings with a search tool or run `python tools/make_index.py`.
4. Do not copy document text into your plans or replies. Cite section numbers instead.

## Operating rules (summary; `docs/EXECUTION_PLAN.md` §3 controls)

- Work only on the authorized stage. Do not start the next one.
- Inspect before changing. Do not assume the directory is empty.
- Do not delete, move, or overwrite existing files or data without approval.
- No scope creep: no extra features, sources, metrics, or dependencies without approval.
- Never invent players, statistics, URLs, honors, or test results.
- Respect source access rules. Do not bypass CAPTCHAs, logins, or anti-bot protection. No scraping unless the stage authorizes it.
- Unknown is not zero. Keep zero, unknown, not tracked, not applicable, calculated, and disputed values distinct.
- Report only tests you actually ran: passed, failed, not run, or blocked.
- If a prerequisite is missing or a requirement is ambiguous, stop and report it. Do not guess.
- At the end: update `PROJECT_STATE.md`, give the completion report (under 60 lines), say that execution has stopped, and wait.

## Working notes for a local model

- Keep reasoning brief. Plan in about 10 lines, then act. Do not restate this file or the specification.
- Do one step at a time and show the check result before moving on.
- Commit after each completed step once version control exists.
- Run tests with `pytest tests/` from the repo root, never bare `pytest`, until stray root-level `test_*.py` files are cleaned up.
- This is a Windows machine. Check which shell tools exist before relying on `grep` or `sed`.
- If your output is cut off or context is filling up, stop, record where you are in `PROJECT_STATE.md`, and report. Do not restart by re-reading everything.
- Do not install dependencies without approval.

## End-of-run verification (every task)

After committing, and before the final report, run these and paste the raw output:

  chcp 65001
  git status --short
  git log --oneline -3
  git show --stat HEAD

Then run any task-specific check the prompt lists. Rules:
- Quote commit hashes only from this output. Never from memory.
- Compare the files in `git show --stat HEAD` to the files the task allowed. If an extra file
  changed, or an allowed file is missing, say so.
- If `git status --short` is not empty, say what is uncommitted and why.
- A requested item counts as "done" only if the check output supports it. Otherwise report it as
  "not verified".
- Keep the final report within the length the prompt gives. Do not restate earlier reports.
