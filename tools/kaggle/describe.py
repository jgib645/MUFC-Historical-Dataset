"""Kaggle "About this file" text: a description for every release table and its columns.

Table text comes from the dataset index in docs/DATA_DICTIONARY.md (Part 1, section 4) where a
table is listed there, otherwise from its package description in tools/release/packages.py.
Column text comes from the field tables ("| `column` | ... |") in the data dictionary and the
per-build READMEs in release/notes/: first from a section whose heading names the table, then
from any definition of the same column name. Columns with no written definition get none.
"""
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "release"))
from packages import PACKAGES  # noqa: E402

MAX_TABLE, MAX_COL = 900, 280

# Tables the documents above do not describe in one line.
TABLE_TEXT = {
    "mufc_match_appearances": "One row per player per match: who started or came on, minutes played, goals and cards, linked to mufc_matches and mufc_players.",
    "mufc_match_winning_goals": "One row per United win: which goal won the match (the goal that put United one ahead of the opponent's final total) and who scored it.",
    "mufc_wartime_scorers": "Scorers in wartime matches (1915-1919 and 1939-1946), which have no line-ups, linked to player records where the identity is clear.",
    "mufc_player_of_the_match": "Player of the match awards in finals and other matches where a source names one.",
    "mufc_wartime_players": "Wartime-only guest players: records for players who appeared for United only in wartime matches, with how sure the identification is.",
    "player_source_identities": "Each player's id and page URL at the source sites (MUFCInfo), for tracing a record back to its source.",
    "mufc_player_transfers": "Player movements: signings, sales, loans, free transfers and academy promotions, with fees in GBP (nominal) where reported.",
    "mufc_player_wages": "Player wages where a source states one (GBP per week, nominal).",
    "mufc_player_winning_goals": "Per player: match-winning goals, 1-0 winners, winning penalties, extra-time and last-minute winners, and shootout winning kicks.",
    "mufc_individual_awards": "Individual awards won by United players and staff (Ballon d'Or, PFA, FWA, Premier League monthly awards, club Player of the Year and more), including placings where recorded.",
    "mufc_award_types": "One row per award: name, awarding body, level, category and the years it has existed.",
    "mufc_award_coverage": "Per award and season: whether the winners list was checked and how many United records it holds, so a missing award can be told apart from an unchecked one.",
    "external_player_season_stats": "Player season statistics as a second source (Wikipedia) reports them, kept beside the MUFCInfo figures for comparison. MUFCInfo is the primary source.",
    "early_season_player_totals": "Player appearance and goal totals for early Newton Heath seasons where match line-ups are missing.",
    "staff_roles": "Reference list of staff role codes (manager, assistant manager, coaches, executives) and their groups.",
    "mufc_seasons": "One row per season from 1880-81: season type (regular, wartime, abandoned, in progress) and dates.",
    "mufc_club_identities": "The club's names: Newton Heath LYR, Newton Heath and Manchester United, with dates.",
    "mufc_club_events": "Dated events in club history (name change, ground moves, the Munich air disaster, takeovers and more).",
    "mufc_club_event_players": "Players linked to club events, with how each was involved.",
    "grounds": "Grounds the club has played home matches at.",
    "ground_names": "Names each ground has had, with dates.",
    "mufc_home_grounds": "Which ground was home, and when, including temporary homes (Maine Road after the Second World War).",
    "competitions": "Reference list of competition codes: league, cups, European and other competitions, with their category and whether they count as official.",
    "nations": "Reference list of nation codes.",
    "teams": "Reference list of club teams (first team, reserves, academy age levels, women's team).",
    "early_matches_overlap": "Comparison of early Newton Heath matches (1880-1902) between the match register and Wikipedia, with what was done about each difference.",
    "wartime_matches_overlap": "Comparison of wartime matches between the match register and Wikipedia.",
    "captaincy_conflicts": "Seasons where MUFCInfo and Wikipedia name a different club captain. MUFCInfo is used.",
    "death_date_conflicts": "Players whose date of death differs between MUFCInfo and Wikipedia.",
    "match_date_conflicts": "Matches where sources disagree on a date or other field, with the value used and why.",
    "wiki_comparison": "Player seasons where MUFCInfo and Wikipedia appearance or goal figures differ.",
    "player_nodes": "One row per player: node attributes for the player networks (position, nationality, birth date, first and last season, appearances).",
    "manager_nodes": "One row per manager: node attributes for the player-manager network (matches in charge, first and last match).",
}
DOCS = [ROOT / "docs" / "DATA_DICTIONARY.md", *sorted((ROOT / "release" / "notes").glob("*.md")),
        ROOT / "release" / "README.md"]
DATASET_NO = {}


def clean(s, n):
    s = re.sub(r"[Dd]ataset (\d+)", lambda m: DATASET_NO.get(m.group(1), m.group(0)), s)
    s = s.replace("FK →", "Links to").replace("→", "to")
    s = re.sub(r"\s*\((?:[^()]*?(?:Part \d|SPEC|§|P-\d|U-\d|D-\d)[^()]*)\)", "", s)
    s = re.sub(r"(?:SPEC )?§[\d.–-]+\s*", "", s)
    s = re.sub(r"\b[PUD]-\d+[a-z]?(?:-\d+)*(?: ruling)?,?\s*", "", s)
    s = re.sub(r"\s+([.,;])", r"\1", s)
    s = re.sub(r"[Dd]ataset-(\d+)", lambda m: DATASET_NO.get(m.group(1), m.group(0)), s)
    s = re.sub(r",?\s*(?:assigned per|follows|following|per) the(?: same)?(?: owner)?(?: ruling)?(?=[.;,])", "", s)
    s = re.sub(r"(^|[.;]\s*)[^.;:]*:\s*\.", r"\1", s)
    s = re.sub(r"\s+", " ", s.replace("`", "").replace("**", "")).strip(" |")
    return s if len(s) <= n else s[: n - 1].rsplit(" ", 1)[0] + "…"


def cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def field_text(head, row):
    """Pick the most useful cells of a field-table row: meaning/notes/rules, with the type."""
    h = [c.lower() for c in head]
    pick = []
    for want in ("meaning", "notes", "validation rules", "rules", "description", "defined in"):
        for i, c in enumerate(h):
            if c.startswith(want) and i < len(row) and row[i] and row[i] not in pick:
                pick.append(row[i])
    if not pick and len(row) > 1:
        pick = [row[-1] or row[1]]
    typ = row[h.index("type")] if "type" in h and h.index("type") < len(row) else ""
    text = " ".join(pick)
    if typ and typ.lower() not in text.lower():
        text = f"{typ}. {text}"
    return text


def parse(tables):
    by_table, any_col, table_desc = {}, {}, {}
    for doc in DOCS:
        if not doc.exists():
            continue
        lines = doc.read_text(encoding="utf-8").split("\n")
        scope, head = [], None
        for line in lines:
            if line.startswith("#"):
                ds = re.search(r"[Dd]ataset (\d+)\b.*?`([a-z_]+)\.csv`", line) or \
                    re.search(r"`([a-z_]+)\.csv`.*?[Dd]ataset (\d+)\b", line)
                if ds:
                    no, name = ds.groups() if ds.group(1).isdigit() else ds.groups()[::-1]
                    DATASET_NO.setdefault(no, name)
                scope = [t for t in tables if re.search(rf"\b{t}(\.csv)?\b", line)]
                head = None
                continue
            if not line.startswith("|"):
                head = None
                continue
            row = cells(line)
            if set(line) <= set("|-: "):
                continue
            if head is None:
                head = row
                continue
            # dataset index rows: | n | `table.csv` | description | ...
            for c_i, c in enumerate(row[:3]):
                mm = re.fullmatch(r"`([a-z_]+)\.csv`", c)
                if mm and c_i + 1 < len(row):
                    if c_i == 1 and row[0].isdigit():
                        DATASET_NO.setdefault(row[0], mm.group(1))
                    if mm.group(1) in tables:
                        table_desc.setdefault(mm.group(1), row[c_i + 1])
            mm = re.fullmatch(r"`([a-z_0-9]+)`", row[0])
            if mm and head[0].lower() == "table" and mm.group(1) in tables and len(row) > 1:
                extra = row[2] if len(row) > 2 and head[2].lower() not in {"key", "rows"} else ""
                one = row[1] if head[1].lower().startswith("one row") else ""
                text = (f"One row is {one[0].lower() + one[1:]}. " if one else row[1] + ". ") + extra
                table_desc.setdefault(mm.group(1), text)
            names = re.findall(r"`([a-z_0-9]+)`", row[0])
            if not names or re.sub(r"`[a-z_0-9]+`|,|\band\b|\s", "", row[0]) or \
                    not head[0].lower().startswith(("field", "column")):
                continue
            text = field_text(head, row)
            if not text:
                continue
            for col in names:
                for t in scope:
                    by_table.setdefault(t, {}).setdefault(col, text)
                if not text.startswith(("As in", "From ")):
                    any_col.setdefault(col, text)
    return by_table, any_col, table_desc


def resources():
    man = pd.read_csv(ROOT / "release" / "manifest.csv")
    tables = set(man.table)
    by_table, any_col, table_desc = parse(tables)
    pkg_of = {t: p for p, meta in PACKAGES.items() for t in meta["tables"]}
    out = []
    for r in man.itertuples():
        pkg = PACKAGES.get(r.package) or PACKAGES.get(pkg_of.get(r.table, ""), {})
        base = TABLE_TEXT.get(r.table) or table_desc.get(r.table) or f"{r.package_title}: {pkg.get('description', '')}"
        base = clean(base, MAX_TABLE - 200).rstrip(" .")
        base = base[:1].upper() + base[1:] + "."
        key = r.primary_key if isinstance(r.primary_key, str) and r.primary_key else "none (list of observations)"
        desc = (f"{base} Package: {r.package}. {r.rows:,} rows. Key: {key}. "
                "Blank values have a matching _status column; unknown is never stored as zero. "
                "Full definitions: DATASHEET.md and docs/DATA_DICTIONARY.md on GitHub.")
        cols = pd.read_csv(ROOT / "release" / r.csv_path, nrows=0).columns
        fields = []
        for c in cols:
            text = by_table.get(r.table, {}).get(c) or any_col.get(c)
            if not text and c.endswith("_status") and c[:-7] in cols:
                text = f"Value state of {c[:-7]} (known, unknown, not_tracked, not_applicable, calculated, disputed ...)."
            if not text and c.endswith("_status"):
                text = f"Value state of {c[:-7]} (known, unknown, not_tracked, not_applicable, calculated, disputed ...)."
            if not text and c.endswith("_precision") and c[:-10] in cols:
                text = f"Precision of {c[:-10]}: exact, or at_least for a lower bound."
            f = {"name": c}
            if text:
                f["description"] = clean(text, MAX_COL)
            fields.append(f)
        out.append({"path": f"{r.table}.csv", "description": desc, "schema": {"fields": fields}})
    return out


if __name__ == "__main__":
    res = resources()
    n = sum(len(r["schema"]["fields"]) for r in res)
    d = sum(1 for r in res for f in r["schema"]["fields"] if "description" in f)
    print(f"{len(res)} files, {d} of {n} columns described")
    for r in res[:3]:
        print(r["path"], "|", r["description"][:200])
        for f in r["schema"]["fields"][:4]:
            print("   ", f)
