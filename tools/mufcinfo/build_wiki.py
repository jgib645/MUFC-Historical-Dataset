"""Add Wikipedia data to the built tables.

Usage: python3 build_wiki.py REPO_DIR WIKI_JSONL OUT_DIR
Run after build.py. Writes:
  external_player_season_stats.csv  (dataset 32, Wikipedia figures as reported)
  wiki_comparison.csv               (review file: MUFCInfo vs Wikipedia per player-season-group)
and updates international_careers.csv / nations.csv / sources.csv with Wikipedia national-team totals.
"""
import collections
import csv
import json
import os
import re
import sys
import unicodedata

REPO, WIKI, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
sys.path.insert(0, REPO)
from src.schema.external_season_stats import ExternalSeasonStats  # noqa: E402
from src.schema.international_careers import InternationalCareer  # noqa: E402
from src.schema.sources import SourceObservation  # noqa: E402

RETRIEVED = os.environ.get("WIKI_RETRIEVED_AT", "2026-12-05T00:30:00Z")
REPORT = collections.defaultdict(list)

GROUP = {"League": "league", "First Division": "league", "Second Division": "league", "Alliance": "non_league",
         "FA Cup": "fa_cup", "League Cup": "league_cup", "EFL Cup": "league_cup", "Rumbelows Cup": "league_cup",
         "Littlewoods Cup": "league_cup", "Milk Cup": "league_cup", "Europe": "europe", "European Cup": "europe",
         "UEFA Cup": "europe", "Champions League": "europe", "Cup Winners' Cup": "europe", "Inter-Cities Fairs Cup": "europe",
         "Other": "other", "Charity Shield": "other", "Community Shield": "other", "Club World Championship": "other",
         "Total": "total"}
OUR_GROUP = {"FIRST_DIV": "league", "SECOND_DIV": "league", "PREMIER_LEAGUE": "league", "FA_CUP": "fa_cup",
             "LEAGUE_CUP": "league_cup", "EUROPEAN_CUP": "europe", "UEFA_CUP": "europe", "CUP_WINNERS_CUP": "europe",
             "FAIRS_CUP": "europe", "UEFA_SUPER_CUP": "other", "CHARITY_SHIELD": "other", "INTERCONTINENTAL_CUP": "other",
             "CLUB_WORLD_CUP": "other", "TEST_MATCH": "other", "WATNEY_CUP": "other", "ANGLO_ITALIAN_CUP": "other",
             "FOOTBALL_LEAGUE_SUPER_CUP": "other", "CENTENARY_TROPHY": "other", "LANCASHIRE_CUP": "other"}
TRANS = str.maketrans({"ø": "o", "Ø": "O", "æ": "ae", "Æ": "AE", "ß": "ss", "đ": "d", "ł": "l", "ı": "i"})


def norm(s):
    s = unicodedata.normalize("NFKD", (s or "").translate(TRANS)).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"\b(jnr|snr|jr|sr)\b\.?", " ", s)
    return re.sub(r"[^a-z ]+", " ", s).split()


def read(name):
    with open(os.path.join(OUT, name), encoding="utf-8") as f:
        return list(csv.DictReader(f))


players = {r["canonical_player_id"]: r for r in read("mufc_players.csv")}
slug = {r["canonical_player_id"]: r["source_player_id"] for r in read("player_source_identities.csv")}
ours = collections.defaultdict(collections.Counter)      # (pid, sid, group) -> apps/goals
in_season = collections.defaultdict(set)
for r in read("mufc_competition_stats.csv"):
    g = OUR_GROUP[r["competition_code"]]
    for grp in (g, "total"):
        c = ours[(r["canonical_player_id"], r["season_id"], grp)]
        c["apps"] += int(r["appearances"] or 0)
        c["goals"] += int(r["goals"] or 0)
    in_season[r["season_id"]].add(r["canonical_player_id"])
reds = collections.Counter()
for r in read("mufc_seasonal_stats.csv"):
    reds[(r["canonical_player_id"], r["season_id"])] = int(r["total_red_cards"] or 0)


def name_keys(pid):
    p = players[pid]
    toks = norm(p["display_name"])
    sur_slug = norm(slug.get(pid, "").split("_")[0])
    full = " ".join(toks)
    surnames = {toks[-1]} if toks else set()
    if sur_slug:
        surnames.add(sur_slug[0])
    first = toks[0][:1] if toks else ""
    return full, surnames, first


KEYS = {pid: name_keys(pid) for pid in players}
recs = [json.loads(line) for line in open(WIKI, encoding="utf-8")]
season_recs = [r for r in recs if r["source"] == "season_page"]

TITLE = {}
DEATH_SRC = []


def match(rec):
    """Return (pid, status, level). Lower level = stronger evidence."""
    sid = rec["season_id"]
    toks = norm(rec["name"])
    if not toks:
        return None, "unmatched", 9
    full, sur, first = " ".join(toks), toks[-1], toks[0][:1]
    cands = in_season.get(sid, set())
    tests = (lambda k: k[0] == full,
             lambda k: sur in k[1] and k[2] == first,
             lambda k: sur in k[1],
             lambda k: any(t in k[1] for t in toks),          # e.g. 'Park Ji-sung' (family name first)
             lambda k: len(toks) == 1 and k[0].split()[:1] == toks)   # single names, e.g. 'Fabio'
    for level, test in enumerate(tests):
        hits = [p for p in cands if test(KEYS[p])]
        if len(hits) == 1:
            return hits[0], "matched", level
        if len(hits) > 1 and level < 2:
            return None, "ambiguous", level
    return None, "unmatched", 9


# pass 1: season rows; build title -> pid votes
votes = collections.defaultdict(collections.Counter)
matched = []
for rec in season_recs:
    pid, st, level = match(rec)
    matched.append((rec, pid, st, level))
    if pid and rec.get("wiki_title") and level <= 1:
        votes[rec["wiki_title"]][pid] += 1
for t, c in votes.items():
    if len(c) == 1:
        TITLE[t] = next(iter(c))
    else:
        pid, n = c.most_common(1)[0]
        REPORT["title_maps_to_several_players"].append(f"{t}: {dict(c)}")
        if n > sum(c.values()) / 2:
            TITLE[t] = pid
# pass 2: fill from title cache
final = []
for rec, pid, st, level in matched:
    t = rec.get("wiki_title")
    if t in TITLE and level > 1:
        if pid and pid != TITLE[t]:
            REPORT["name_vs_title_conflict"].append(f"{rec['season_id']} {rec['name']}: name->{pid} title->{TITLE[t]}")
        pid, st = TITLE[t], "matched"   # the linked article identifies the player more reliably than a weak name match
    final.append((rec, pid, st))


def triple(v, present=True):
    if not present:
        return None, "not_tracked", None
    if v is None:
        return None, "unknown", None
    return v, ("observed" if v > 0 else "zero"), "exact"


rows, cmp_rows, src_rows = [], [], []
seen = set()
sub_format = {r["season_id"] for r in season_recs if any((g.get("apps") or [0, None])[1] is not None for g in r["groups"].values())}


def add_row(rec, pid, st, label, g, page_type, yellow=None, red=None, cards=False):
    grp = GROUP.get(label)
    if grp is None:
        REPORT["unknown_wiki_label"].append(label)
        return
    apps_raw = g.get("apps")
    goals_raw = g.get("goals")
    row = {"canonical_player_id": pid, "match_status": st, "source": "wikipedia", "source_page_type": page_type,
           "source_url": rec["source_url"], "source_player_ref": rec.get("wiki_title"), "source_player_name": rec.get("name"),
           "season_id": rec["season_id"], "competition_group": grp, "raw_competition_label": label,
           "needs_review": st != "matched"}
    if apps_raw is None:
        a = s = sub = None
        a_ok = s_ok = False
    elif page_type == "season_page" and rec["season_id"] in sub_format:
        s, sub = apps_raw[0], apps_raw[1] or 0
        a, a_ok, s_ok = s + sub, True, True
    else:
        a, s, sub, a_ok, s_ok = apps_raw[0], None, None, True, False
    for name, v, present in (("appearances", a, a_ok), ("starts", s, s_ok), ("substitute_appearances", sub, s_ok),
                             ("goals", goals_raw[0] if goals_raw else None, goals_raw is not None),
                             ("yellow_cards", yellow, cards), ("red_cards", red, cards)):
        row[name], row[f"{name}_status"], row[f"{name}_precision"] = triple(v, present)
    key = (page_type, row["source_player_ref"] or row["source_player_name"], row["season_id"], label)
    if key in seen:
        REPORT["duplicate_wiki_rows"].append(str(key))
        return
    seen.add(key)
    try:
        ExternalSeasonStats(**row)
    except Exception as exc:  # noqa: BLE001
        REPORT["validation_errors"].append(f"{key}: {exc}"[:300])
        return
    rows.append(row)


for rec, pid, st in final:
    for label, g in rec["groups"].items():
        is_total = GROUP.get(label) == "total"
        add_row(rec, pid, st, label, g, "season_page", rec.get("yellow_cards") if is_total else None,
                rec.get("red_cards") if is_total else None, cards=is_total and "yellow_cards" in rec)
for rec in recs:
    if rec["source"] != "player_page":
        continue
    pid = TITLE.get(rec["wiki_title"])
    rec = dict(rec, name=None)
    for label, g in rec["groups"].items():
        lab = {"National cup": "FA Cup", "National Cup": "FA Cup", "Cup": "FA Cup", "Domestic Cup": "FA Cup",
               "League cup": "League Cup", "Football League Cup": "League Cup", "Continental": "Europe",
               "Football League First Division": "First Division"}.get(label, label)
        if lab not in GROUP and label not in GROUP:
            REPORT["unknown_wiki_label"].append(label)
            continue
        add_row(rec, pid, "matched" if pid else "unmatched", lab if lab in GROUP else label, g, "player_page")

# comparison review file
by = collections.defaultdict(dict)
for r in rows:
    if r["canonical_player_id"] is None:
        continue
    grp = r["competition_group"]
    if grp in ("europe", "other"):
        grp = "europe_and_other"
    k = (r["canonical_player_id"], r["season_id"], grp, r["source_page_type"])
    d = by[k]
    for m in ("appearances", "goals"):
        if r[m] is not None:
            d[m] = d.get(m, 0) + r[m]
    d["url"] = r["source_url"]
    if r["competition_group"] == "non_league":
        d["non_league"] = True
    if r["competition_group"] == "total" and r["red_cards_status"] in ("observed", "zero"):
        d["red"] = r["red_cards"]


def our(pid, sid, grp, m):
    if grp == "europe_and_other":
        return ours[(pid, sid, "europe")][m] + ours[(pid, sid, "other")][m]
    return ours[(pid, sid, grp)][m]


nonleague_seasons = {k[1] for k, d in by.items() if d.get("non_league")}
agree = collections.Counter()
for (pid, sid, grp, pt), d in sorted(by.items()):
    if grp == "non_league" or (grp == "total" and sid in nonleague_seasons):
        continue
    oa, og = our(pid, sid, grp, "apps"), our(pid, sid, grp, "goals")
    wa, wg = d.get("appearances"), d.get("goals")
    ok_a = wa is None or wa == oa
    ok_g = wg is None or wg == og
    agree[(pt, ok_a and ok_g)] += 1
    if not (ok_a and ok_g):
        cmp_rows.append({"canonical_player_id": pid, "display_name": players[pid]["display_name"], "season_id": sid,
                         "competition_group": grp, "wikipedia_page_type": pt, "mufcinfo_appearances": oa,
                         "wikipedia_appearances": wa, "mufcinfo_goals": og, "wikipedia_goals": wg, "wikipedia_url": d["url"]})
    if grp == "total" and "red" in d and d["red"] != reds[(pid, sid)]:
        REPORT["red_cards_wiki_vs_mufcinfo"].append(f"{pid} {sid}: wikipedia {d['red']} mufcinfo {reds[(pid, sid)]}")
REPORT["comparison_summary"].append({f"{pt} {'agree' if ok else 'differ'}": n for (pt, ok), n in agree.items()})
# coverage: our players with apps in a season that has a wiki table but no matched wiki row
covered = {(r["canonical_player_id"], r["season_id"]) for r in rows if r["canonical_player_id"] and r["source_page_type"] == "season_page"}
wiki_seasons = {r["season_id"] for r in season_recs}
missing = [(p, s) for s in wiki_seasons for p in in_season.get(s, ()) if (p, s) not in covered]
REPORT["mufcinfo_players_not_found_in_wiki_season_table"] = [f"{s} {p} {players[p]['display_name']}" for p, s in sorted(missing, key=lambda x: x[1])]
REPORT["match_status_counts"].append(dict(collections.Counter(r["match_status"] for r in rows if r["source_page_type"] == "season_page")))

# international careers from player-page national team tables
NAT = {"England": ("ENG", "England", "The Football Association", None), "Scotland": ("SCO", "Scotland", "Scottish Football Association", None),
       "Wales": ("WAL", "Wales", "Football Association of Wales", None), "Northern Ireland": ("NIR", "Northern Ireland", "Irish Football Association", None),
       "Republic of Ireland": ("IRL", "Republic of Ireland", "Football Association of Ireland", None),
       "Ireland": ("IRE_IFA", "Ireland (Irish FA, pre-partition)", "Irish Football Association", "1921")}
FIFA = {"Netherlands": "NED", "France": "FRA", "Portugal": "POR", "Brazil": "BRA", "Argentina": "ARG", "Spain": "ESP", "Italy": "ITA",
        "Germany": "GER", "West Germany": "FRG", "Denmark": "DEN", "Sweden": "SWE", "Norway": "NOR", "Belgium": "BEL", "Uruguay": "URU",
        "Ecuador": "ECU", "Serbia": "SRB", "Serbia and Montenegro": "SCG", "FR Yugoslavia": "SCG", "Cameroon": "CMR", "Ivory Coast": "CIV",
        "Morocco": "MAR", "Mexico": "MEX", "Chile": "CHI", "Paraguay": "PAR", "Colombia": "COL", "United States": "USA", "Canada": "CAN",
        "Japan": "JPN", "South Korea": "KOR", "Australia": "AUS", "Czech Republic": "CZE", "Czechoslovakia": "TCH", "Poland": "POL",
        "Russia": "RUS", "Ukraine": "UKR", "Switzerland": "SUI", "Austria": "AUT", "Greece": "GRE", "Turkey": "TUR", "Croatia": "CRO",
        "Bosnia and Herzegovina": "BIH", "Slovenia": "SVN", "Slovakia": "SVK", "Hungary": "HUN", "Romania": "ROU", "Bulgaria": "BUL",
        "Finland": "FIN", "Iceland": "ISL", "Nigeria": "NGA", "Ghana": "GHA", "Senegal": "SEN", "Egypt": "EGY", "Algeria": "ALG",
        "Tunisia": "TUN", "Mali": "MLI", "Guinea": "GUI", "DR Congo": "COD", "Zimbabwe": "ZIM", "South Africa": "RSA", "Trinidad and Tobago": "TRI",
        "Jamaica": "JAM", "Peru": "PER", "Venezuela": "VEN", "China": "CHN", "Israel": "ISR", "Estonia": "EST", "Montenegro": "MNE",
        "North Macedonia": "MKD", "Albania": "ALB", "Kosovo": "KVX", "Georgia": "GEO", "Armenia": "ARM", "Cyprus": "CYP", "Malta": "MLT",
        "New Zealand": "NZL", "Gabon": "GAB", "Burkina Faso": "BFA", "Angola": "ANG", "Mozambique": "MOZ", "Curaçao": "CUW",
        "Soviet Union": "URS", "Yugoslavia": "YUG", "Gambia": "GAM", "Iraq": "IRQ", "Gibraltar": "GIB"}
for k, c in FIFA.items():
    NAT.setdefault(k, (c, k, None, None))
intl = collections.defaultdict(lambda: {"caps": 0, "goals": 0, "goals_known": True, "url": None, "years": []})
for rec in recs:
    if rec["source"] != "player_page_national":
        continue
    pid = TITLE.get(rec["wiki_title"])
    if pid is None:
        continue
    team = re.sub(r"\s+(national football team|U\d+|B|amateur)$", "", rec["national_team"]).strip()
    if re.search(r"\b(U\d{2}|under|B|Olympic|amateur)\b", rec["national_team"], re.I):
        continue
    if team not in NAT:
        REPORT["national_team_unmapped"].append(f"{pid} {rec['national_team']}")
        continue
    d = intl[(pid, NAT[team][0])]
    d["caps"] += rec["apps"] or 0
    if rec["goals"] is None:
        d["goals_known"] = False
    else:
        d["goals"] += rec["goals"]
    d["url"] = rec["source_url"]
    d["nation"] = team
existing = read("international_careers.csv")
fields = list(existing[0].keys())
old = {(r["canonical_player_id"], r["nation_code"]): r for r in existing}
for (pid, code), d in intl.items():
    if d["caps"] <= 0:
        continue
    row = {f: "" for f in fields}
    row.update({"canonical_player_id": pid, "nation_code": code})
    for f in fields:
        if f.endswith("_status"):
            row[f] = "unknown"
    row["caps"], row["caps_status"], row["caps_precision"] = d["caps"], "calculated", "exact"
    if d["goals_known"]:
        row["goals"], row["goals_status"], row["goals_precision"] = d["goals"], ("calculated" if d["goals"] else "zero"), "exact"
    if (pid, code) in old and old[(pid, code)]["caps"] and int(old[(pid, code)]["caps"]) != d["caps"]:
        REPORT["caps_biography_vs_wikipedia"].append(f"{pid} {code}: biography {old[(pid, code)]['caps']} wikipedia {d['caps']} (Wikipedia used)")
    clean = {k: (None if v == "" else v) for k, v in row.items()}
    try:
        InternationalCareer(**clean)
    except Exception as exc:  # noqa: BLE001
        REPORT["validation_errors"].append(f"intl {pid} {code}: {exc}"[:300])
        continue
    old[(pid, code)] = row
    src_rows.append(("international_careers", f"{pid}|{code}", d["url"], pid, "derived", "INTL_FROM_WIKIPEDIA_YEAR_TABLE_v1"))
with open(os.path.join(OUT, "international_careers.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader()
    for k in sorted(old):
        w.writerow(old[k])
nations = {r["nation_code"]: r for r in read("nations.csv")}
for (pid, code), d in intl.items():
    if code not in nations:
        n = NAT[d["nation"]]
        nations[code] = {"nation_code": code, "normalized_name": n[1], "governing_body": n[2] or "", "valid_to_year": n[3] or ""}
with open(os.path.join(OUT, "nations.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["nation_code", "normalized_name", "governing_body", "valid_to_year"])
    w.writeheader()
    for k in sorted(nations):
        w.writerow(nations[k])

# write dataset 32 and the review file
F32 = list(ExternalSeasonStats.model_fields)
with open(os.path.join(OUT, "external_player_season_stats.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=F32)
    w.writeheader()
    for r in sorted(rows, key=lambda r: (r["season_id"], r["source_page_type"], r["canonical_player_id"] or "~", r["source_player_name"] or "", r["raw_competition_label"])):
        w.writerow({k: ("" if r.get(k) is None else (str(r[k]).lower() if isinstance(r[k], bool) else r[k])) for k in F32})
        src_rows.append(("external_player_season_stats", f"{r['source_page_type']}|{r['source_player_ref'] or r['source_player_name']}|{r['season_id']}|{r['raw_competition_label']}",
                         r["source_url"], r["canonical_player_id"], "raw_observation", None))
with open(os.path.join(OUT, "wiki_comparison.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["canonical_player_id", "display_name", "season_id", "competition_group", "wikipedia_page_type",
                                      "mufcinfo_appearances", "wikipedia_appearances", "mufcinfo_goals", "wikipedia_goals", "wikipedia_url"])
    w.writeheader()
    w.writerows(cmp_rows)

# sources
srcs = read("sources.csv")
n = len(srcs)
sfields = list(srcs[0].keys())
with open(os.path.join(OUT, "sources.csv"), "a", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=sfields)
    for ds, key, url, pid, origin, rule in src_rows:
        n += 1
        r = {"observation_id": f"O{n:06d}", "canonical_player_id": pid, "target_dataset": ds, "target_row_key": key, "source": "wikipedia",
             "source_url": url, "source_player_id": None, "source_record_id": None, "retrieved_at": RETRIEVED, "source_last_checked": None,
             "data_origin": origin, "verification_status": "single_source", "confidence": "medium",
             "derivation_rule": rule if origin == "derived" else None, "conflict_status": "none"}
        try:
            SourceObservation(**r)
        except Exception as exc:  # noqa: BLE001
            REPORT["validation_errors"].append(f"source {key}: {exc}"[:300])
            continue
        w.writerow({k: ("" if r.get(k) is None else r[k]) for k in sfields})
json.dump(REPORT, open(os.path.join(OUT, "_wiki_report.json"), "w"), indent=1, ensure_ascii=False)
print("external rows", len(rows), "comparison differences", len(cmp_rows), "intl rows", len(old))
print({k: (len(v) if isinstance(v, list) else v) for k, v in REPORT.items()})
print(REPORT["comparison_summary"], REPORT["match_status_counts"])


# ---------------------------------------------------------------------------
# Date and place of death (owner request 2026-12-05): MUFCInfo "Passed Away" + Wikipedia infobox
# ---------------------------------------------------------------------------
from bs4 import BeautifulSoup  # noqa: E402
from src.schema.players import MufcPlayer  # noqa: E402

PLAYERS_JSONL = os.environ.get("MUFC_PLAYERS_JSONL", "/tmp/claude-0/work/players.jsonl")
WIKI_PLAYERS = os.environ.get("MUFC_WIKI_PLAYERS", "/tmp/claude-0/raw/wiki/players")
pid_by_slug = {v: k for k, v in slug.items()}
passed = {}
for line in open(PLAYERS_JSONL, encoding="utf-8"):
    p = json.loads(line)
    v = ((p.get("info") or {}).get("Passed Away") or "").strip()
    if v and p["slug"] in pid_by_slug:
        passed[pid_by_slug[p["slug"]]] = v


def mufc_death(v):
    """Return (date or None, place or None, deceased flag)."""
    m = re.match(r"(\d{2})/(\d{2})/(\d{4})", v)
    if m:
        return f"{m.group(3)}-{m.group(2)}-{m.group(1)}", None, True
    m = re.match(r"(\d{2})/(\d{4})$", v)
    if m:
        return f"{m.group(2)}-{m.group(1)}", None, True
    m = re.match(r"(\d{4})$", v)
    if m:
        return v, None, True
    m = re.match(r"In (.+)$", v)
    if m:
        return None, m.group(1).strip(), True
    return None, None, True   # 'PA' = passed away, date not given


def wiki_death(title):
    f = os.path.join(WIKI_PLAYERS, title + ".html")
    if not os.path.exists(f):
        return None
    ib = BeautifulSoup(open(f, encoding="utf-8").read(), "lxml").select_one("table.infobox")
    if ib is None:
        return None
    out = {"living": False, "date": None, "place": None, "has_death": False}
    for tr in ib.find_all("tr"):
        th, td = tr.find("th"), tr.find("td")
        if not th or not td:
            continue
        label = th.get_text(" ", strip=True)
        text = re.sub(r"\s+", " ", td.get_text(" ", strip=True))
        if label == "Date of birth" and re.search(r"\(age \d+\)", text):
            out["living"] = True
        elif label == "Date of death":
            out["has_death"] = True
            m = re.search(r"\((\d{4}-\d{2}-\d{2})\)", text)
            if m:
                out["date"] = re.sub(r"(-00)+$", "", m.group(1))   # 1926-11-00 means November 1926
            else:
                m = re.search(r"\b(1[89]\d{2}|20\d{2})\b", text)
                out["date"] = m.group(1) if m else None
        elif label == "Place of death":
            out["place"] = re.sub(r"\s+,", ",", re.sub(r"\[\s*\d+\s*\]", "", text)).strip() or None
    return out


TITLE_BY_PID = {}
for t, p in TITLE.items():
    TITLE_BY_PID.setdefault(p, t)
prow = read("mufc_players.csv")
pfields = list(MufcPlayer.model_fields)
counts = collections.Counter()
for r in prow:
    pid = r["canonical_player_id"]
    md = mufc_death(passed[pid]) if pid in passed else None
    wd = wiki_death(TITLE_BY_PID[pid]) if pid in TITLE_BY_PID else None
    date = place = None
    dstat = pstat = "unknown"
    approx = None
    if md and md[0]:
        date, dstat = md[0], "observed"
        if wd and wd["date"] and not (wd["date"].startswith(md[0]) or md[0].startswith(wd["date"])):
            dstat = "disputed"
            REPORT["death_date_mufcinfo_vs_wikipedia"].append(f"{pid} {r['display_name']}: MUFCInfo {md[0]}, Wikipedia {wd['date']}")
        elif wd and wd["date"] and len(wd["date"]) > len(md[0]):
            date = wd["date"]   # Wikipedia gives the fuller date that agrees with MUFCInfo
    elif wd and wd["date"]:
        date, dstat = wd["date"], "observed"
    if md and md[1]:
        place, pstat = md[1], "observed"
    if wd and wd["place"]:
        place, pstat = wd["place"], "observed"
    if date is not None:
        approx = False
    deceased = bool(md) or bool(wd and wd["has_death"])
    if not deceased and wd and wd["living"]:
        dstat = pstat = "not_applicable"
    if md and not wd and pid not in passed:
        pass
    if wd and wd["living"] and md:
        REPORT["death_conflict_living_on_wikipedia"].append(f"{pid} {r['display_name']}: MUFCInfo '{passed[pid]}', Wikipedia shows age")
    r["date_of_death"], r["date_of_death_status"], r["date_of_death_approximate"] = date, dstat, approx
    r["place_of_death"], r["place_of_death_status"] = place, pstat
    counts[("date", dstat)] += 1
    counts[("place", pstat)] += 1
    clean = {k: (None if r.get(k) in ("", None) else r[k]) for k in pfields}
    try:
        MufcPlayer(**clean)
    except Exception as exc:  # noqa: BLE001
        REPORT["validation_errors"].append(f"player {pid} death: {exc}"[:300])
        r["date_of_death"] = r["place_of_death"] = r["date_of_death_approximate"] = None
        r["date_of_death_status"] = r["place_of_death_status"] = "unknown"
        continue
    if date or place:
        if md:
            src_rows_death = ("mufc_players", f"{pid}|date_of_death", f"https://www.mufcinfo.com/manupag/a-z_player_archive/a-z_player_archive_pages/{slug[pid]}.html")
            DEATH_SRC.append(src_rows_death + (pid, "mufcinfo"))
        if wd and (wd["date"] or wd["place"]):
            DEATH_SRC.append(("mufc_players", f"{pid}|place_of_death", f"https://en.wikipedia.org/wiki/{TITLE_BY_PID[pid]}", pid, "wikipedia"))
REPORT["death_counts"].append({f"{a} {b}": n for (a, b), n in counts.items()})
with open(os.path.join(OUT, "mufc_players.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=pfields)
    w.writeheader()
    for r in prow:
        w.writerow({k: ("" if r.get(k) is None else (str(r[k]).lower() if isinstance(r[k], bool) else r[k])) for k in pfields})
srcs = read("sources.csv")
n = len(srcs)
with open(os.path.join(OUT, "sources.csv"), "a", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(srcs[0].keys()))
    for ds, key, url, pid, source in DEATH_SRC:
        n += 1
        r = {"observation_id": f"O{n:06d}", "canonical_player_id": pid, "target_dataset": ds, "target_row_key": key, "source": source,
             "source_url": url, "retrieved_at": RETRIEVED, "data_origin": "normalized", "verification_status": "single_source",
             "confidence": "medium", "conflict_status": "none"}
        SourceObservation(**r)
        w.writerow({k: r.get(k, "") or "" for k in srcs[0].keys()})
json.dump(REPORT, open(os.path.join(OUT, "_wiki_report.json"), "w"), indent=1, ensure_ascii=False)
print("death:", REPORT["death_counts"], len(REPORT["death_date_mufcinfo_vs_wikipedia"]), len(REPORT["death_conflict_living_on_wikipedia"]))


# ---------------------------------------------------------------------------
# Captaincy gaps (owner request 2026-12-05): Wikipedia "List of Manchester United F.C. captains"
# ---------------------------------------------------------------------------
from src.schema.captaincy import SeasonalCaptaincy  # noqa: E402

CAP_FILE = os.environ.get("MUFC_WIKI_CAPTAINS", "/tmp/claude-0/raw/wiki/captains.html")
CAP_URL = "https://en.wikipedia.org/wiki/List_of_Manchester_United_F.C._captains"
CURRENT = max(r["season_id"] for r in read("mufc_seasons.csv"))
caps = read("mufc_seasonal_captaincy.csv")
cfields = list(SeasonalCaptaincy.model_fields)
have_captain = collections.defaultdict(set)
for r in caps:
    if r["seasonal_captain"] == "Yes":
        have_captain[r["season_id"]].add(r["canonical_player_id"])
csoup = BeautifulSoup(open(CAP_FILE, encoding="utf-8").read(), "lxml")
tables = csoup.select("table.wikitable")


def seasons_of(span):
    m = re.fullmatch(r"(\d{4})\s*[–-]\s*(\d{4}|present)?", span)
    if not m:
        return []
    a = int(m.group(1))
    b = int(CURRENT[:4]) + 1 if m.group(2) in (None, "present") else int(m.group(2))
    return [f"{y}-{str(y + 1)[2:]}" for y in range(a, b)]


def who(cell, sid):
    for a in cell.find_all("a", href=True):
        t = a["href"].split("/wiki/")[-1]
        if t in TITLE:
            return TITLE[t]
    name = re.sub(r"\s*\[.*?\]", "", cell.get_text(" ", strip=True)).strip()
    hits = [p for p in in_season.get(sid, ()) if " ".join(norm(players[p]["display_name"])) == " ".join(norm(name))
            or (norm(name) and norm(name)[-1] in KEYS[p][1] and KEYS[p][2] == norm(name)[0][:1])]
    if len(hits) == 1:
        return hits[0]
    toks = norm(name)
    hits = [p for p in in_season.get(sid, ()) if toks and toks[-1] in KEYS[p][1]]   # nicknames: Lal, Bill, Bob, Sam
    if len(hits) == 1:
        REPORT["captains_matched_by_surname"].append(f"{sid} {name} -> {hits[0]} {players[hits[0]]['display_name']}")
        return hits[0]
    return None


added = collections.Counter()
CAP_START = len(DEATH_SRC)
for ti, t in enumerate(tables[:2]):
    for tr in t.find_all("tr")[1:]:
        cells = tr.find_all(["td", "th"])
        if len(cells) < 2:
            continue
        span = cells[0].get_text(" ", strip=True)
        sids = seasons_of(span)
        if not sids:
            if re.fullmatch(r"\d{4}", span):
                REPORT["captains_wiki_single_year_skipped"].append(f"{span} {cells[1].get_text(' ', strip=True)}")
            continue
        role_cell = cells[1]
        if "Unknown" in role_cell.get_text() or "No competitive" in role_cell.get_text() or "vacant" in role_cell.get_text():
            continue
        for sid in sids:
            if sid not in in_season and sid != CURRENT:
                continue
            pid = who(role_cell, sid)
            if pid is None:
                REPORT["captains_wiki_unmatched"].append(f"{sid} {role_cell.get_text(' ', strip=True)}")
                continue
            role = "seasonal_captain" if ti == 0 else "seasonal_vice_captain"
            ex = next((r for r in caps if r["canonical_player_id"] == pid and r["season_id"] == sid), None)
            if role == "seasonal_captain" and have_captain[sid]:
                if pid not in have_captain[sid]:
                    REPORT["captains_wiki_vs_mufcinfo"].append(f"{sid}: MUFCInfo {sorted(have_captain[sid])}, Wikipedia {pid} {players[pid]['display_name']}")
                    # Owner ruling 2026-12-05: MUFCInfo stays the authority; Wikipedia is kept as a secondary source.
                    mi = ", ".join(players[x]["display_name"] for x in sorted(have_captain[sid]))
                    note = (f"Wikipedia's list of captains names him captain (tenure {span}); MUFCInfo names {mi}, "
                            "which is kept (MUFCInfo is the authority).")
                    if ex is None:
                        ex = {f: "" for f in cfields}
                        ex.update({"canonical_player_id": pid, "season_id": sid, "seasonal_captain": "Unknown",
                                   "seasonal_co_captain": "Unknown", "seasonal_vice_captain": "Unknown",
                                   "matches_as_acting_captain_status": "not_tracked", "captaincy_notes": note})
                        try:
                            SeasonalCaptaincy(**{k: (None if v == "" else v) for k, v in ex.items()})
                        except Exception as exc:  # noqa: BLE001
                            REPORT["validation_errors"].append(f"captaincy {pid} {sid}: {exc}"[:300])
                            continue
                        caps.append(ex)
                    else:
                        ex["captaincy_notes"] = ((ex["captaincy_notes"] or "") + " " + note).strip()
                    added["secondary_captain_note"] += 1
                    DEATH_SRC.append(("mufc_seasonal_captaincy", f"{pid}|{sid}", CAP_URL, pid, "wikipedia", "resolved"))
                continue
            if ex is not None:
                if ex[role] != "Yes":
                    ex[role] = "Yes"
                    ex["captaincy_notes"] = ((ex["captaincy_notes"] or "") + f" {role.replace('seasonal_', '').replace('_', '-')} per Wikipedia list of captains ({span}).").strip()
                    added[role] += 1
                    DEATH_SRC.append(("mufc_seasonal_captaincy", f"{pid}|{sid}", CAP_URL, pid, "wikipedia"))
                continue
            row = {f: "" for f in cfields}
            row.update({"canonical_player_id": pid, "season_id": sid, "seasonal_captain": "Unknown", "seasonal_co_captain": "Unknown",
                        "seasonal_vice_captain": "Unknown", "matches_as_acting_captain_status": "not_tracked",
                        "captaincy_notes": f"Not on MUFCInfo's captains page; from the Wikipedia list of captains (tenure {span})."})
            row[role] = "Yes"
            clean = {k: (None if v == "" else v) for k, v in row.items()}
            try:
                SeasonalCaptaincy(**clean)
            except Exception as exc:  # noqa: BLE001
                REPORT["validation_errors"].append(f"captaincy {pid} {sid}: {exc}"[:300])
                continue
            caps.append(row)
            if role == "seasonal_captain":
                have_captain[sid].add(pid)
            added[role] += 1
            DEATH_SRC.append(("mufc_seasonal_captaincy", f"{pid}|{sid}", CAP_URL, pid, "wikipedia"))
seasons_all = [r["season_id"] for r in read("mufc_seasons.csv")]
REPORT["captaincy_added_from_wikipedia"].append(dict(added))
REPORT["seasons_still_without_captain"] = [s for s in seasons_all if not have_captain[s]]
caps.sort(key=lambda r: (r["season_id"], r["canonical_player_id"]))
with open(os.path.join(OUT, "mufc_seasonal_captaincy.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=cfields)
    w.writeheader()
    for r in caps:
        w.writerow({k: ("" if r.get(k) is None else r[k]) for k in cfields})
srcs = read("sources.csv")
n = len(srcs)
with open(os.path.join(OUT, "sources.csv"), "a", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(srcs[0].keys()))
    for ds, key, url, pid, source, *cs in DEATH_SRC[CAP_START:]:
        n += 1
        r = {"observation_id": f"O{n:06d}", "canonical_player_id": pid, "target_dataset": ds, "target_row_key": key, "source": source,
             "source_url": url, "retrieved_at": RETRIEVED, "data_origin": "normalized", "verification_status": "single_source",
             "confidence": "medium", "conflict_status": cs[0] if cs else "none"}
        SourceObservation(**r)
        w.writerow({k: r.get(k, "") or "" for k in srcs[0].keys()})
json.dump(REPORT, open(os.path.join(OUT, "_wiki_report.json"), "w"), indent=1, ensure_ascii=False)
print("captaincy:", dict(added), "still missing:", REPORT["seasons_still_without_captain"])
print("conflicts:", REPORT["captains_wiki_vs_mufcinfo"])
print("unmatched:", REPORT["captains_wiki_unmatched"], REPORT["captains_wiki_single_year_skipped"])


# ---------------------------------------------------------------------------
# Wikipedia as a secondary source in the main statistics (owner ruling 2026-12-05):
# "MUFCInfo should stay the authority. Wikipedia info can be copied into the main stats as a secondary
# source, not primary." MUFCInfo values are never overwritten. Wikipedia fills only fields MUFCInfo does not
# track (yellow cards, season totals from the season pages), corroborates MUFCInfo where the two agree, and
# is recorded as a resolved conflict (MUFCInfo kept) where they differ.
# ---------------------------------------------------------------------------
from src.schema.stats import SeasonalStats  # noqa: E402

yellow, yellow_url, yellow_clash = {}, {}, set()
for r in rows:
    if (r["canonical_player_id"] and r["source_page_type"] == "season_page" and r["competition_group"] == "total"
            and r["yellow_cards_status"] in ("observed", "zero")):
        k = (r["canonical_player_id"], r["season_id"])
        if k in yellow and yellow[k] != r["yellow_cards"]:
            yellow_clash.add(k)
        yellow[k], yellow_url[k] = r["yellow_cards"], r["source_url"]
for k in yellow_clash:
    REPORT["yellow_cards_two_wiki_rows_differ"].append(f"{k[0]} {k[1]}")
    yellow.pop(k)
conflict_groups = collections.defaultdict(list)
for c in cmp_rows:
    conflict_groups[(c["canonical_player_id"], c["season_id"])].append(f"{c['competition_group']}/{c['wikipedia_page_type']}")
agree_total = {(k[0], k[1]): d["url"] for k, d in by.items()
               if k[2] == "total" and k[3] == "season_page" and d.get("appearances") is not None}
sstats = read("mufc_seasonal_stats.csv")
sfields2 = list(sstats[0].keys())
SEC = []   # (target_dataset, key, url, pid, record_id, verification, conflict)
filled = corroborated = 0
for r in sstats:
    k = (r["canonical_player_id"], r["season_id"])
    if k in yellow and r["yellow_cards_status"] == "not_tracked":
        v = yellow[k]
        trial = dict(r, yellow_cards=str(v), yellow_cards_status="observed" if v else "zero", yellow_cards_precision="exact")
        clean = {f: (None if x == "" else (int(x) if re.fullmatch(r"-?\d+", x or "") else x)) for f, x in trial.items()}
        try:
            SeasonalStats(**clean)
        except Exception as exc:  # noqa: BLE001
            REPORT["validation_errors"].append(f"seasonal yellow {k}: {exc}"[:300])
        else:
            r.update(yellow_cards=str(v), yellow_cards_status=trial["yellow_cards_status"], yellow_cards_precision="exact")
            filled += 1
            SEC.append(("mufc_seasonal_stats", f"{k[0]}|{k[1]}", yellow_url[k], k[0], "yellow_cards", "single_source", "none"))
    if k in conflict_groups:
        SEC.append(("mufc_seasonal_stats", f"{k[0]}|{k[1]}", agree_total.get(k) or next(c["wikipedia_url"] for c in cmp_rows
                    if (c["canonical_player_id"], c["season_id"]) == k), k[0],
                    "differs:" + ";".join(sorted(conflict_groups[k])), "single_source", "resolved"))
    elif k in agree_total:
        SEC.append(("mufc_seasonal_stats", f"{k[0]}|{k[1]}", agree_total[k], k[0], "apps_and_goals_agree", "corroborated", "none"))
        corroborated += 1
with open(os.path.join(OUT, "mufc_seasonal_stats.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=sfields2)
    w.writeheader()
    w.writerows(sstats)
# update the MUFCInfo provenance rows of the same targets, then append the Wikipedia rows
srcs = read("sources.csv")
sfields = list(srcs[0].keys())
mark = {(ds, key): (ver, cs) for ds, key, url, pid, rid, ver, cs in SEC if rid != "yellow_cards"}
for r in srcs:
    m = mark.get((r["target_dataset"], r["target_row_key"]))
    if m and r["source"] == "mufcinfo":
        if m[0] == "corroborated":
            r["verification_status"] = "corroborated"
        if m[1] == "resolved":
            r["conflict_status"] = "resolved"
n = len(srcs)
for ds, key, url, pid, rid, ver, cs in SEC:
    n += 1
    r = {"observation_id": f"O{n:06d}", "canonical_player_id": pid, "target_dataset": ds, "target_row_key": key, "source": "wikipedia",
         "source_url": url, "source_record_id": rid, "retrieved_at": RETRIEVED, "data_origin": "raw_observation",
         "verification_status": ver, "confidence": "medium", "conflict_status": cs}
    SourceObservation(**r)
    srcs.append({k: r.get(k, "") or "" for k in sfields})
with open(os.path.join(OUT, "sources.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=sfields)
    w.writeheader()
    w.writerows(srcs)
REPORT["secondary_source_summary"] = {"yellow_cards_filled": filled, "player_seasons_corroborated": corroborated,
                                      "player_seasons_with_resolved_conflict": len(conflict_groups)}
json.dump(REPORT, open(os.path.join(OUT, "_wiki_report.json"), "w"), indent=1, ensure_ascii=False)
print("secondary:", REPORT["secondary_source_summary"], "validation errors:", len(REPORT["validation_errors"]))
