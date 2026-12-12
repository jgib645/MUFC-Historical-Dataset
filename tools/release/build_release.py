"""Build the research release in ``release/`` from ``data/published/`` and ``data/review/``.

    python tools/release/build_release.py

The published CSVs stay the single source of truth; every builder under ``tools/``
writes there. This script only reorganises and converts, so it can be rerun at
any time (for example after new wartime player records are added) and produces
the same release from the same inputs.

Output:
    release/<package>/csv/<table>.csv          byte-identical copy of the published CSV
    release/<package>/parquet/<table>.parquet  typed copy (zstd)
    release/research/...                       extracts built by research.py
    release/mufc_dataset.sqlite                every table, typed, with keys and indexes
    release/mufc_dataset.sqlite.gz             the same, gzipped; this is the copy kept in git
    release/manifest.csv                       one row per table: package, rows, key, checksum
    release/notes/                             build reports and per-build READMEs
"""

from __future__ import annotations

import gzip
import hashlib
import re
import shutil
import sqlite3
import sys
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parent))
from packages import OPTIONAL_TABLES, PACKAGES, RESEARCH_PACKAGE, RESEARCH_TABLES  # noqa: E402
import research  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
PUBLISHED = ROOT / "data" / "published"
REVIEW = ROOT / "data" / "review"
OUT = ROOT / "release"
SQLITE_NAME = "mufc_dataset.sqlite"

# Shared keys indexed in SQLite wherever a table has them.
INDEX_KEYS = [
    "match_id", "canonical_player_id", "season_id", "staff_id", "ownership_period_id",
    "opponent_id", "competition_code", "tenure_id", "owner_id", "award_id", "listing_id", "fiscal_year_id",
    "player_id_a", "player_id_b",
]

_INT_RE = re.compile(r"^-?(0|[1-9][0-9]*)$")
_FLOAT_RE = re.compile(r"^-?[0-9]+\.[0-9]+$|^-?(0|[1-9][0-9]*)$")
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _is_text_column(name: str) -> bool:
    """Identifiers, codes and URLs stay text even when every value looks numeric."""
    return (name.endswith(("_id", "_ids", "_code", "_ref", "_url", "_urls", "_marker"))
            or name in {"season", "fiscal_year"})


def column_type(name: str, values: pd.Series) -> str:
    """One of: string, boolean, int, float, date."""
    if _is_text_column(name):
        return "string"
    present = values[values != ""]
    if present.empty:
        return "string"
    uniq = set(present.unique())
    if uniq <= {"true", "false"}:
        return "boolean"
    if all(_INT_RE.match(v) for v in uniq):
        return "int"
    if all(_FLOAT_RE.match(v) for v in uniq):
        return "float"
    if all(_DATE_RE.match(v) for v in uniq):
        try:
            pd.to_datetime(present, format="%Y-%m-%d", errors="raise")
            return "date"
        except (ValueError, OverflowError):
            return "string"
    return "string"


def typed_frame(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, str]]:
    """Convert an all-text frame (empty string = no value) to nullable typed columns."""
    out, types = {}, {}
    for c in df.columns:
        s = df[c].astype("string").fillna("")
        kind = column_type(c, s)
        types[c] = kind
        blank = s == ""
        if kind == "boolean":
            out[c] = s.map({"true": True, "false": False}).astype("boolean")
        elif kind == "int":
            out[c] = pd.to_numeric(s.mask(blank), errors="raise").astype("Int64")
        elif kind == "float":
            out[c] = pd.to_numeric(s.mask(blank), errors="raise").astype("Float64")
        elif kind == "date":
            out[c] = pd.to_datetime(s.mask(blank), format="%Y-%m-%d").dt.date
        else:
            out[c] = s.mask(blank)
    return pd.DataFrame(out), types


def as_text_frame(df: pd.DataFrame) -> pd.DataFrame:
    """Research tables come out of Python with None/ints/bools; normalise to published CSV style."""
    def cell(v):
        if v is None or (isinstance(v, float) and pd.isna(v)) or v is pd.NA:
            return ""
        if isinstance(v, bool):
            return "true" if v else "false"
        return str(v)
    return df.astype(object).apply(lambda col: col.map(cell))


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_csv(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8")


SQL_TYPES = {"string": "TEXT", "boolean": "INTEGER", "int": "INTEGER", "float": "REAL", "date": "TEXT"}


def write_sqlite(con: sqlite3.Connection, name: str, typed: pd.DataFrame, types: dict, key: list[str]):
    cols = ", ".join(f'"{c}" {SQL_TYPES[types[c]]}' for c in typed.columns)
    pk = f', PRIMARY KEY ({", ".join(chr(34) + k + chr(34) for k in key)})' if key else ""
    con.execute(f'CREATE TABLE "{name}" ({cols}{pk})')

    def conv(v, kind):
        if v is None or v is pd.NA or (isinstance(v, float) and pd.isna(v)):
            return None
        if kind == "boolean":
            return int(bool(v))
        if kind == "int":
            return int(v)
        if kind == "float":
            return float(v)
        if kind == "date":
            return v.isoformat()
        return str(v)

    kinds = [types[c] for c in typed.columns]
    rows = ([conv(v, k) for v, k in zip(rec, kinds)] for rec in typed.itertuples(index=False, name=None))
    marks = ", ".join("?" * len(typed.columns))
    con.executemany(f'INSERT INTO "{name}" VALUES ({marks})', rows)
    for k in INDEX_KEYS:
        if k in typed.columns and key != [k]:
            con.execute(f'CREATE INDEX "ix_{name}_{k}" ON "{name}" ("{k}")')


def main() -> int:
    sources = {p.stem: p for p in sorted(PUBLISHED.glob("*.csv"))}
    sources.update({p.stem: p for p in sorted(REVIEW.glob("*.csv"))})
    mapped = {t: pkg for pkg, spec in PACKAGES.items() for t in spec["tables"]}
    unmapped = sorted(set(sources) - set(mapped))
    missing = sorted(set(mapped) - set(sources) - OPTIONAL_TABLES)
    if unmapped or missing:
        if unmapped:
            print("Not assigned to a package in tools/release/packages.py:", ", ".join(unmapped))
        if missing:
            print("Listed in packages.py but not found:", ", ".join(missing))
        return 1

    if OUT.exists():
        for child in OUT.iterdir():
            if child.name in PACKAGES or child.name in {"research", "notes", SQLITE_NAME, f"{SQLITE_NAME}.gz", "manifest.csv", "TABLES.md"}:
                shutil.rmtree(child) if child.is_dir() else child.unlink()
    OUT.mkdir(exist_ok=True)
    db_path = OUT / SQLITE_NAME
    con = sqlite3.connect(db_path)
    con.execute("PRAGMA journal_mode = OFF")
    con.execute("PRAGMA page_size = 4096")

    manifest = []
    frames = {}
    problems = []

    def emit(pkg: str, name: str, text_df: pd.DataFrame, key: list[str], csv_src: Path | None):
        csv_dir, pq_dir = OUT / pkg / "csv", OUT / pkg / "parquet"
        csv_dir.mkdir(parents=True, exist_ok=True)
        pq_dir.mkdir(parents=True, exist_ok=True)
        csv_path = csv_dir / f"{name}.csv"
        if csv_src is not None:
            shutil.copyfile(csv_src, csv_path)
        else:
            text_df.to_csv(csv_path, index=False, lineterminator="\n", encoding="utf-8")
        if key and text_df.duplicated(key).any():
            problems.append(f"{name}: key {key} is not unique; stored without a primary key")
            key = []
        typed, types = typed_frame(text_df)
        pq.write_table(pa.Table.from_pandas(typed, preserve_index=False),
                       pq_dir / f"{name}.parquet", compression="zstd")
        write_sqlite(con, name, typed, types, key)
        manifest.append({
            "package": pkg, "table": name, "rows": len(text_df), "columns": len(text_df.columns),
            "primary_key": " + ".join(key), "csv_path": str(csv_path.relative_to(OUT)),
            "parquet_path": str((pq_dir / f"{name}.parquet").relative_to(OUT)),
            "csv_sha256": sha256(csv_path),
        })

    for pkg, spec in PACKAGES.items():
        for name, key in spec["tables"].items():
            if name not in sources:
                print(f"Skipped {name}: not built yet (optional)")
                continue
            df = read_csv(sources[name])
            frames[name] = df
            emit(pkg, name, df, list(key), sources[name])

    for name, df in research.build(frames).items():
        emit("research", name, as_text_frame(df), list(RESEARCH_TABLES[name]), None)

    # Convenience views.
    con.execute('CREATE VIEW official_matches AS SELECT * FROM mufc_matches WHERE counts_as_competitive = 1')
    con.execute('CREATE VIEW match_model_official AS SELECT * FROM match_model WHERE counts_as_competitive = 1')

    man = pd.DataFrame(manifest)
    pkg_meta = {**{k: v for k, v in PACKAGES.items()}, "research": RESEARCH_PACKAGE}
    man.insert(1, "package_title", man.package.map(lambda p: pkg_meta[p]["title"]))
    man.to_csv(OUT / "manifest.csv", index=False, lineterminator="\n")
    man_typed, man_types = typed_frame(man.astype(str))
    write_sqlite(con, "_manifest", man_typed, man_types, ["table"])
    con.commit()
    con.execute("VACUUM")
    con.close()
    # The repository carries the gzipped copy (the raw file is over GitHub's 50 MB
    # warning size); mtime=0 keeps the archive byte-stable across rebuilds.
    with db_path.open("rb") as src, gzip.GzipFile(
            filename=SQLITE_NAME, mode="wb", fileobj=(OUT / f"{SQLITE_NAME}.gz").open("wb"),
            compresslevel=9, mtime=0) as dst:
        shutil.copyfileobj(src, dst)

    lines = ["# Release tables", "",
             "Generated by `tools/release/build_release.py` from `manifest.csv`; do not edit by hand.", ""]
    for pkg, group in man.groupby("package", sort=False):
        meta = pkg_meta[pkg]
        lines += [f"## {meta['title']} (`{pkg}/`)", "", meta["description"], "",
                  "| Table | Rows | Columns | Primary key |", "|---|---:|---:|---|"]
        lines += [f"| `{r.table}` | {r.rows:,} | {r.columns} | {r.primary_key or '(none)'} |"
                  for r in group.itertuples()]
        lines.append("")
    (OUT / "TABLES.md").write_text("\n".join(lines), encoding="utf-8")

    notes = OUT / "notes"
    notes.mkdir(exist_ok=True)
    for p in sorted(PUBLISHED.iterdir()):
        if p.suffix in {".md", ".json"}:
            shutil.copyfile(p, notes / p.name)

    for p in problems:
        print("WARNING:", p)
    print(f"{len(man)} tables, {int(man.rows.sum()):,} rows -> {OUT.relative_to(ROOT)}/ "
          f"(SQLite {db_path.stat().st_size / 1e6:.1f} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
