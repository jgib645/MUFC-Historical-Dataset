"""Build the published CSVs from parsed MUFCInfo data.

Usage: python3 build.py REPO_DIR WORK_DIR OUT_DIR
Every row is validated against the repo's pydantic models before writing.
"""
import csv
import collections
import datetime as dt
import json
import os
import re
import sys

REPO, WORK, OUT = sys.argv[1:4]
sys.path.insert(0, REPO)
os.makedirs(OUT, exist_ok=True)

from bs4 import BeautifulSoup  # noqa: E402

from src.schema.players import MufcPlayer  # noqa: E402
from src.schema.stats import CompetitionStats, SeasonalStats, SeasonalBreakdown, METRIC_NAMES  # noqa: E402
from src.schema.competitions import Competition  # noqa: E402
from src.schema.titles import HonorsRecord, FinalsRecord  # noqa: E402
from src.schema.captaincy import SeasonalCaptaincy  # noqa: E402
from src.schema.progress import CompetitionProgress  # noqa: E402
from src.schema.squad_membership import SquadMembership  # noqa: E402
from src.schema.historical_notes import HistoricalNote  # noqa: E402
from src.schema.sources import SourceObservation  # noqa: E402
from src.schema import club_history as CH  # noqa: E402
from src.schema.match_appearances import MatchAppearance  # noqa: E402

RAW = os.environ.get("MUFC_RAW_DIR", "/tmp/claude-0/raw")
RETRIEVED = os.environ.get("RETRIEVED_AT", "2026-12-04T18:00:00Z")
MUFC = "mufcinfo"
PLAYER_URL = "https://www.mufcinfo.com/manupag/a-z_player_archive/a-z_player_archive_pages/{}.html"
CAPTAINS_URL = "https://www.mufcinfo.com/manupag/club_captains/club_captains.html"
LEAGUE_URL = "https://www.mufcinfo.com/manupag/tables/manchester-united-complete-season-history.htm"
TROPHY_URL = "https://www.mufcinfo.com/manupag/trophy_room/trophy_room.html"
MUNICH_URL = "https://www.mufcinfo.com/manupag/munich_58/munich.html"

REPORT = collections.defaultdict(list)   # issues for the review queue
SOURCES = []                               # (target_dataset, row_key, url, player_id, origin, rule)


def src(dataset, key, url, pid=None, origin="normalized", rule=None):
    SOURCES.append((dataset, key, url, pid, origin, rule))


def write(name, rows, fields):
    path = os.path.join(OUT, name)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="raise")
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r.get(k) is None else (str(r[k]).lower() if isinstance(r[k], bool) else r[k])) for k in fields})
    print(f"{name}: {len(rows)} rows")


def validate(model, row, label):
    try:
        model(**row)
        return True
    except Exception as exc:  # noqa: BLE001
        REPORT["validation_errors"].append(f"{label}: {str(exc)[:300]}")
        return False


def season_id(text):
    m = re.fullmatch(r"(\d{4})[-/](\d{4})", text.strip())
    a, b = int(m.group(1)), int(m.group(2))
    return f"{a}-{str(a + 1)[2:]}"


def season_of_date(d):
    y, mth = int(d[:4]), int(d[5:7])
    if d >= "2020-07-01" and d <= "2020-08-31":  # 2019-20 season extended (COVID-19)
        y -= 1
    elif mth < 7:
        y -= 1
    return f"{y}-{str(y + 1)[2:]}"


def ddmmyyyy(t):
    m = re.search(r"(\d{2})/(\d{2})/(\d{4})", t or "")
    return f"{m.group(3)}-{m.group(2)}-{m.group(1)}" if m else None


# ---------------------------------------------------------------------------
# Competitions (dataset 11)
# ---------------------------------------------------------------------------
# raw MUFCInfo name -> (code, normalized name, category, scope, governing body, valid_from, valid_to)
COMPS = {
    "Test Match": ("TEST_MATCH", "Football League Test Matches", "other", "domestic", "The Football League", "1892-93", "1897-98"),
    "League Division One": ("FIRST_DIV", "Football League First Division", "league", "domestic", "The Football League", "1892-93", "1991-92"),
    "League Division Two": ("SECOND_DIV", "Football League Second Division", "league", "domestic", "The Football League", "1892-93", "1991-92"),
    "Premiership": ("PREMIER_LEAGUE", "Premier League", "league", "domestic", "The Premier League", "1992-93", None),
    "FA Cup": ("FA_CUP", "FA Cup", "cup", "domestic", "The Football Association", "1886-87", None),
    "League Cup": ("LEAGUE_CUP", "Football League Cup", "cup", "domestic", "The Football League", "1960-61", None),
    "Charity Shield": ("CHARITY_SHIELD", "FA Charity Shield / Community Shield", "preseason_trophy", "domestic", "The Football Association", "1907-08", None),
    "European Cup": ("EUROPEAN_CUP", "European Cup / UEFA Champions League", "cup", "european", "UEFA", "1956-57", None),
    "Europa League": ("UEFA_CUP", "UEFA Cup / UEFA Europa League", "cup", "european", "UEFA", "1971-72", None),
    "Fairs Cup": ("FAIRS_CUP", "Inter-Cities Fairs Cup", "cup", "european", "Fairs Cup Organising Committee", "1955-56", "1970-71"),
    "Cup Winners Cup": ("CUP_WINNERS_CUP", "European Cup Winners' Cup", "cup", "european", "UEFA", "1963-64", "1998-99"),
    "Super Cup": ("UEFA_SUPER_CUP", "UEFA Super Cup", "preseason_trophy", "european", "UEFA", "1991-92", None),
    "Inter-cont Cup": ("INTERCONTINENTAL_CUP", "Intercontinental Cup", "cup", "international", "UEFA and CONMEBOL", "1968-69", "1999-00"),
    "Intercontinental Cup": ("INTERCONTINENTAL_CUP", "Intercontinental Cup", "cup", "international", "UEFA and CONMEBOL", "1968-69", "1999-00"),
    "Club World Cup": ("CLUB_WORLD_CUP", "FIFA Club World Cup", "cup", "international", "FIFA", "1999-00", None),
    "World Clubs Cup": ("CLUB_WORLD_CUP", "FIFA Club World Cup", "cup", "international", "FIFA", "1999-00", None),
    # Competitions MUFCInfo does not cover; matches from mufc1878.com (owner request 2026-12-05). Years and
    # governing bodies from the Wikipedia competition articles; None where the article does not name one.
    "Watney Cup": ("WATNEY_CUP", "Watney Cup (Watney Mann Invitation Cup)", "preseason_trophy", "domestic", None, "1970-71", "1973-74"),
    "Anglo-Italian Cup": ("ANGLO_ITALIAN_CUP", "Anglo-Italian Cup", "cup", "european", None, "1969-70", "1995-96"),
    "Screen Sports Super Cup": ("FOOTBALL_LEAGUE_SUPER_CUP", "Football League Super Cup (Screen Sport Super Cup)", "cup", "domestic", "The Football League", "1985-86", "1985-86"),
    "Football League Centenary Tournament": ("CENTENARY_TROPHY", "Football League Centenary Trophy", "cup", "domestic", "The Football League", "1988-89", "1988-89"),
    "Lancashire Cup": ("LANCASHIRE_CUP", "Lancashire Senior Cup", "cup", "domestic", "Lancashire FA", "1879-80", None),
    # 1880-1902 matches from Wikipedia (PR 7); Alliance and Combination are official leagues (owner ruling 2026-12-05).
    "Football Alliance": ("FOOTBALL_ALLIANCE", "Football Alliance", "league", "domestic", "Football Alliance", "1889-90", "1891-92"),
    "The Combination": ("THE_COMBINATION", "The Combination", "league", "domestic", "The Combination", "1888-89", "1910-11"),
    "Manchester Senior Cup": ("MANCHESTER_SENIOR_CUP", "Manchester and District Senior Cup", "cup", "domestic", "Manchester FA", "1884-85", None),
    "Friendly": ("FRIENDLY", "Friendly match", "other", "domestic", None, "1878-79", None),
    # Wartime competitions (tools/wartime_matches in the match stack; kept but not official, owner ruling 2026-12-05).
    "Lancashire Section Principal Tournament": ("WARTIME_LANCASHIRE_PRINCIPAL", "Football League Lancashire Section (Principal Tournament)", "league", "domestic", "The Football League", "1915-16", "1918-19"),
    "Lancashire Section Subsidiary Tournament": ("WARTIME_LANCASHIRE_SUBSIDIARY", "Football League Lancashire Section (Subsidiary Tournament)", "league", "domestic", "The Football League", "1915-16", "1918-19"),
    "War League North Regional League": ("WARTIME_REGIONAL_LEAGUE", "Football League War League (regional)", "league", "domestic", "The Football League", "1939-40", "1945-46"),
    "War League North Regional League Second Championship": ("WARTIME_LEAGUE_SECOND_CHAMPIONSHIP", "Football League North, Second Championship", "league", "domestic", "The Football League", "1941-42", "1944-45"),
    "War League Cup": ("WAR_LEAGUE_CUP", "Football League War Cup", "cup", "domestic", "The Football League", "1939-40", "1940-41"),
}
CODEMETA = {v[0]: v for v in COMPS.values()}
# Season-table column group per competition code (to cross-check match lists)
SEASON_GROUP = {"FIRST_DIV": "league", "SECOND_DIV": "league", "PREMIER_LEAGUE": "league", "TEST_MATCH": "league",
                "FA_CUP": "fa_cup", "LEAGUE_CUP": "league_cup", "CHARITY_SHIELD": "charity_shield",
                "EUROPEAN_CUP": "european_cup", "UEFA_CUP": "europa_league", "CUP_WINNERS_CUP": "cup_winners_cup",
                "UEFA_SUPER_CUP": "super_cup", "INTERCONTINENTAL_CUP": "intercontinental_cup",
                "CLUB_WORLD_CUP": "club_world_cup"}


def comp_code(raw):
    if raw in COMPS:
        return COMPS[raw][0]
    REPORT["unknown_competitions"].append(raw)
    code = re.sub(r"[^A-Z0-9]+", "_", raw.upper()).strip("_")[:39] or "UNKNOWN_COMP"
    COMPS[raw] = (code, raw, None, "domestic", None, "1886-87", None)
    return code


# ---------------------------------------------------------------------------
# Load players
# ---------------------------------------------------------------------------
players = [json.loads(l) for l in open(os.path.join(WORK, "players.jsonl"), encoding="utf-8")]


def debut_key(p):
    d = ddmmyyyy((p["info"] or {}).get("Debut"))
    first = min((m["date"] for m in p["matches"]), default=None)
    return (d or first or "9999", p["slug"])


players.sort(key=debut_key)
PID = {}
for i, p in enumerate(players, 1):
    PID[p["slug"]] = f"P{i:05d}"

# ---------------------------------------------------------------------------
# Position mapping (P-1b-5); raw label kept in provenance
# ---------------------------------------------------------------------------


def map_position(raw, first_season):
    """Return (group, group_status, primary, primary_status, secondary list)."""
    if not raw:
        return None, "unknown", None, "unknown", []
    parts = [x.strip().lower() for x in re.split(r"[/,]", raw) if x.strip()]
    start = int(first_season[:4]) if first_season else 1950

    def one(x):
        x = x.replace("_", "-")
        if "goalkeeper" in x:
            return "goalkeeper", "goalkeeper"
        if x in ("full-back", "full back", "right-back", "left-back", "right back", "left back"):
            return "defender", "full_back"
        if x in ("wing-back", "wing back"):
            return "defender", "wing_back"
        if x in ("centre-half", "centre half", "center-half"):
            return ("defender" if start >= 1925 else "midfielder"), "centre_half"
        if x in ("centre-back", "centre back", "central defender"):
            return "defender", "centre_back"
        if x in ("half-back", "half back"):
            return "midfielder", "half_back"
        if x in ("left-half", "right-half", "wing-half", "left half", "right half", "wing half"):
            return "midfielder", "wing_half"
        if x in ("outside-left", "outside-right", "outside left", "outside right"):
            return "forward", "outside_forward"
        if x in ("inside-left", "inside-right", "inside-forward", "inside forward", "inside left", "inside right"):
            return "forward", "inside_forward"
        if x in ("centre-forward", "centre forward", "striker"):
            return "forward", "centre_forward"
        if x in ("winger", "left winger", "right winger", "left-winger", "right-winger"):
            return "forward", "winger"
        if x in ("defensive midfielder",):
            return "midfielder", "defensive_midfielder"
        if x in ("attacking midfielder",):
            return "midfielder", "attacking_midfielder"
        if x in ("forward",):
            return "forward", None
        if x in ("midfielder", "midfield"):
            return "midfielder", None
        if x in ("defender",):
            return "defender", None
        return None, None

    mapped = [one(x) for x in parts]
    g, prim = mapped[0]
    if g is None:
        REPORT["unmapped_positions"].append(raw)
    secondary = [m[1] for m in mapped[1:] if m[1]]
    return (g, "observed" if g else "unknown", prim, "observed" if prim else "unknown", secondary)


# ---------------------------------------------------------------------------
# Academy list from the owner's workbook (unvalidated input; P-3 policy pending)
# ---------------------------------------------------------------------------
ACADEMY = {}
CALENDAR_YEAR_ROWS = {"FA COMMUNITY SHIELD", "UEFA SUPER CUP", "FIFA CLUB WORLD CUP", "Intercontinental Cup"}
try:
    import openpyxl
    wb = openpyxl.load_workbook(os.path.join(REPO, "data/inputs/seasonal_titles_original.xlsx"), read_only=True, data_only=True)
    for r in list(wb["Academy_Grads"].iter_rows(values_only=True))[1:]:
        if not r or not r[1]:
            continue
        name = str(r[1]).replace("\xa0", " ").strip()
        d = r[2]
        if isinstance(d, dt.datetime):
            ds = d.strftime("%Y-%m-%d")
        else:
            try:
                ds = dt.datetime.strptime(str(d).replace("\xa0", " ").strip(), "%d %B %Y").strftime("%Y-%m-%d")
            except ValueError:
                ds = None
        ACADEMY.setdefault(ds, []).append(name)
except Exception as exc:  # noqa: BLE001
    REPORT["academy_load"].append(str(exc))


def norm_name(s):
    return re.sub(r"[^a-z]", "", (s or "").lower())


# ---------------------------------------------------------------------------
# Build player-level tables
# ---------------------------------------------------------------------------
player_rows, comp_rows, season_rows, breakdown_rows, finals_rows = [], [], [], [], []
used_comps = set()
membership_rows = []
academy_hits = 0

MATCH_URL = "https://www.mufcinfo.com/manupag/match_data/match_sql.php?my_match_date={}"
# ---- match register (Part 7 thread) + line-ups -----------------------------
P7 = os.environ.get("MUFC_MATCH_DIR", "/mnt/project-files/data_exchange/part7_published")
MATCH_BY_DATE = {r["match_date"]: r for r in csv.DictReader(open(os.path.join(P7, "mufc_matches.csv"), encoding="utf-8"))}
for _r in MATCH_BY_DATE.values():
    if _r["raw_competition_name"] in COMPS and COMPS[_r["raw_competition_name"]][0] != _r["competition_code"]:
        REPORT["competition_code_mismatch"].append(f"{_r['match_id']} {_r['raw_competition_name']} -> {_r['competition_code']}")
    COMPS.setdefault(_r["raw_competition_name"], CODEMETA.get(_r["competition_code"]) or (_r["competition_code"], _r["raw_competition_name"], None, "domestic", None, "1886-87", None))


def counted(m):
    """Matches that count toward club records: played or awarded, and competitive (Part 7 rules)."""
    return m["match_status"] in ("played", "awarded") and m["counts_as_competitive"] == "true"
# Owner ruling 2026-12-04: the trophy room is the authority for title seasons. MUFCInfo's trophy room lists
# the 1908 Charity Shield (drawn 27 Apr 1908, replay won 29 Aug 1908) as 1908/09.
SEASON_OVERRIDE = {"1908-04-27": "1908-09", "1908-08-29": "1908-09"}
for d, sid in SEASON_OVERRIDE.items():
    if d in MATCH_BY_DATE and MATCH_BY_DATE[d]["season_id"] != sid:
        REPORT["season_overrides"].append(f"{MATCH_BY_DATE[d]['match_id']} {d}: {MATCH_BY_DATE[d]['season_id']} -> {sid} (trophy room authority)")
        MATCH_BY_DATE[d]["season_id"] = sid
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from minutes import minutes_for_match  # noqa: E402
LINEUPS = collections.defaultdict(list)   # slug -> [(match_row, entry)]
unmatched_lineup = collections.Counter()
_LINES = [ln for path in os.environ.get("MUFC_LINEUPS", "/mnt/project-files/data_exchange/mufcinfo_matches.jsonl").split(os.pathsep)
          for ln in open(path, encoding="utf-8")]
for line in _LINES:
    m = json.loads(line)
    mr = MATCH_BY_DATE.get(m["source_match_date"])
    if mr is None:
        REPORT["lineup_without_match_row"].append(m["source_match_date"])
        continue
    for e, (mins, mprec) in zip(m["lineup"], minutes_for_match(mr, m["lineup"], REPORT)):
        e["_minutes"], e["_minutes_precision"] = mins, mprec
        slug = (e.get("player_page") or "")[:-5]
        if slug not in PID:
            unmatched_lineup[e.get("name")] += 1
            continue
        LINEUPS[slug].append((mr, e))
for name, n in unmatched_lineup.most_common():
    REPORT["lineup_player_not_in_archive"].append(f"{name} ({n} matches)")
match_app_rows = []


def goals_of(e):
    """Goals from the line-up entry: number of goal minutes listed, else the icon count."""
    # "90'+2'" and "90' +1'" are one stoppage-time goal, not two.
    gt = re.sub(r"(\d+)'?\s*\+\s*(\d+)'?", r"\1+\2'", e.get("goal_times") or "")
    times = re.findall(r"\d+(?:\+\d+)?'", gt)
    return max(len(times), int(e.get("goal_icons") or 0))


def final_marker(rnd, code):
    r = (rnd or "").lower()
    if code in ("CHARITY_SHIELD", "UEFA_SUPER_CUP") or r.startswith("final"):
        if "replay" in r:
            return "replay_1"
        if "1st leg" in r:
            return "first_leg"
        if "2nd leg" in r:
            return "second_leg"
        return "single_match"
    return None


for p in players:
    pid, slug, info = PID[p["slug"]], p["slug"], p["info"] or {}
    url = PLAYER_URL.format(slug)
    agg = collections.defaultdict(lambda: collections.Counter())
    by_date = {}
    page = {m["date"]: m for m in p["matches"]}
    for mr, e in LINEUPS.get(slug, []):
        key = (mr["season_id"], mr["competition_code"])
        a = agg[key]
        a["apps"] += 1
        a["starts" if e["role"] == "starter" else "subs"] += 1
        g = goals_of(e)
        pg = (page.get(mr["match_date"]) or {}).get("player_goals")
        if pg is not None and pg > g:   # player page tallies goals where early line-ups lack goal minutes
            g = pg
        a["goals"] += g
        if e.get("red_card"):
            a["reds"] += 1
        if e["_minutes"] is None:
            a["mins_unknown"] += 1
        else:
            a["mins"] += e["_minutes"]
            if e["_minutes_precision"] == "at_least":
                a["mins_atleast"] += 1
        by_date[mr["match_date"]] = (mr, e)
        sub_min = re.search(r"(\d+)'", e.get("sub_detail") or "")
        match_app_rows.append({"match_id": mr["match_id"], "canonical_player_id": pid, "season_id": mr["season_id"],
                               "competition_code": mr["competition_code"], "role": e["role"], "shirt_number": e.get("shirt") or None,
                               "goals": g, "sent_off": bool(e.get("red_card")),
                               "substitution_detail": (e.get("sub_detail") or None), "sub_on_minute": int(sub_min.group(1)) if (sub_min and e["role"] == "substitute") else None,
                               "minutes": e["_minutes"], "minutes_status": "unknown" if e["_minutes"] is None else "calculated",
                               "minutes_precision": e["_minutes_precision"]})
    # cross-check against the player page's own match list
    only_page = sorted(set(page) - set(by_date))
    only_lineup = sorted(set(by_date) - set(page))
    if only_page or only_lineup:
        REPORT["player_page_vs_lineups"].append(f"{slug}: page-only {only_page[:5]} lineup-only {only_lineup[:5]}")
    for d, m in page.items():
        if d in by_date and (m["player_goals"] or 0) != goals_of(by_date[d][1]):
            REPORT["goals_page_vs_lineup"].append(f"{slug} {d}: page={m['player_goals']} lineup={goals_of(by_date[d][1])}")
    for key, field in (("own_goals", "og"), ("penalties", "pens")):
        for it in p.get(key) or []:
            mr = MATCH_BY_DATE.get(it["date"])
            n = int(it["cells"][-1]) if it["cells"] and re.fullmatch(r"\d+", it["cells"][-1]) else 1
            if mr is None or (mr["season_id"], mr["competition_code"]) not in agg:
                REPORT["event_without_appearance"].append(f"{slug} {key} {it['date']}")
                continue
            agg[(mr["season_id"], mr["competition_code"])][field] += n
    page_reds = len(p.get("red_cards") or [])
    if page_reds != sum(a["reds"] for a in agg.values()):
        REPORT["red_cards_page_vs_lineup"].append(f"{slug}: page={page_reds} lineup={sum(a['reds'] for a in agg.values())}")

    def set_minutes(row, a):
        if a["mins_unknown"] >= a["apps"]:
            row["minutes"], row["minutes_status"] = None, "unknown"
            return
        row["minutes"], row["minutes_status"] = a["mins"], "calculated"
        row["minutes_precision"] = "partial" if a["mins_unknown"] else ("at_least" if a["mins_atleast"] else "exact")

    def fill(row, a, sid):
        for name in METRIC_NAMES:
            row[f"{name}_status"] = "not_tracked"
        set_minutes(row, a)
        pre_subs = int(sid[:4]) < 1965
        vals = {"appearances": a["apps"], "starts": a["starts"], "substitute_appearances": a["subs"], "goals": a["goals"],
                "own_goals": a["og"], "penalties_scored": a["pens"], "total_red_cards": a["reds"]}
        for name, v in vals.items():
            if name == "substitute_appearances" and pre_subs and v == 0:
                row[name], row[f"{name}_status"] = None, "not_applicable"
                continue
            row[name] = v
            row[f"{name}_status"] = ("observed" if name == "total_red_cards" else "calculated") if v else "zero"
            row[f"{name}_precision"] = "exact"

    seasons_played = collections.defaultdict(list)
    for (sid, code), a in sorted(agg.items()):
        row = {"canonical_player_id": pid, "season_id": sid, "competition_code": code}
        fill(row, a, sid)
        if validate(CompetitionStats, row, f"comp_stats {pid} {sid} {code}"):
            comp_rows.append(row)
            src("mufc_competition_stats", f"{pid}|{sid}|{code}", url, pid, "derived", "LINEUP_SUM_v1")
        seasons_played[sid].append((code, a))
    for sid, items in sorted(seasons_played.items()):
        tot = collections.Counter()
        for code, a in items:
            tot.update(a)
        row = {"canonical_player_id": pid, "season_id": sid, "competition_rows_included": len(items)}
        fill(row, tot, sid)
        if validate(SeasonalStats, row, f"season_stats {pid} {sid}"):
            season_rows.append(row)
            src("mufc_seasonal_stats", f"{pid}|{sid}", url, pid, "derived", "SEASON_FROM_COMPETITION_SUM_v1")
        cats = collections.defaultdict(collections.Counter)
        ncat = collections.Counter()
        for code, a in items:
            meta = CODEMETA[code]
            cats[(meta[3], meta[2] or "other")].update(a)
            ncat[(meta[3], meta[2] or "other")] += 1
        for (scope, cat), a in sorted(cats.items()):
            b = {"canonical_player_id": pid, "season_id": sid, "competition_scope": scope, "competition_category": cat,
                 "competition_rows_included": ncat[(scope, cat)]}
            for name in ("appearances", "starts", "substitute_appearances", "minutes", "goals", "assists"):
                b[f"{name}_status"] = "not_tracked"
            for name, k in (("appearances", "apps"), ("starts", "starts"), ("substitute_appearances", "subs"), ("goals", "goals")):
                if name == "substitute_appearances" and int(sid[:4]) < 1965 and a[k] == 0:
                    b[f"{name}_status"] = "not_applicable"
                    continue
                b[name], b[f"{name}_status"], b[f"{name}_precision"] = a[k], ("calculated" if a[k] else "zero"), "exact"
            set_minutes(b, a)
            if validate(SeasonalBreakdown, b, f"breakdown {pid} {sid}"):
                breakdown_rows.append(b)
        sm = {"canonical_player_id": pid, "season_id": sid, "matchday_squad_inclusions": tot["apps"],
              "matchday_squad_inclusions_status": "calculated", "matchday_squad_inclusions_precision": "at_least",
              "squad_note": "Counted from MUFCInfo line-ups (starters and substitutes used). Unused substitutes are not listed, so this is a lower bound. Registration not collected.",
              "needs_review": False}
        if validate(SquadMembership, sm, f"squad {pid} {sid}"):
            membership_rows.append(sm)
            src("mufc_squad_membership", f"{pid}|{sid}", url, pid, "derived", "SQUAD_FROM_LINEUPS_v1")
    # finals from the match register's round names
    for d, (mr, e) in sorted(by_date.items()):
        marker = final_marker(mr["raw_round_name"], mr["competition_code"])
        if marker is None:
            continue
        code, sid = mr["competition_code"], mr["season_id"]
        if any(f["canonical_player_id"] == pid and f["competition_code"] == code and f["season_id"] == sid and f["final_match_marker"] == marker for f in finals_rows):
            marker = "replay_1"
        g = goals_of(e)
        fr = {"canonical_player_id": pid, "competition_code": code, "season_id": sid, "final_match_marker": marker,
              "final_match_date": d, "final_match_date_status": "observed", "final_match_date_approximate": False,
              "goals_in_final": g, "goals_in_final_status": "observed" if g else "zero", "goals_in_final_precision": "exact",
              "assists_in_final_status": "not_tracked"}
        if validate(FinalsRecord, fr, f"finals {pid} {code} {sid}"):
            finals_rows.append(fr)
            src("mufc_finals", f"{pid}|{code}|{sid}|{marker}", mr["source_url"], pid, "normalized")
    # player row
    first = min(seasons_played) if seasons_played else None
    last = max(seasons_played) if seasons_played else None
    g, gs, prim, ps, sec = map_position(p["position_raw"], first)
    dob = ddmmyyyy(info.get("Birthdate"))
    debut = ddmmyyyy(info.get("Debut"))
    first_app = min(list(by_date) + [m["date"] for m in p["matches"]], default=None)
    if debut and first_app and debut != first_app:
        REPORT["debut_text_vs_match_list"].append(f"{slug}: debut text {debut}, first listed match {first_app}; first match used")
        debut = first_app
    last_app = max(list(by_date) or [m["date"] for m in p["matches"]], default=None)
    height = None
    hm = re.search(r"\(([\d.]+)m\)", info.get("Height") or "")
    if hm:
        height = round(float(hm.group(1)) * 100)
        if not 140 <= height <= 215:
            REPORT["height_out_of_range"].append(f"{slug} {height}")
            height = None
    nat = p["nationality_raw"]
    # academy
    acad = None
    acad_note = None
    if debut and debut in ACADEMY:
        names = ACADEMY[debut]
        sur = norm_name(slug.split("_")[0])
        if any(sur in norm_name(n) for n in names):
            acad = True
            acad_note = "Listed in the owner's Academy_Grads sheet (debut date and surname match). Workbook not yet validated against SPEC §2.5."
            academy_hits += 1
    full_name = (info.get("Name") or "").strip() or None
    row = {
        "canonical_player_id": pid,
        "display_name": p["display_name"] or full_name or slug,
        "full_name": full_name, "full_name_status": "observed" if full_name else "unknown",
        "date_of_birth": dob, "date_of_birth_status": "observed" if dob else "unknown",
        "date_of_birth_approximate": False if dob else None,
        "place_of_birth": (info.get("Birthplace") or None), "place_of_birth_status": "observed" if info.get("Birthplace") else "unknown",
        "nationality": nat, "nationality_status": "observed" if nat else "unknown",
        "position_group": g, "position_group_status": gs,
        "primary_position": prim, "primary_position_status": ps,
        "secondary_positions": "|".join(sec) if sec else None,
        "preferred_foot_status": "unknown",
        "height_cm": height, "height_cm_status": "observed" if height else "unknown",
        "mufc_debut_date": debut, "mufc_debut_date_status": "observed" if debut else "unknown",
        "mufc_debut_date_approximate": False if debut else None,
        "mufc_last_appearance_date": last_app, "mufc_last_appearance_date_status": "observed" if last_app else "unknown",
        "mufc_last_appearance_date_approximate": False if last_app else None,
        "mufc_first_season": first, "mufc_first_season_status": "calculated" if first else "unknown",
        "mufc_last_season": last, "mufc_last_season_status": "calculated" if last else "unknown",
        "mufc_academy_graduate": acad,
        "identity_verification_status": "unverified",
        "player_record_status": "confirmed" if (p["matches"] or by_date) else "candidate",
        "aliases": None,
        "academy_note": acad_note,
        "academy_needs_review": True if acad else False,
    }
    if debut and p["matches"] and debut != min(m["date"] for m in p["matches"]):
        REPORT["debut_vs_first_match"].append(f"{slug} debut={debut} first_match={min(m['date'] for m in p['matches'])}")
    if validate(MufcPlayer, row, f"player {pid} {slug}"):
        player_rows.append(row)
        src("mufc_players", pid, url, pid, "normalized")
    PID_ROW = row

# ---------------------------------------------------------------------------
# Competitions reference
# ---------------------------------------------------------------------------
comp_ref, seen = [], set()
for raw, (code, norm, cat, scope, gov, vf, vt) in COMPS.items():
    if code in seen:
        continue
    seen.add(code)
    raws = sorted({r for r, v in COMPS.items() if v[0] == code})
    r = {"competition_code": code, "raw_competition_name": "|".join(raws), "normalized_competition_name": norm,
         "competition_category": cat, "competition_category_status": "observed" if cat else None,
         "competition_scope": scope, "participant_type": "club",
         "governing_body": gov, "governing_body_status": "observed" if gov else None,
         "valid_from": vf, "valid_to": vt}
    if validate(Competition, r, f"competition {code}"):
        comp_ref.append(r)

# ---------------------------------------------------------------------------
# Captaincy (dataset 6) from the club captains page
# ---------------------------------------------------------------------------
cap_rows = []
soup = BeautifulSoup(open(os.path.join(RAW, "misc_club_captains_club_captains.html"), encoding="utf-8", errors="replace").read(), "lxml")
tenures = []
for tr in soup.find_all("tr"):
    if tr.find("table"):
        continue
    cells = [re.sub(r"\s+", " ", td.get_text(" ")).strip() for td in tr.find_all("td")]
    a = tr.find("a", href=re.compile("a-z_player_archive_pages"))
    if cells and a and re.match(r"^(c\.)?\d{4}", cells[0]):
        slug = a["href"].split("/")[-1][:-5]
        tenures.append((cells[0], cells[1], slug))
CURRENT_SEASON = "2026-27"
SLUG_FIX = {"pearson_stanley": "pearson_stan"}   # captains page links to a page name that does not exist
for years, name, slug in tenures:
    if slug in SLUG_FIX:
        REPORT["captain_link_fixed"].append(f"{name}: captains page links {slug}.html; used {SLUG_FIX[slug]}.html")
        slug = SLUG_FIX[slug]
    pid = PID.get(slug)
    if pid is None:
        REPORT["captain_not_found"].append(f"{name} {slug}")
        continue
    approx = years.startswith("c.")
    ys = years.replace("c.", "")
    m = re.match(r"(\d{4})(?:-(\d{4}|Present))?", ys)
    a = int(m.group(1))
    b = m.group(2)
    if b is None:
        seasons = [f"{a - 1}-{str(a)[2:]}"]
        note = f"Source gives a single year ({years}); attributed to the season ending in {a}. Season attribution uncertain."
    else:
        bb = 2027 if b == "Present" else int(b)
        seasons = [f"{y}-{str(y + 1)[2:]}" for y in range(a, bb)]
        note = f"Source tenure: {years}."
    if approx:
        note += " Source marks the tenure as approximate (c.)."
    for sid in seasons:
        y = int(sid[:4])
        if 1915 <= y <= 1918 or 1939 <= y <= 1945:
            continue  # no competitive football (source)
        row = {"canonical_player_id": pid, "season_id": sid, "seasonal_captain": "Yes", "seasonal_co_captain": "Unknown",
               "seasonal_vice_captain": "Unknown", "matches_as_acting_captain_status": "not_tracked", "captaincy_notes": note}
        cap_rows.append(row)
# co-captain footnotes (source footnotes on the captains page)
CO = [("bruce_steve", ["1992-93", "1993-94"], "Footnote: co-captained with Bryan Robson from 1992 to 1994."),
      ("cantwell_noel", ["1964-65", "1965-66", "1966-67"], "Footnote: co-captained with Denis Law from 1964 to 1967."),
      ("law_denis", ["1964-65", "1965-66", "1966-67"], "Footnote: co-captained with Noel Cantwell from 1964 to 1967.")]
for slug, seasons, note in CO:
    pid = PID.get(slug)
    if not pid:
        continue
    for sid in seasons:
        ex = next((r for r in cap_rows if r["canonical_player_id"] == pid and r["season_id"] == sid), None)
        if ex:
            ex["seasonal_co_captain"] = "Yes"
            ex["captaincy_notes"] += " " + note
        else:
            cap_rows.append({"canonical_player_id": pid, "season_id": sid, "seasonal_captain": "Unknown", "seasonal_co_captain": "Yes",
                             "seasonal_vice_captain": "Unknown", "matches_as_acting_captain_status": "not_tracked", "captaincy_notes": note})
REPORT["captaincy_open"].append("Harry Maguire is footnoted as co-captain with Bruno Fernandes, with no dates; not encoded.")
cap_rows = [r for r in cap_rows if validate(SeasonalCaptaincy, r, f"captaincy {r['canonical_player_id']} {r['season_id']}")]
for r in cap_rows:
    src("mufc_seasonal_captaincy", f"{r['canonical_player_id']}|{r['season_id']}", CAPTAINS_URL, r["canonical_player_id"], "normalized")

# ---------------------------------------------------------------------------
# League history -> competition progress (league rows) + seasons
# ---------------------------------------------------------------------------
lsoup = BeautifulSoup(open(os.path.join(RAW, "misc_season_history.htm"), encoding="utf-8", errors="replace").read(), "lxml")
cells = [re.sub(r"\s+", " ", td.get_text(" ")).strip() for td in lsoup.find_all("td") if not td.find("table")]
LEAGUE = {}
i = 0
while i < len(cells):
    if re.fullmatch(r"\d{4}-\d{4}", cells[i]) and i + 11 < len(cells) and re.match(r"(Div \d|Prem)", cells[i + 1]):
        s, div = cells[i], cells[i + 1]
        P, W, D, L, F, A = (int(x) for x in cells[i + 2:i + 8])
        pts = int(cells[i + 9])
        pos = int(re.match(r"\d+", cells[i + 10]).group())
        LEAGUE[season_id(s)] = {"div": div, "P": P, "W": W, "D": D, "L": L, "F": F, "A": A, "pts": pts, "pos": pos}
        i += 11
    else:
        i += 1
DIVCODE = {"Div 1": "FIRST_DIV", "Div 2": "SECOND_DIV", "Prem": "PREMIER_LEAGUE"}
TIER = {"FIRST_DIV": 1, "SECOND_DIV": 2, "PREMIER_LEAGUE": 1}
progress_rows = []
for sid, d in sorted(LEAGUE.items()):
    code = DIVCODE[re.match(r"(Div \d|Prem)", d["div"]).group(1)]
    abandoned = sid == "1939-40"
    parts = None
    if not abandoned and d["P"] % 2 == 0:
        parts = d["P"] // 2 + 1
    note = None
    if "(R)" in d["div"]:
        note = "Relegated (source marks (R))."
    if "(P)" in d["div"]:
        note = "Promoted (source marks (P))."
    if abandoned:
        note = "Season abandoned after three matches on the outbreak of the Second World War (source)."
    row = {"season_id": sid, "competition_code": code, "competition_format": "league",
           "progress_outcome": ("abandoned_or_void" if abandoned else ("champion" if d["pos"] == 1 and code != "SECOND_DIV" else ("champion" if d["pos"] == 1 else "completed"))),
           "progress_outcome_status": "observed",
           "stage_reached_status": "not_applicable",
           "final_position": None if abandoned else d["pos"], "final_position_status": "not_applicable" if abandoned else "observed",
           "league_participants": parts, "league_participants_status": "calculated" if parts else "unknown",
           "progress_note": ((note + " ") if note else "") + (f"P{d['P']} W{d['W']} D{d['D']} L{d['L']} F{d['F']} A{d['A']} Pts{d['pts']}." if not abandoned else ""),
           "needs_review": False}
    row["progress_note"] = row["progress_note"].strip() or None
    if validate(CompetitionProgress, row, f"progress {sid} {code}"):
        progress_rows.append(row)
        src("mufc_competition_progress", f"{sid}|{code}", LEAGUE_URL, None, "normalized",
            "LEAGUE_PARTICIPANTS_FROM_GAMES_v1" if parts else None)

# ---------------------------------------------------------------------------
# Club honours (trophy room) -> honors per player who appeared in that competition-season
# ---------------------------------------------------------------------------
tsoup = BeautifulSoup(open(os.path.join(RAW, "misc_trophy_room_trophy_room.html"), encoding="utf-8", errors="replace").read(), "lxml")
ttext = re.sub(r"\s+", " ", tsoup.get_text(" "))
TITLES = {}
# league titles from LEAGUE positions (cross-checked with trophy room below)
for sid, d in LEAGUE.items():
    if d["pos"] == 1 and sid != "1939-40":
        TITLES.setdefault(DIVCODE[re.match(r"(Div \d|Prem)", d["div"]).group(1)], set()).add(sid)
# cup and league titles: trophy room (image titles "... Winners YYYY/YYYY")
TROPHY_SRC = {"small_div_one_trophy.jpg": "FIRST_DIV", "small_div_two_trophy.jpg": "SECOND_DIV",
              "small_premiership_trophy.jpg": "PREMIER_LEAGUE", "small_league_cup_trophy.jpg": "LEAGUE_CUP",
              "small_old_fa_cup_trophy.jpg": "FA_CUP", "small_fa_cup_trophy.jpg": "FA_CUP",
              "small_charity_shield_trophy.jpg": "CHARITY_SHIELD", "small_european_cup_trophy.jpg": "EUROPEAN_CUP",
              "small_uefa_cup_trophy.jpg": "UEFA_CUP", "small_cup_winners_cup_trophy.jpg": "CUP_WINNERS_CUP",
              "small_super_cup_trophy.jpg": "UEFA_SUPER_CUP", "small_intercontinental_cup_trophy.jpg": "INTERCONTINENTAL_CUP",
              "small_club_world_cup_trophy.jpg": "CLUB_WORLD_CUP"}
TROPHY = collections.defaultdict(set)
for img in tsoup.find_all("img", title=True):
    m = re.search(r"(\d{4})/(\d{4})", img["title"])
    code = TROPHY_SRC.get(img["src"].split("/")[-1])
    if m and code and "Winners" in img["title"] or (m and code and "Champions" in img["title"]):
        TROPHY[code].add(season_id(m.group(0)))
SHARED = {season_id(x) for x in re.findall(r"(\d{4}/\d{4}) with", ttext)}
for sid in SHARED:
    TROPHY["CHARITY_SHIELD"].add(sid)
REPORT["shared_shields"] = sorted(SHARED)
for code, ss in TITLES.items():
    for sid in ss:
        if sid not in TROPHY.get(code, set()):
            REPORT["title_conflicts"].append(f"league table says champion but trophy room does not: {code} {sid}")
for code, ss in TROPHY.items():
    for sid in ss:
        if code in ("FIRST_DIV", "SECOND_DIV", "PREMIER_LEAGUE") and sid not in TITLES.get(code, set()):
            REPORT["title_conflicts"].append(f"trophy room title without league-table first place: {code} {sid}")
TITLES = TROPHY
won = collections.defaultdict(set)
WIN_DATE = {}
LAST_MATCH = {}
for mr in filter(counted, MATCH_BY_DATE.values()):
    k = (mr["competition_code"], mr["season_id"])
    if k not in LAST_MATCH or mr["match_date"] > LAST_MATCH[k]["match_date"]:
        LAST_MATCH[k] = mr
    if final_marker(mr["raw_round_name"], mr["competition_code"]):
        won[k].add({"win": "W", "loss": "L", "draw": "D"}.get(mr["result"], mr["result"]))
for k, mr in LAST_MATCH.items():
    if final_marker(mr["raw_round_name"], k[0]) and k[1] in TITLES.get(k[0], set()):
        WIN_DATE[k] = mr["match_date"]
for (code, sid), res in won.items():
    if "W" in res and sid not in TITLES.get(code, set()) and code != "CHARITY_SHIELD":
        REPORT["title_conflicts"].append(f"final won (match register) but not in trophy room: {code} {sid}")
REPORT["trophy_room_counts"].append(f"trophy room total stated {re.search(r'COMBINED TOTAL = (\\d+)', ttext).group(1) if re.search(r'COMBINED TOTAL = (\\d+)', ttext) else '?'}; parsed {sum(len(v) for v in TITLES.values())}")
# owner's workbook vs trophy room (U-1 mapping: bare year Y -> (Y-1)-YY)
WB_MAP = {"FOOTBALL LEAGUE DIVISION ONE": None, "UEFA Champions League": "EUROPEAN_CUP", "FA Cup": "FA_CUP", "League Cup": "LEAGUE_CUP",
          "FA COMMUNITY SHIELD": "CHARITY_SHIELD", "UEFA EUROPA LEAGUE": "UEFA_CUP", "UEFA SUPER CUP": "UEFA_SUPER_CUP",
          "FIFA CLUB WORLD CUP": "CLUB_WORLD_CUP", "Intercontinental Cup": "INTERCONTINENTAL_CUP",
          "UEFA CUP WINNERS' CUP": "CUP_WINNERS_CUP", "FOOTBALL LEAGUE DIVISION TWO": "SECOND_DIV"}
try:
    import openpyxl
    wb = openpyxl.load_workbook(os.path.join(REPO, "data/inputs/seasonal_titles_original.xlsx"), read_only=True, data_only=True)
    for r in wb["Titles"].iter_rows(values_only=True):
        if not r or r[1] not in WB_MAP:
            continue
        for y in [x for x in r[2:] if isinstance(x, int)]:
            if r[1] in CALENDAR_YEAR_ROWS:   # one-off matches dated by calendar year (owner ruling 2026-12-04)
                sid = f"{y}-{str(y + 1)[2:]}"
            else:
                sid = f"{y - 1}-{str(y)[2:]}"
            code = WB_MAP[r[1]] or ("PREMIER_LEAGUE" if y >= 1993 else "FIRST_DIV")
            if sid not in TITLES.get(code, set()):
                REPORT["workbook_vs_trophy_room"].append(f"workbook {r[1]} {y} -> {code} {sid} not in trophy room")
except Exception as exc:  # noqa: BLE001
    REPORT["workbook_vs_trophy_room"].append(str(exc))
honor_rows = []
apps_by = collections.defaultdict(int)
for r in comp_rows:
    apps_by[(r["canonical_player_id"], r["competition_code"], r["season_id"])] += r["appearances"]
final_by = {(f["canonical_player_id"], f["competition_code"], f["season_id"]) for f in finals_rows}
for code, ss in TITLES.items():
    for sid in ss:
        for (pid, c, s), n in apps_by.items():
            if c == code and s == sid and n > 0:
                inv = "final_appearance" if (pid, c, s) in final_by else "competition_appearance"
                if code in ("CHARITY_SHIELD", "UEFA_SUPER_CUP", "INTERCONTINENTAL_CUP") :
                    inv = "final_appearance"
                row = {"canonical_player_id": pid, "competition_code": code, "season_id": sid,
                       "title_involvement": inv, "title_involvement_status": "calculated",
                       "title_date": WIN_DATE.get((code, sid)), "title_date_status": "observed" if WIN_DATE.get((code, sid)) else "unknown",
                       "title_date_approximate": False if WIN_DATE.get((code, sid)) else None,
                       "needs_review": False,
                       "other_contribution_note": "Shared Charity Shield." if (code == "CHARITY_SHIELD" and sid in SHARED) else None}
                if validate(HonorsRecord, row, f"honor {pid} {code} {sid}"):
                    honor_rows.append(row)
                    src("mufc_honors", f"{pid}|{code}|{sid}", TROPHY_URL, pid, "derived", "HONOR_FROM_TITLE_AND_APPEARANCE_v1")
# cup progress for every non-league competition-season, from the last match's round name
def stage_of(rnd):
    r = (rnd or "").lower()
    if r.startswith("final") or r == "final":
        return "final"
    if "semi" in r:
        return "semi_final"
    if "quarter" in r:
        return "quarter_final"
    if "round of 16" in r or "last 16" in r or "last of 16" in r or "1st k.o." in r:
        return "round_of_16"
    if "round of 32" in r:
        return "round_of_32"
    if "league stage" in r:
        return "league_phase"
    if "phase 02" in r:
        return "second_group_stage"
    if "group" in r or "matchday" in r or "phase 01" in r:
        return "group_stage"
    if "play off" in r and "knock" in r:
        return "knockout_play_off"
    if "qualif" in r or "prelim" in r or "play off" in r or "playoff" in r:
        return "qualifying"
    return "earlier_round"


LEAGUES = ("FIRST_DIV", "SECOND_DIV", "PREMIER_LEAGUE", "TEST_MATCH")
CURRENT = max(m["season_id"] for m in MATCH_BY_DATE.values())
for (code, sid), mr in sorted(LAST_MATCH.items(), key=lambda kv: (kv[0][1], kv[0][0])):
    if code in LEAGUES:
        continue
    st = stage_of(mr["raw_round_name"])
    if sid == CURRENT:
        outcome = "in_progress"
    elif sid in TITLES.get(code, set()):
        outcome = "champion"
    elif st == "final":
        outcome = "runner_up"
    else:
        outcome = "eliminated"
    fmt = "group_and_knockout" if any(stage_of(m["raw_round_name"]) in ("group_stage", "second_group_stage", "league_phase")
                                      for m in filter(counted, MATCH_BY_DATE.values()) if m["competition_code"] == code and m["season_id"] == sid) else "knockout"
    shared = code == "CHARITY_SHIELD" and sid in SHARED
    row = {"season_id": sid, "competition_code": code, "competition_format": fmt, "progress_outcome": outcome,
           "progress_outcome_status": "calculated", "stage_reached": "final" if code in ("CHARITY_SHIELD", "UEFA_SUPER_CUP") else st,
           "stage_reached_status": "calculated", "raw_stage_name": mr["raw_round_name"] or None,
           "final_position_status": "not_applicable", "league_participants_status": "not_applicable",
           "progress_note": ("Shared Charity Shield." if shared else None) if st != "earlier_round" else
                            ((("Shared Charity Shield. " if shared else "") + "Numbered round; its depth relative to the final varies by era (see raw_stage_name).").strip()),
           "needs_review": outcome == "eliminated" and mr["result"] not in ("loss",) and "agg" not in (mr["raw_round_name"] or "")}
    if validate(CompetitionProgress, row, f"progress {sid} {code}"):
        progress_rows.append(row)
        src("mufc_competition_progress", f"{sid}|{code}", mr["source_url"], None, "derived", "PROGRESS_FROM_LAST_MATCH_ROUND_v1")

# ---------------------------------------------------------------------------
# Historical notes (dataset 9)
# ---------------------------------------------------------------------------
notes = []
nid = 0


def add_note(pid, date, cat, text, sig, season=None, comp=None):
    global nid
    nid += 1
    r = {"note_id": f"N{nid:05d}", "canonical_player_id": pid, "event_date": date, "event_date_status": "observed" if date else None,
         "event_date_approximate": False if date else None, "event_season": season, "event_season_status": "observed" if season else None,
         "note_category": cat, "note_text": text, "historical_significance": sig, "linked_competition_code": comp, "linked_season_id": season}
    if validate(HistoricalNote, r, f"note {pid}"):
        notes.append(r)
    return r["note_id"]


msoup = BeautifulSoup(open(os.path.join(RAW, "misc_munich_58_munich.html"), encoding="utf-8", errors="replace").read(), "lxml")
munich_killed = ["bent_geoff", "byrne_roger", "colman_eddie", "edwards_duncan", "jones_mark", "pegg_david", "taylor_thomas", "whelan_william"]
munich_survived = ["charlton_bobby", "foulkes_william", "gregg_harry", "blanchflower_jackie", "berry_johnny"]
event_players = []
for slug in munich_killed:
    if slug in PID:
        when = "1958-02-21" if slug == "edwards_duncan" else "1958-02-06"
        text = ("Died 15 days after the Munich air disaster of 6 February 1958, from injuries sustained in the crash." if slug == "edwards_duncan"
                else "Killed in the Munich air disaster on 6 February 1958, returning from a European Cup quarter-final against Red Star Belgrade.")
        n = add_note(PID[slug], when, "club_history_event", text, "One of eight Manchester United players who lost their lives at Munich.", "1957-58")
        event_players.append((PID[slug], "died", n))
for slug in munich_survived:
    if slug in PID:
        extra = {"blanchflower_jackie": " The injuries ended his playing career.", "berry_johnny": " He never played football again because of his injuries."}.get(slug, "")
        n = add_note(PID[slug], "1958-02-06", "club_history_event", "Survived the Munich air disaster on 6 February 1958." + extra,
                     "A survivor of the club's worst tragedy.", "1957-58")
        event_players.append((PID[slug], "career_ended" if extra else "survived", n))
for r in notes:
    src("mufc_historical_notes", r["note_id"], MUNICH_URL, r["canonical_player_id"], "normalized")
# captaincy notes
for years, name, slug in tenures:
    if slug in PID:
        nid_ = add_note(PID[slug], None, "captaincy", f"Club captain {years} (MUFCInfo club captains list).",
                        "Recognised as a Manchester United club captain.")
        src("mufc_historical_notes", nid_, CAPTAINS_URL, PID[slug], "normalized")

BALLON_URL = "https://www.mufcinfo.com/manupag/ballon-dor-winners/ballon-dor-winners.htm"
bsoup = BeautifulSoup(open(os.path.join(RAW, "misc_ballon-dor-winners_ballon-dor-winners.htm"), encoding="utf-8", errors="replace").read(), "lxml")
for tr in bsoup.find_all("tr"):
    if tr.find("table"):
        continue
    a = tr.find("a", href=re.compile("a-z_player_archive_pages"))
    t = re.sub(r"\s+", " ", tr.get_text(" ")).strip()
    m = re.search(r"Ballon d'Or Winner (\d{4})", t)
    if a and m:
        slug = a["href"].split("/")[-1][:-5]
        if slug in PID:
            y = m.group(1)
            n_ = add_note(PID[slug], y, "other", f"Won the Ballon d'Or for {y} while a Manchester United player (individual award).",
                          "One of the club's Ballon d'Or winners.", f"{y}-{str(int(y) + 1)[2:]}")
            src("mufc_historical_notes", n_, BALLON_URL, PID[slug], "normalized")

# ---------------------------------------------------------------------------
# International careers (dataset 7): caps stated in MUFCInfo biographies only
# ---------------------------------------------------------------------------
from src.schema.international_careers import InternationalCareer  # noqa: E402
NATIONS = {
    "England": ("ENG", "England", "The Football Association", None, None),
    "Scotland": ("SCO", "Scotland", "Scottish Football Association", None, None),
    "Wales": ("WAL", "Wales", "Football Association of Wales", None, None),
    "Northern Ireland": ("NIR", "Northern Ireland", "Irish Football Association", None, None),
    "Republic of Ireland": ("IRL", "Republic of Ireland", "Football Association of Ireland", None, None),
    "the Republic of Ireland": ("IRL", "Republic of Ireland", "Football Association of Ireland", None, None),
    "Ireland": ("IRE_IFA", "Ireland (Irish FA, pre-partition)", "Irish Football Association", None, "1921"),
}
NATIONS.setdefault("Australia", ("AUS", "Australia", None, None, None))
NATIONS.setdefault("Norway", ("NOR", "Norway", None, None, None))
NATIONS.setdefault("Norwegian", NATIONS["Norway"])
NATIONS.setdefault("Welsh", NATIONS["Wales"])
NATIONS.setdefault("Principality", NATIONS["Wales"])
NATIONS.setdefault("Socceroos", NATIONS["Australia"])
NATIONS.setdefault("Netherlands", ("NED", "Netherlands", None, None, None))
NATIONS.setdefault("Holland", ("NED", "Holland", None, None, None))
NATIONS.setdefault("France", ("FRA", "France", None, None, None))
NATIONS.setdefault("Portugal", ("POR", "Portugal", None, None, None))
NATIONS.setdefault("Brazil", ("BRA", "Brazil", None, None, None))
NATIONS.setdefault("Argentina", ("ARG", "Argentina", None, None, None))
NATIONS.setdefault("Spain", ("ESP", "Spain", None, None, None))
NATIONS.setdefault("Italy", ("ITA", "Italy", None, None, None))
NATIONS.setdefault("Germany", ("GER", "Germany", None, None, None))
NATIONS.setdefault("West Germany", ("FRG", "West Germany", None, None, None))
NATIONS.setdefault("Denmark", ("DEN", "Denmark", None, None, None))
NATIONS.setdefault("Sweden", ("SWE", "Sweden", None, None, None))
NATIONS.setdefault("Belgium", ("BEL", "Belgium", None, None, None))
NATIONS.setdefault("Uruguay", ("URU", "Uruguay", None, None, None))
NATIONS.setdefault("Ecuador", ("ECU", "Ecuador", None, None, None))
NATIONS.setdefault("Serbia", ("SRB", "Serbia", None, None, None))
NATIONS.setdefault("Cameroon", ("CMR", "Cameroon", None, None, None))
NATIONS.setdefault("Ivory Coast", ("CIV", "Ivory Coast", None, None, None))
NATIONS.setdefault("Morocco", ("MAR", "Morocco", None, None, None))
NATIONS.setdefault("Mexico", ("MEX", "Mexico", None, None, None))
NATIONS.setdefault("Chile", ("CHI", "Chile", None, None, None))
NATIONS.setdefault("Paraguay", ("PAR", "Paraguay", None, None, None))
NATIONS.setdefault("Colombia", ("COL", "Colombia", None, None, None))
NATIONS.setdefault("United States", ("USA", "United States", None, None, None))
NATIONS.setdefault("Canada", ("CAN", "Canada", None, None, None))
NATIONS.setdefault("Japan", ("JPN", "Japan", None, None, None))
NATIONS.setdefault("South Korea", ("KOR", "South Korea", None, None, None))
NATIONS.setdefault("China", ("CHN", "China", None, None, None))
NATIONS.setdefault("Czech Republic", ("CZE", "Czech Republic", None, None, None))
NATIONS.setdefault("Russia", ("RUS", "Russia", None, None, None))
NATIONS.setdefault("Ukraine", ("UKR", "Ukraine", None, None, None))
NATIONS.setdefault("Poland", ("POL", "Poland", None, None, None))
NATIONS.setdefault("Switzerland", ("SUI", "Switzerland", None, None, None))
NATIONS.setdefault("Austria", ("AUT", "Austria", None, None, None))
NATIONS.setdefault("Greece", ("GRE", "Greece", None, None, None))
NATIONS.setdefault("Turkey", ("TUR", "Turkey", None, None, None))
NATIONS.setdefault("Bulgaria", ("BUL", "Bulgaria", None, None, None))
NATIONS.setdefault("Croatia", ("CRO", "Croatia", None, None, None))
NATIONS.setdefault("Slovenia", ("SVN", "Slovenia", None, None, None))
NATIONS.setdefault("Iceland", ("ISL", "Iceland", None, None, None))
NATIONS.setdefault("Finland", ("FIN", "Finland", None, None, None))
NATIONS.setdefault("Nigeria", ("NGA", "Nigeria", None, None, None))
NATIONS.setdefault("Ghana", ("GHA", "Ghana", None, None, None))
NATIONS.setdefault("Senegal", ("SEN", "Senegal", None, None, None))
NATIONS.setdefault("Egypt", ("EGY", "Egypt", None, None, None))
NATIONS.setdefault("South Africa", ("RSA", "South Africa", None, None, None))
NATIONS.setdefault("Trinidad and Tobago", ("TRI", "Trinidad and Tobago", None, None, None))
NATIONS.setdefault("Jamaica", ("JAM", "Jamaica", None, None, None))
NATIONS.setdefault("Peru", ("PER", "Peru", None, None, None))
NATIONS.setdefault("Venezuela", ("VEN", "Venezuela", None, None, None))
NATIONS.setdefault("Slovakia", ("SVK", "Slovakia", None, None, None))
NATIONS.setdefault("Hungary", ("HUN", "Hungary", None, None, None))
NATIONS.setdefault("Romania", ("ROU", "Romania", None, None, None))
NATIONS.setdefault("Israel", ("ISR", "Israel", None, None, None))
NATIONS.setdefault("New Zealand", ("NZL", "New Zealand", None, None, None))
NATIONS.setdefault("Albania", ("ALB", "Albania", None, None, None))
NATIONS.setdefault("Guinea", ("GUI", "Guinea", None, None, None))
NATIONS.setdefault("Mali", ("MLI", "Mali", None, None, None))
NATIONS.setdefault("Scotland", ("SCO", "Scotland", None, None, None))
NATIONS.setdefault("Bosnia and Herzegovina", ("BIH", "Bosnia and Herzegovina", None, None, None))
NATIONS.setdefault("Montenegro", ("MNE", "Montenegro", None, None, None))
NATIONS.setdefault("Gabon", ("GAB", "Gabon", None, None, None))
NATIONS.setdefault("Algeria", ("ALG", "Algeria", None, None, None))
NATIONS.setdefault("Tunisia", ("TUN", "Tunisia", None, None, None))
NATIONS.setdefault("Ireland", ("IRE_IFA", "Ireland", None, None, None))
WORDNUM = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve".split())}
COUNTRY_RE = r"(?:the\s+)?([A-Z][A-Za-z]+(?:\s(?:[A-Z][a-z]+|of\s[A-Z][a-z]+))*)"
CAP_RE = re.compile(r"\b(?:earned|won|gained|collected|winning|earning|gaining|made)\s+(over\s+|more than\s+)?(\d{1,3}|" + "|".join(WORDNUM) +
                    r")\s+(?:full\s+|senior\s+|international\s+)?caps?\s+(?:for|with)\s+" + COUNTRY_RE)
BAD = re.compile(r"youth|under-?\d|u-?\d\d|junior|amateur|schoolboy|league xi|b team|olympic|wartime|victory", re.I)
intl_rows, nations_used = [], {}
for p in players:
    bio_path = os.path.join(RAW, "players", p["slug"] + ".html")
    t = re.sub(r"\s+", " ", BeautifulSoup(open(bio_path, encoding="utf-8", errors="replace").read(), "lxml").get_text(" "))
    i = t.find("Biography")
    bio = t[i:i + 6000] if i >= 0 else ""
    found = {}
    for m in CAP_RE.finditer(bio):
        sent_start = bio.rfind(".", 0, m.start()) + 1
        sentence = bio[sent_start:bio.find(".", m.end()) + 1]
        if BAD.search(sentence):
            continue
        country = re.sub(r"\s+national.*$", "", m.group(3)).strip()
        if country not in NATIONS:
            REPORT["caps_country_unmapped"].append(f"{p['slug']}: {country}")
            continue
        n = m.group(2)
        n = int(n) if n.isdigit() else WORDNUM[n.lower()]
        code = NATIONS[country][0]
        if code in found:
            continue
        found[code] = (n, "at_least" if m.group(1) else "exact")
    for code, (n, prec) in found.items():
        row = {"canonical_player_id": PID[p["slug"]], "nation_code": code, "caps": n, "caps_status": "observed", "caps_precision": prec}
        from src.schema.international_careers import _METRIC_NAMES as INTL_METRICS
        for name in INTL_METRICS:
            row.setdefault(f"{name}_status", "unknown")
        if validate(InternationalCareer, row, f"intl {p['slug']} {code}"):
            intl_rows.append(row)
            nations_used[code] = next(v for v in NATIONS.values() if v[0] == code)
            src("international_careers", f"{row['canonical_player_id']}|{code}", PLAYER_URL.format(p["slug"]), row["canonical_player_id"], "normalized")
REPORT["international_scope"].append("Caps taken only from explicit biography sentences ('earned N caps for Country'); other international fields not collected.")

# ---------------------------------------------------------------------------
# Club history (Part 8)
# ---------------------------------------------------------------------------
WIKI_CLUB = "https://en.wikipedia.org/wiki/Manchester_United_F.C."
WIKI_HIST = "https://en.wikipedia.org/wiki/History_of_Manchester_United_F.C._(1878%E2%80%931945)"
CH_MUFC = "https://find-and-update.company-information.service.gov.uk/company/00095489"
identities = [
    {"identity_code": "NEWTON_HEATH_LYR", "official_name": "Newton Heath LYR Football Club", "short_name": "Newton Heath LYR",
     "organization_type": "works_team", "organization_type_status": "observed", "start_date": "1878-03-05", "start_date_status": "observed",
     "end_date": "1892", "end_date_status": "observed",
     "identity_note": "Works team of the Lancashire and Yorkshire Railway's Carriage and Wagon department. Founding date 5 March 1878 per Wikipedia (MUFCInfo dates the club from 1878). The club had left the railway company and dropped 'LYR' by the start of 1892-93 (Wikipedia); exact date not given.",
     "needs_review": False},
    {"identity_code": "NEWTON_HEATH", "official_name": "Newton Heath Football Club", "short_name": "Newton Heath",
     "organization_type": "limited_company", "organization_type_status": "observed", "start_date": "1892", "start_date_status": "observed",
     "end_date": "1902-04-24", "end_date_status": "observed", "predecessor_identity_code": "NEWTON_HEATH_LYR",
     "identity_note": "Independent of the railway and a limited company from 1892 (Wikipedia). Played as Newton Heath in the Football League from 1892-93 (MUFCInfo).",
     "needs_review": False},
    {"identity_code": "MANCHESTER_UNITED", "official_name": "Manchester United Football Club", "short_name": "Manchester United",
     "organization_type": "limited_company", "organization_type_status": "observed", "start_date": "1902-04-24", "start_date_status": "observed",
     "predecessor_identity_code": "NEWTON_HEATH",
     "identity_note": "Renamed on 24 April 1902 after John Henry Davies and other investors rescued the club (Wikipedia). The current company, Manchester United Football Club Limited (Companies House 00095489), was incorporated on 31 October 1907.",
     "needs_review": False},
]
for r in identities:
    src("mufc_club_identities", r["identity_code"], WIKI_CLUB, None, "normalized")
src("mufc_club_identities", "MANCHESTER_UNITED", CH_MUFC, None, "normalized")
identities = [r for r in identities if validate(CH.ClubIdentity, r, f"identity {r['identity_code']}")]

seasons_out = []
all_seasons = sorted(set(LEAGUE) | {r["season_id"] for r in comp_rows})
for sid in all_seasons:
    y = int(sid[:4])
    d = LEAGUE.get(sid)
    stype = "regular"
    if sid == "1939-40":
        stype = "abandoned"
    elif sid == CURRENT_SEASON:
        stype = "in_progress"
    code = DIVCODE[re.match(r"(Div \d|Prem)", d["div"]).group(1)] if d else None
    r = {"season_id": sid, "season_type": stype, "identity_code": "MANCHESTER_UNITED" if y >= 1902 else ("NEWTON_HEATH" if y >= 1892 else "NEWTON_HEATH_LYR"),
         "league_competition_code": code, "league_competition_code_status": "observed" if code else ("not_applicable" if y < 1892 else "unknown"),
         "league_tier": TIER.get(code), "league_tier_status": "observed" if code else ("not_applicable" if y < 1892 else "unknown"),
         "season_note": None, "needs_review": y < 1892}
    if y < 1892:
        r["season_note"] = ("Before Football League membership. FA Cup, Manchester Senior Cup and Lancashire Cup matches are official "
                             "cup matches (owner ruling 2026-12-05); friendlies are not competitive.")  # see tools/fixes/fix_player_tables.py for league codes and added seasons
    if validate(CH.Season, r, f"season {sid}"):
        seasons_out.append(r)
        src("mufc_seasons", sid, LEAGUE_URL, None, "normalized")

events = []
eid = 0


def add_event(**kw):
    global eid
    eid += 1
    r = {"event_id": f"CE{eid:05d}", "needs_review": False}
    r.update(kw)
    if validate(CH.ClubEvent, r, f"event {r['event_id']}"):
        events.append(r)
    return r["event_id"]


ev_munich = add_event(event_date="1958-02-06", event_date_status="observed", event_season="1957-58", event_season_status="observed",
                      event_category="disaster", event_title="Munich air disaster",
                      event_text="British European Airways Flight 609 crashed on take-off at Munich-Riem Airport while carrying the team home from a European Cup quarter-final in Belgrade. Twenty-three people died, including eight Manchester United players and three club officials.",
                      historical_significance="The darkest day in the club's history; the team was rebuilt by Sir Matt Busby and won the European Cup a decade later.",
                      linked_season_id="1957-58")
for pid, inv, n in event_players:
    pass
bridge = []
for pid, inv, n in event_players:
    r = {"event_id": ev_munich, "canonical_player_id": pid, "involvement_code": inv, "player_note_id": n, "needs_review": False}
    if validate(CH.ClubEventPlayer, r, f"bridge {pid}"):
        bridge.append(r)
prev = None
for sid, d in sorted(LEAGUE.items()):
    if "(R)" in d["div"] or "(P)" in d["div"]:
        up = "(P)" in d["div"]
        code = DIVCODE[re.match(r"(Div \d|Prem)", d["div"]).group(1)]
        add_event(event_season=sid, event_season_status="observed", event_category="promotion" if up else "relegation",
                  event_title=("Promoted to the First Division" if up else "Relegated to the Second Division"),
                  event_text=f"Finished {d['pos']} in the {COMPS[[k for k, v in COMPS.items() if v[0] == code][0]][1]} in {sid} and was {'promoted' if up else 'relegated'} for the following season (MUFCInfo league history).",
                  historical_significance=("Return to the top division." if up else "Dropped out of the top division."),
                  linked_competition_code=code, linked_season_id=sid)
add_event(event_season="1914-15", event_season_status="observed", event_category="wartime_suspension", event_title="Football League suspended for the First World War",
          event_text="The Football League closed down at the end of the 1914-15 season; regional leagues were played until the League resumed in 1919-20 (MUFCInfo league history).",
          historical_significance="No competitive first-team football from 1915-16 to 1918-19.", event_date="1915", event_date_status="observed", event_end_date="1919", event_end_date_status="observed")
add_event(event_season="1939-40", event_season_status="observed", event_category="wartime_suspension", event_title="Football League suspended for the Second World War",
          event_text="The Football League closed down at the start of the 1939-40 season after three matches; regional leagues were played until the League resumed in 1946-47 (MUFCInfo league history).",
          historical_significance="No competitive first-team league football from 1939-40 to 1945-46.", event_date="1939", event_date_status="observed", event_end_date="1946", event_end_date_status="observed")
add_event(event_date="1886-10-30", event_date_status="observed", event_season="1886-87", event_season_status="observed", event_category="first_or_last",
          event_title="First competitive match", event_text="Newton Heath played its first competitive match, an FA Cup first-round tie away to Fleetwood Rangers (MUFCInfo).",
          historical_significance="Start of the club's competitive record.", linked_competition_code="FA_CUP", linked_season_id="1886-87")
add_event(event_date="1878-03-05", event_date_status="observed", event_category="founding",
          event_title="Newton Heath LYR founded", event_text="The Lancashire and Yorkshire Railway's Carriage and Wagon department at Newton Heath formed a works football team, Newton Heath LYR (Wikipedia).",
          historical_significance="Origin of the club.", linked_identity_code="NEWTON_HEATH_LYR")
add_event(event_date="1902-04-24", event_date_status="observed", event_season="1901-02", event_season_status="observed", event_category="name_change",
          event_title="Newton Heath renamed Manchester United", event_text="After local businessmen led by John Henry Davies rescued the club from bankruptcy, it was renamed Manchester United Football Club on 24 April 1902 (Wikipedia).",
          historical_significance="The club's present name.", linked_identity_code="MANCHESTER_UNITED")
add_event(event_date="1907-10-31", event_date_status="observed", event_season="1907-08", event_season_status="observed", event_category="organizational_change",
          event_title="Manchester United Football Club Limited incorporated", event_text="The company Manchester United Football Club Limited (Companies House 00095489) was incorporated on 31 October 1907.",
          historical_significance="The legal entity that still runs the club.", linked_identity_code="MANCHESTER_UNITED")

# ---------------------------------------------------------------------------
# Sources (dataset 10)
# ---------------------------------------------------------------------------
src_rows = []
for i, (ds, key, url, pid, origin, rule) in enumerate(SOURCES, 1):
    r = {"observation_id": f"O{i:06d}", "canonical_player_id": pid, "target_dataset": ds, "target_row_key": key, "source": ("wikipedia" if "wikipedia.org" in url else "companies_house" if "company-information" in url else MUFC),
         "source_url": url, "source_player_id": url.split("/")[-1][:-5] if pid and "a-z_player_archive_pages" in url else None,
         "retrieved_at": RETRIEVED, "data_origin": origin, "verification_status": "single_source", "confidence": "medium",
         "derivation_rule": rule if origin == "derived" else None, "conflict_status": "none"}
    if r["data_origin"] == "derived" and not r["derivation_rule"]:
        r["derivation_rule"] = "UNSPECIFIED"
    if validate(SourceObservation, r, f"source {i}"):
        src_rows.append(r)

# ---------------------------------------------------------------------------
# Write
# ---------------------------------------------------------------------------
F = lambda model: list(model.model_fields)  # noqa: E731

# ---------------------------------------------------------------------------
# Grounds (27) and home-ground periods (28) from home matches in the match register
# ---------------------------------------------------------------------------
def gcode(name):
    return re.sub(r"[^A-Z0-9]+", "_", re.sub(r",?\s*\(.*\)", "", name).upper()).strip("_")


def next_day(d):
    return (dt.date.fromisoformat(d) + dt.timedelta(days=1)).isoformat()


home = sorted((m for m in MATCH_BY_DATE.values() if counted(m) and m["venue_type"] == "home" and m["ground_name"]), key=lambda m: m["match_date"])
runs = []
for m in home:
    if runs and runs[-1]["g"] == m["ground_name"]:
        runs[-1]["end"], runs[-1]["n"] = m["match_date"], runs[-1]["n"] + 1
    else:
        runs.append({"g": m["ground_name"], "start": m["match_date"], "end": m["match_date"], "n": 1, "url": m["source_url"]})
ground_rows, gname_rows, home_rows = {}, [], []
for r in runs:
    c = gcode(r["g"])
    if c not in ground_rows:
        ground_rows[c] = {"ground_code": c, "primary_name": re.sub(r",?\s*\(.*\)", "", r["g"]).strip(), "opened_date_status": "unknown",
                          "closed_date_status": "unknown", "locality_status": "unknown", "needs_review": False,
                          "ground_note": f"Name as given in MUFCInfo match records: '{r['g']}'. Location, opening and closing dates not yet sourced."}
        gname_rows.append({"ground_code": c, "ground_name": r["g"], "start_date": r["start"], "start_date_status": "calculated"})
# primary periods: long runs at a ground the club returns to or stays at; temporary: long runs between primary runs; occasional: short runs
long_runs = [r for r in runs if r["n"] >= 10]
primary_order = []
for r in long_runs:
    c = gcode(r["g"])
    if not primary_order or primary_order[-1] != c:
        primary_order.append(c)
temporary = set()
for i in range(1, len(primary_order) - 1):
    if primary_order[i - 1] == primary_order[i + 1]:
        temporary.add(primary_order[i])
prim_periods = []
for r in long_runs:
    c = gcode(r["g"])
    if c in temporary:
        continue
    if prim_periods and prim_periods[-1][0] == c:
        continue
    prim_periods.append([c, r["start"], r["url"]])
for i, (c, start, url) in enumerate(prim_periods):
    end = prim_periods[i + 1][1] if i + 1 < len(prim_periods) else None
    home_rows.append({"ground_code": c, "start_date": start, "start_date_status": "calculated", "end_date": end,
                      "end_date_status": "calculated" if end else None, "home_ground_type": "primary", "team_code": "first_team", "needs_review": False})
for r in runs:
    c = gcode(r["g"])
    if any(h["ground_code"] == c and h["home_ground_type"] == "primary" and h["start_date"] <= r["start"] and (h["end_date"] is None or r["start"] < h["end_date"]) for h in home_rows):
        continue
    typ = "temporary" if (c in temporary and r["n"] >= 10) else "occasional"
    prev_t = [h for h in home_rows if h["ground_code"] == c and h["home_ground_type"] == "temporary"]
    if typ == "temporary" and prev_t:
        prev_t[-1]["end_date"] = next_day(r["end"])   # merge temporary runs split by one-off games elsewhere
        continue
    home_rows.append({"ground_code": c, "start_date": r["start"], "start_date_status": "calculated", "end_date": next_day(r["end"]),
                      "end_date_status": "calculated", "home_ground_type": typ, "team_code": "first_team", "needs_review": typ == "temporary"})
first_home = home[0]["match_date"]
REPORT["grounds"].append(f"Home-ground periods are calculated from first/last home matches; the first competitive home match in the register is {first_home}, so earlier grounds (pre-1890 North Road use) are not covered.")
for g in ground_rows.values():
    validate(CH.Ground, g, f"ground {g['ground_code']}")
for g in gname_rows:
    validate(CH.GroundName, g, f"ground_name {g['ground_code']}")
    src("ground_names", f"{g['ground_code']}|{g['start_date']}", MATCH_URL.format(g["start_date"]), None, "derived", "GROUND_NAME_FIRST_HOME_MATCH_v1")
home_rows.sort(key=lambda h: h["start_date"])
for h in home_rows:
    validate(CH.HomeGround, h, f"home_ground {h['ground_code']} {h['start_date']}")
    src("mufc_home_grounds", f"{h['ground_code']}|{h['start_date']}", MATCH_URL.format(h["start_date"]), None, "derived", "HOME_GROUND_FROM_MATCH_RUNS_v1")

write("mufc_players.csv", player_rows, F(MufcPlayer))
write("grounds.csv", list(ground_rows.values()), F(CH.Ground))
write("ground_names.csv", gname_rows, F(CH.GroundName))
write("mufc_home_grounds.csv", home_rows, F(CH.HomeGround))
match_app_rows = [r for r in match_app_rows if validate(MatchAppearance, r, f"match_app {r['match_id']} {r['canonical_player_id']}")]
write("mufc_match_appearances.csv", match_app_rows, F(MatchAppearance))
write("player_source_identities.csv",
      [{"canonical_player_id": PID[p["slug"]], "source": MUFC, "source_player_id": p["slug"], "source_url": PLAYER_URL.format(p["slug"])} for p in players],
      ["canonical_player_id", "source", "source_player_id", "source_url"])
write("competitions.csv", comp_ref, F(Competition))
write("mufc_competition_stats.csv", comp_rows, F(CompetitionStats))
write("mufc_seasonal_stats.csv", season_rows, F(SeasonalStats))
write("mufc_seasonal_breakdown.csv", breakdown_rows, F(SeasonalBreakdown))
finals_rows.sort(key=lambda r: (r["season_id"], r["competition_code"], r["final_match_marker"], r["canonical_player_id"]))
write("mufc_finals.csv", finals_rows, F(FinalsRecord))
honor_rows.sort(key=lambda r: (r["season_id"], r["competition_code"], r["canonical_player_id"]))
write("mufc_honors.csv", honor_rows, F(HonorsRecord))
write("mufc_seasonal_captaincy.csv", cap_rows, F(SeasonalCaptaincy))
write("mufc_competition_progress.csv", progress_rows, F(CompetitionProgress))
write("mufc_squad_membership.csv", membership_rows, F(SquadMembership))
write("mufc_historical_notes.csv", notes, F(HistoricalNote))
write("mufc_club_identities.csv", identities, F(CH.ClubIdentity))
write("mufc_seasons.csv", seasons_out, F(CH.Season))
write("mufc_club_events.csv", events, F(CH.ClubEvent))
write("mufc_club_event_players.csv", bridge, F(CH.ClubEventPlayer))
write("international_careers.csv", intl_rows, F(InternationalCareer))
write("nations.csv", [{"nation_code": v[0], "normalized_name": v[1], "governing_body": v[2], "valid_to_year": v[4]} for v in nations_used.values()],
      ["nation_code", "normalized_name", "governing_body", "valid_to_year"])
write("sources.csv", src_rows, F(SourceObservation))
with open(os.path.join(OUT, "_build_report.json"), "w") as f:
    json.dump({k: v for k, v in REPORT.items()}, f, indent=1)
print({k: len(v) for k, v in REPORT.items()})
print("academy matches:", academy_hits)
