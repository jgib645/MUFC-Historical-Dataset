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
             "CLUB_WORLD_CUP": "other", "TEST_MATCH": "other"}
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
