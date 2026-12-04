"""Regenerate docs/INDEX.md (section -> line ranges) for SPEC.md and EXECUTION_PLAN.md.
Run from the repo root:  python tools/make_index.py
Re-run after editing either document so the line numbers stay correct."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"

def rows(path, maxlevel=3):
    lines = path.read_text(encoding="utf-8").split("\n")
    heads = []
    for i, l in enumerate(lines):
        m = re.match(r"^(#{1,6})\s+(.*)", l)
        if m:
            heads.append((i + 1, len(m.group(1)), m.group(2).strip()))
    out = []
    for n, (ln, lvl, title) in enumerate(heads):
        if lvl > maxlevel or lvl < 2:
            continue
        end = len(lines)
        for ln2, lvl2, _ in heads[n + 1:]:
            if lvl2 <= lvl:
                end = ln2 - 1
                break
        out.append((lvl, title, ln, end))
    return out

def table(path):
    t = ["| Section | Lines |", "|---|---|"]
    for lvl, title, a, b in rows(path):
        pad = "" if lvl == 2 else "- "
        t.append(f"| {pad}{title} | {a}-{b} |")
    return "\n".join(t)

parts = [
    "# INDEX — where to read",
    "",
    "Never read `SPEC.md` or `EXECUTION_PLAN.md` in full. Look up the section here and read only that line range "
    "(use your file-read tool's line-range option). Each stage in `EXECUTION_PLAN.md` lists the `SPEC.md` sections it needs. "
    "If a range looks wrong, the files changed: regenerate this index with `python tools/make_index.py`.",
    "",
    "## SPEC.md",
    "",
    table(DOCS / "SPEC.md"),
    "",
    "## EXECUTION_PLAN.md",
    "",
    table(DOCS / "EXECUTION_PLAN.md"),
    "",
]
(DOCS / "INDEX.md").write_text("\n".join(parts), encoding="utf-8")
print("wrote", DOCS / "INDEX.md")
