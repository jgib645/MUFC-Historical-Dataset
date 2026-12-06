"""Fill calculable statistics in the player stats tables (owner request 2026-12-06).

Run after every builder that writes mufc_competition_stats.csv / mufc_seasonal_stats.csv (MUFCInfo build,
tools/fixes, wartime players) and after tools/winning_goals, and before tools/release.

Usage: python tools/calculated_stats/fill_calculated.py [PUBLISHED_DIR]

Only values our own published data supports are filled; MUFCInfo values are never changed. Fields:

* clean_sheets, goals_conceded (GK_FROM_LINEUP_AND_SCORE_v1): goalkeepers only (position_group =
  goalkeeper); outfield players are not_applicable. Per match, a goalkeeper who played the whole match is
  charged every opponent goal. When the goalkeeper changed during a match, opponent goals are split by the
  minutes in opponent_scorers; if any minute is missing the match is unknown. A clean sheet goes to a
  goalkeeper who was on the pitch for at least 60 minutes of a match United did not concede in.
  Matches with no identified goalkeeper, two starting goalkeepers, or a goalkeeper sent off while
  goals were conceded are unknown. A row with any unknown match is `partial` (sum of the known matches).
* winning_goals (WINNING_GOALS_FROM_MATCH_TABLE_v1): from mufc_match_winning_goals.csv, normal or extra
  time only (shootout kicks excluded). Where a match's winning goal is ambiguous and the player scored in
  it, the count is `at_least`.
* penalties_missed, penalties_saved, penalties_taken (PENALTY_EVENTS_FROM_MATCH_NOTES_v1): from the
  hand-checked penalty_events.csv (each line is a MUFCInfo match note). MUFCInfo does not record every
  miss, so these are `at_least`. penalties_taken = penalties_scored + penalties_missed. Rows with no
  recorded event stay not_tracked; penalties_saved is not_applicable for outfield players.
"""
import collections
import csv
import os
import re
import sys
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from src.schema.sources import SourceObservation  # noqa: E402
from src.schema.stats import CompetitionStats, SeasonalStats  # noqa: E402

PUB = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "data", "published")
HERE = os.path.dirname(os.path.abspath(__file__))
RULES = {"GK_FROM_LINEUP_AND_SCORE_v1", "WINNING_GOALS_FROM_MATCH_TABLE_v1", "PENALTY_EVENTS_FROM_MATCH_NOTES_v1"}
FIELDS = ("clean_sheets", "goals_conceded", "winning_goals", "penalties_missed", "penalties_saved", "penalties_taken")
RETRIEVED = "2026-12-07T00:00:00Z"
REPORT = collections.defaultdict(list)


def read(name):
    with open(os.path.join(PUB, name), encoding="utf-8") as f:
        rd = csv.DictReader(f)
        return rd.fieldnames, list(rd)


def write(name, fields, rows):
    path = os.path.join(PUB, name)
    with open(path, "rb") as f:   # keep the file's existing line endings
        eol = "\r\n" if b"\r\n" in f.readline() else "\n"
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator=eol)
        w.writeheader()
        w.writerows(rows)


def fold(s):
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()


def minutes_of(scorers):
    """Opponent goal minutes in order; None for a goal without a minute."""
    out = []
    for part in re.findall(r"(\?\?|\d+)'(?:\s*\+\s*\d+'?)?", scorers or ""):
        out.append(None if part == "??" else int(part))
    return out


_, players = read("mufc_players.csv")
GK = {p["canonical_player_id"] for p in players if p["position_group"] == "goalkeeper"}
NAME = {p["canonical_player_id"]: p["display_name"] for p in players}
_, matches = read("mufc_matches.csv")
MATCH = {m["match_id"]: m for m in matches}
BY_DATE = collections.defaultdict(list)
for m in matches:
    BY_DATE[m["match_date"]].append(m)
_, apps = read("mufc_match_appearances.csv")
APPS = collections.defaultdict(list)
for a in apps:
    APPS[a["match_id"]].append(a)

# per (player, season, competition): {field: [known_sum, unknown_matches, at_least]}
acc = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0, False]))


def key(a):
    return (a["canonical_player_id"], a["season_id"], a["competition_code"])


# --- goalkeepers -----------------------------------------------------------------------------------
for mid, lineup in APPS.items():
    m = MATCH.get(mid)
    keepers = [a for a in lineup if a["canonical_player_id"] in GK]
    if not keepers:
        continue
    og = int(m["opponent_goals"]) if m and m["opponent_goals"] != "" else None
    starters = [a for a in keepers if a["role"] == "starter"]
    unknown = og is None or len(starters) != 1 or len(keepers) > 2
    if unknown:
        REPORT["gk_match_unknown"].append(mid)
        for a in keepers:
            for f in ("clean_sheets", "goals_conceded"):
                acc[key(a)][f][1] += 1
        continue
    st = starters[0]
    sub = next((a for a in keepers if a["role"] == "substitute"), None)
    if sub is None:
        if st["sent_off"] == "true" and og > 0:
            REPORT["gk_sent_off_unknown"].append(mid)
            for f in ("clean_sheets", "goals_conceded"):
                acc[key(st)][f][1] += 1
            continue
        acc[key(st)]["goals_conceded"][0] += og
        acc[key(st)]["clean_sheets"][0] += 1 if og == 0 and st["sent_off"] != "true" else 0
        continue
    on = int(sub["sub_on_minute"]) if sub["sub_on_minute"] else None
    mins = minutes_of(m["opponent_scorers"])
    if og == 0:
        for a, played in ((st, on), (sub, (int(sub["minutes"]) if sub["minutes"] else None))):
            if played is None:
                acc[key(a)]["clean_sheets"][1] += 1
            else:
                acc[key(a)]["clean_sheets"][0] += 1 if played >= 60 else 0
            acc[key(a)]["goals_conceded"][0] += 0
        continue
    if on is None or len(mins) != og or None in mins:
        REPORT["gk_change_split_unknown"].append(mid)
        for a in (st, sub):
            for f in ("clean_sheets", "goals_conceded"):
                acc[key(a)][f][1] += 1
        continue
    acc[key(st)]["goals_conceded"][0] += sum(1 for x in mins if x <= on)
    acc[key(sub)]["goals_conceded"][0] += sum(1 for x in mins if x > on)
    for a in (st, sub):
        acc[key(a)]["clean_sheets"][0] += 0

# --- winning goals ---------------------------------------------------------------------------------
_, wg = read("mufc_match_winning_goals.csv")
for r in wg:
    mid = r["match_id"]
    if r["canonical_player_id"] and r["winning_goal_type"] != "penalty_shootout" and r["winning_goal_status"] in (
            "determined", "scorer_determined_minute_unknown"):
        acc[(r["canonical_player_id"], r["season_id"], r["competition_code"])]["winning_goals"][0] += 1
    elif r["winning_goal_status"] in ("ambiguous_order", "unknown") or (
            r["winning_goal_status"] == "scorer_determined_minute_unknown" and not r["canonical_player_id"]):
        for a in APPS.get(mid, []):
            if int(a["goals"] or 0) > 0:
                acc[key(a)]["winning_goals"][2] = True

# --- penalty events from match notes ---------------------------------------------------------------
with open(os.path.join(HERE, "penalty_events.csv"), encoding="utf-8") as f:
    events = list(csv.DictReader(f))
for e in events:
    ms = BY_DATE.get(e["match_date"], [])
    want = fold(e["player"]).split()
    hits = [a for m in ms for a in APPS.get(m["match_id"], [])
            if all(re.search(r"\b" + re.escape(t) + r"\b", fold(NAME[a["canonical_player_id"]])) for t in want)]
    if len(hits) != 1:
        REPORT["penalty_event_unmatched"].append(f"{e['match_date']} {e['player']} ({len(hits)} matches)")
        continue
    a = hits[0]
    f = "penalties_saved" if e["event"] == "saved" else "penalties_missed"
    if f == "penalties_saved" and a["canonical_player_id"] not in GK:
        REPORT["penalty_save_by_non_keeper"].append(f"{e['match_date']} {e['player']}")
        continue
    acc[key(a)][f][0] += int(e["count"])
    acc[key(a)][f][2] = True


# --- write competition rows ------------------------------------------------------------------------
def setv(row, f, value, status, precision):
    row[f] = "" if value is None else str(value)
    row[f + "_status"] = status
    row[f + "_precision"] = precision or ""


cfields, crows = read("mufc_competition_stats.csv")
for r in crows:
    k = (r["canonical_player_id"], r["season_id"], r["competition_code"])
    a = acc.get(k, {})
    gk = r["canonical_player_id"] in GK
    for f in ("clean_sheets", "goals_conceded"):
        if not gk:
            setv(r, f, None, "not_applicable", None)
        elif f in a:
            s, unk, _ = a[f]
            setv(r, f, s, "zero" if s == 0 and not unk else "calculated", "partial" if unk else "exact")
        else:
            setv(r, f, None, "unknown", None)
    s, unk, al = a.get("winning_goals", [0, 0, False])
    setv(r, "winning_goals", s, "zero" if s == 0 and not al else "calculated", "at_least" if al else "exact")
    if not gk:
        setv(r, "penalties_saved", None, "not_applicable", None)
    elif "penalties_saved" in a:
        setv(r, "penalties_saved", a["penalties_saved"][0], "calculated", "at_least")
    else:
        setv(r, "penalties_saved", None, "not_tracked", None)
    missed = a["penalties_missed"][0] if "penalties_missed" in a else None
    if missed is not None:
        setv(r, "penalties_missed", missed, "calculated", "at_least")
    else:
        setv(r, "penalties_missed", None, "not_tracked", None)
    scored = int(r["penalties_scored"]) if r["penalties_scored"] not in ("", None) else 0
    if missed is not None:
        setv(r, "penalties_taken", scored + missed, "calculated", "at_least")
    elif scored > 0:
        setv(r, "penalties_taken", scored, "calculated", "at_least")
    else:
        setv(r, "penalties_taken", None, "not_tracked", None)

# --- season rows: sum of the competition rows (P-2b-2 / P-2b-3) --------------------------------------
by_season = collections.defaultdict(list)
for r in crows:
    by_season[(r["canonical_player_id"], r["season_id"])].append(r)


def season_sum(parts, f):
    states = [p[f + "_status"] for p in parts]
    vals = [int(p[f]) for p in parts if p[f] != ""]
    if not vals:
        for st in ("unknown", "not_tracked", "not_applicable"):
            if st in states:
                return None, st, None
        return None, "not_tracked", None
    precs = {p[f + "_precision"] for p in parts if p[f] != ""}
    gaps = any(p[f] == "" and p[f + "_status"] != "not_applicable" for p in parts)
    if "partial" in precs or any(st == "unknown" for st in states):
        prec = "partial"
    elif "at_least" in precs or gaps:
        prec = "at_least"
    else:
        prec = "exact"
    total = sum(vals)
    return total, ("zero" if total == 0 and prec == "exact" else "calculated"), prec


sfields, srows = read("mufc_seasonal_stats.csv")
for r in srows:
    parts = by_season.get((r["canonical_player_id"], r["season_id"]), [])
    if not parts:
        continue
    for f in FIELDS:
        setv(r, f, *season_sum(parts, f))


def check(model, rows, label):
    bad = 0
    for r in rows:
        clean = {k: (None if v == "" else (int(v) if re.fullmatch(r"\d+", v or "") else v)) for k, v in r.items()}
        try:
            model(**clean)
        except Exception as exc:  # noqa: BLE001
            bad += 1
            if bad <= 5:
                REPORT["validation_errors"].append(f"{label} {r['canonical_player_id']} {r['season_id']}: {exc}"[:300])
    return bad


errs = check(CompetitionStats, crows, "competition") + check(SeasonalStats, srows, "season")
if errs:
    print(dict(REPORT["validation_errors"] and {"errors": REPORT["validation_errors"]}))
    sys.exit(f"{errs} rows failed validation; nothing written")
write("mufc_competition_stats.csv", cfields, crows)
write("mufc_seasonal_stats.csv", sfields, srows)

# --- provenance ------------------------------------------------------------------------------------
ofields, obs = read("sources.csv")
obs = [o for o in obs if o["derivation_rule"] not in RULES]
url = {}
for o in obs:
    if o["target_dataset"] in ("mufc_competition_stats", "mufc_seasonal_stats"):
        url.setdefault((o["target_dataset"], o["target_row_key"]), o["source_url"])
n = max(int(o["observation_id"][1:]) for o in obs)
add = []
for ds, rows, kf in (("mufc_competition_stats", crows, lambda r: f"{r['canonical_player_id']}|{r['season_id']}|{r['competition_code']}"),
                     ("mufc_seasonal_stats", srows, lambda r: f"{r['canonical_player_id']}|{r['season_id']}")):
    for r in rows:
        k = kf(r)
        for rule, fs in (("GK_FROM_LINEUP_AND_SCORE_v1", ("clean_sheets", "goals_conceded")),
                         ("WINNING_GOALS_FROM_MATCH_TABLE_v1", ("winning_goals",)),
                         ("PENALTY_EVENTS_FROM_MATCH_NOTES_v1", ("penalties_missed", "penalties_saved"))):
            if any(r[f] != "" for f in fs) and (ds, k) in url:
                n += 1
                o = {"observation_id": f"O{n:06d}", "canonical_player_id": r["canonical_player_id"], "target_dataset": ds,
                     "target_row_key": k, "source": "mufcinfo", "source_url": url[(ds, k)], "retrieved_at": RETRIEVED,
                     "data_origin": "derived", "verification_status": "single_source", "confidence": "medium",
                     "derivation_rule": rule, "conflict_status": "none"}
                SourceObservation(**o)
                add.append({f: o.get(f, "") or "" for f in ofields})
write("sources.csv", ofields, obs + add)

summary = collections.Counter()
for r in crows:
    for f in FIELDS:
        summary[(f, r[f + "_status"])] += 1
print("competition rows:", len(crows), "season rows:", len(srows), "source rows added:", len(add))
for f in FIELDS:
    print(f, {s: c for (ff, s), c in sorted(summary.items()) if ff == f})
for k, v in REPORT.items():
    print(k, len(v), v[:8])
