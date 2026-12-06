"""Build the individual awards tables (Part 11, datasets 33-36).

Usage: python -I build_awards.py REPO_DIR WIKI_DIR FINALS_DIR MUFCINFO_POTY_HTML MATCHES_CSV LINEUPS_JSONL FINALS_JSON OUT_DIR

Inputs are cached pages only (no network). See tools/awards/README.md for how they were fetched.
"""
import csv, json, os, re, sys, unicodedata, collections, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from catalogue import CATALOGUE, COLUMNS as CAT_COLUMNS
from specs import SPECS
import wikitables

REPO, WIKI, FINALS_DIR, POTY_HTML, MATCHES, LINEUPS, FINALS_JSON, OUT = sys.argv[1:9]
RETRIEVED = "2026-12-05"
WIKI_URL = "https://en.wikipedia.org/wiki/"
MU_RE = re.compile(r"Manchester United|Man(chester)? Utd|Newton Heath", re.I)
CAT = {c[0]: dict(zip(CAT_COLUMNS, c)) for c in CATALOGUE}
REPORT = collections.defaultdict(list)

def norm(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    s = re.sub(r"\b(sir|jr|sr|jnr|snr)\b\.?", " ", s)
    return re.sub(r"[^a-z ]", " ", s).split()

# ---------------------------------------------------------------- reference data
players = {r["canonical_player_id"]: r for r in csv.DictReader(open(f"{REPO}/data/published/mufc_players.csv", encoding="utf-8")) if not r["merged_into_player_id"]}
title2pid = {}
for r in csv.DictReader(open(f"{REPO}/data/published/external_player_season_stats.csv", encoding="utf-8")):
    if r["canonical_player_id"] and r["source_player_ref"] and r["match_status"] == "matched":
        title2pid[r["source_player_ref"]] = r["canonical_player_id"]
slug2pid = {r["source_player_id"]: r["canonical_player_id"] for r in csv.DictReader(open(f"{REPO}/data/published/player_source_identities.csv", encoding="utf-8"))}
name2pids = collections.defaultdict(set)
for pid, p in players.items():
    for n in [p["display_name"], p["full_name"]] + [a for a in p["aliases"].split("|") if a]:
        if n: name2pids[" ".join(norm(n))].add(pid)
staff_csv = os.path.join(os.path.dirname(MATCHES), "mufc_staff.csv")
staff = list(csv.DictReader(open(staff_csv, encoding="utf-8")))
name2staff = collections.defaultdict(set)
for s in staff:
    for n in (s["full_name"], s["known_as"]):
        if n: name2staff[" ".join(norm(n))].add(s["staff_id"])
matches = list(csv.DictReader(open(MATCHES, encoding="utf-8")))
date2match = collections.defaultdict(list)
for m in matches:
    date2match[m["match_date"]].append(m)

def season_of_label(v):
    m = re.search(r"(\d{4})\s*[–\-/]\s*(\d{2,4})", v)
    if m:
        y = int(m.group(1)); return f"{y}-{(y + 1) % 100:02d}"
    return None

def season_ending(y):
    return f"{y - 1}-{y % 100:02d}"

def season_of_month(y, mo):
    return f"{y}-{(y + 1) % 100:02d}" if mo >= 7 else season_ending(y)

MONTHS = {m: i for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"], 1)}

def clean_name(s):
    s = re.sub(r"\(\s*[A-Z]{3}\s*\)|\(\d+(\.\d+)?%\)|\(\d+\)|[†‡#*§^¤]", " ", s)
    s = re.sub(r"\s+\(\s*\)", " ", s)
    return re.sub(r"\s+", " ", s).strip(" ,")

def resolve_player(text, links, season=None):
    for t in links:
        if t in title2pid: return title2pid[t], "wiki_link"
    key = " ".join(norm(clean_name(text)))
    hits = name2pids.get(key, set())
    if season and len(hits) > 1:
        hits = {h for h in hits if players[h]["mufc_first_season"] <= season <= (players[h]["mufc_last_season"] or "9999")}
    if len(hits) == 1: return next(iter(hits)), "name"
    return None, ("ambiguous" if hits else "unmatched")

def resolve_staff(text):
    key = " ".join(norm(clean_name(text)))
    hits = name2staff.get(key, set())
    if not hits:  # surname + first initial fallback, e.g. "Alex Ferguson" vs "Sir Alex Ferguson"
        hits = {sid for k, v in name2staff.items() for sid in v if k.endswith(key) or key.endswith(k)} if len(key) > 6 else set()
    return (next(iter(hits)), "name") if len(hits) == 1 else (None, "ambiguous" if hits else "unmatched")

tenures = collections.defaultdict(list)
for t in csv.DictReader(open(os.path.join(os.path.dirname(MATCHES), "mufc_staff_tenures.csv"), encoding="utf-8")):
    tenures[t["staff_id"]].append((t["start_date"][:4], t["end_date"][:4] or "9999"))

def staff_at_club(sid, season):
    if not tenures.get(sid) or not season: return "unknown"
    y0, y1 = season[:4], str(int(season[:4]) + 1)
    return "true" if any(a <= y1 and b >= y0 for a, b in tenures[sid]) else "false"

played = collections.defaultdict(set)
for r in csv.DictReader(open(f"{REPO}/data/published/mufc_seasonal_stats.csv", encoding="utf-8")):
    played[r["canonical_player_id"]].add(r["season_id"])

def at_club(pid, season):
    """true = played for United that season; unknown = inside the United span but no appearance
    (e.g. between two spells or injured); false = outside the span."""
    p = players.get(pid)
    if not p or not season: return "unknown"
    if season in played.get(pid, ()): return "true"
    return "unknown" if p["mufc_first_season"] <= season <= (p["mufc_last_season"] or "9999") else "false"

RESULT_BY_RANK = {"1": "winner", "1st": "winner", "2": "second", "2nd": "second", "3": "third", "3rd": "third"}
def result_of(rank):
    r = (rank or "").strip().lower()
    if not r: return "winner"
    if r in RESULT_BY_RANK: return RESULT_BY_RANK[r]
    return "ranked"

def match_for(date_text, season):
    try:
        d = datetime.datetime.strptime(re.sub(r"\s+", " ", date_text.strip()), "%d %B %Y").date().isoformat()
    except ValueError:
        return "", ""
    ms = date2match.get(d, [])
    return (ms[0]["match_id"], d) if len(ms) == 1 else ("", d)

ROWS = []
def add(**kw):
    base = dict(award_record_id="", award_id="", award_variant="", season_id="", season_id_status="observed", award_year="", award_month="",
                award_date="", match_id="", team_code="first_team", recipient_type="player", canonical_player_id="", staff_id="",
                recipient_name="", recipient_link_method="", while_at_club="true", result="winner", placing_rank="", position_in_award="",
                stat_value="", stat_unit="", stat_value_status="not_applicable", club_text="", source="wikipedia", source_url="",
                secondary_source="", secondary_source_url="", data_origin="raw_observation", verification_status="single_source",
                needs_review="false", review_reason="", notes="")
    base.update({k: ("" if v is None else str(v)) for k, v in kw.items()})
    ROWS.append(base)

def col(header, pat):
    if isinstance(pat, int): return pat
    for i, h in enumerate(header):
        if re.search(pat, h, re.I): return i
    return None

# ---------------------------------------------------------------- generic Wikipedia tables
def run_spec(sp):
    path = os.path.join(WIKI, sp["page"] + ".html")
    if not os.path.exists(path):
        REPORT["missing_pages"].append(sp["page"]); return
    n = 0
    for t in wikitables.tables(path):
        if not sp["sel"](t): continue
        H = t["header"]
        ci_who, ci_club = col(H, sp["who"]), (col(H, sp["club"]) if sp.get("club") is not None else None)
        ci_rank = col(H, sp["rank"]) if sp.get("rank") else None
        ci_stat = col(H, sp["stat"][0]) if sp.get("stat") else None
        ci_label = col(H, sp["label_col"]) if sp.get("label_col") else None
        pc = sp["pcol"]
        ci_p = None if pc.startswith("chain") else col(H, pc)
        ci_m = col(H, sp["mcol"]) if sp.get("mcol") else None
        if sp.get("women_poty") is not None:  # one header group per award; take the first 'Name' column of the group
            idx = [i for i, h in enumerate(H) if re.search(sp["who"], h)]
            ci_who = idx[0] if idx else None
        if ci_who is None:
            REPORT["spec_column_missing"].append(f"{sp['aw']} {sp['page']} t{t['index']} {H}"); continue
        who_cols = [(ci_who, None)]
        if sp.get("place_cols"):
            who_cols = [(i, res) for i, h in enumerate(H) for pat, res in sp["place_cols"].items() if re.search(pat, h)]
        for texts, links in t["rows"]:
          for ci_who, place_res in who_cols:
            if len(texts) <= ci_who: continue
            rowtext = " | ".join(texts)
            clubtext = texts[ci_club] if ci_club is not None and ci_club < len(texts) else rowtext
            who_text, who_links = texts[ci_who], links[ci_who]
            if sp.get("all_rows"):
                is_mu = True
            elif sp.get("known_only"):
                is_mu = bool(MU_RE.search(rowtext)) or any(l in title2pid for l in who_links)
            else:
                is_mu = bool(MU_RE.search(clubtext))
            if not is_mu or not who_text or re.match(r"^(—|-|–|N/?a\b|Not awarded|No award|Vacant)", who_text, re.I): continue
            # period
            ptxt = t["near"] if pc.startswith("chain") else (texts[ci_p] if ci_p is not None and ci_p < len(texts) else "")
            season, status, year, month = None, "observed", "", ""
            if sp["period"] == "month" and ci_m is not None:
                mo = MONTHS.get(texts[ci_m].strip().lower().split(" ")[0])
                ym = re.search(r"\d{4}", ptxt)
                if mo and ym:
                    year = ym.group(0); month = f"{year}-{mo:02d}"; season = season_of_month(int(year), mo); status = "calculated"
            if season is None:
                s = season_of_label(ptxt)
                if s: season = s
                else:
                    ym = re.search(r"\d{4}", ptxt)
                    if ym:
                        year = ym.group(0); season = season_ending(int(year)); status = "calculated"
            if not season:
                REPORT["no_period"].append(f"{sp['aw']} {rowtext[:80]}"); continue
            if not year:
                year = ""
            recipient = sp.get("recipient", "player")
            label = sp.get("label", "")
            if sp.get("label_from_chain"): label = t["near"]
            if ci_label is not None and ci_label < len(texts): label = (label + " " + texts[ci_label]).strip()
            rank = texts[ci_rank] if ci_rank is not None and ci_rank < len(texts) else ""
            stat = texts[ci_stat] if ci_stat is not None and ci_stat < len(texts) else ""
            stat = re.sub(r"[^\d.]", "", stat.split(" ")[0]) if stat else ""
            team = sp.get("team", "first_team")
            if re.search(r"Women", t["near"] + " " + " ".join(t["chain"][:2])) and sp["aw"] not in ("AW006", "AW007"): team = "women"
            if sp["aw"] in ("AW054", "AW103") and re.search(r"Women", label): team = "women"
            if sp["aw"] == "AW054" and re.search(r"U21", label): team = "first_team"
            names = [who_text]
            if sp.get("multi") and len(who_links) > 1 and ci_club is not None:
                # joint top scorers: keep only the player(s) whose own club entry is United
                names = None
            entries = []
            if names is None:
                clubs = [c.strip() for c in re.split(r"\s{2,}|\n", clubtext)]
                for l in who_links:
                    entries.append((l.replace("_", " "), [l]))
                if not any(l in title2pid for l in who_links):
                    entries = [(who_text, who_links)]
            else:
                entries = [(who_text, who_links)]
            for name, lks in entries:
                pid, sid, method = "", "", ""
                if recipient == "manager":
                    sid, method = resolve_staff(name)
                    if not sid:
                        pid, method = resolve_player(name, lks, season)
                elif team in ("women",):
                    method = "not_in_players_table"
                else:
                    pid, method = resolve_player(name, lks, season)
                    if not pid and team == "first_team":
                        sid2, m2 = resolve_staff(name)
                        if sid2: sid, method, recipient = sid2, m2, "manager"
                if sp.get("multi") and pid is None and len(entries) > 1:
                    continue
                wac = "true"
                if sp.get("career"):
                    wac = at_club(pid, season) if pid else ("unknown" if not sid else "false")
                    if sid:
                        wac = staff_at_club(sid, season)
                needs, why = "false", []
                if recipient == "player" and team == "first_team" and not pid:
                    needs = "true"; why.append(f"recipient not linked to a player ({method})")
                if recipient == "manager" and not sid and not pid:
                    needs = "true"; why.append(f"recipient not linked to staff ({method})")
                if sp.get("multi") and len(who_links) > 1 and re.search(r"[A-Za-z]{3}", MU_RE.sub("", clubtext)):
                    why.append("joint top scorer row; check that the United player is the one listed")
                    needs = "true"
                mid, mdate = "", ""
                if sp.get("match_cols"):
                    cd = col(H, sp["match_cols"][0])
                    if cd is not None and cd < len(texts):
                        mid, mdate = match_for(texts[cd], season)
                res = place_res or sp.get("result") or result_of(rank)
                if sp.get("known_only") and pid and not sp.get("career") and at_club(pid, season) != "true":
                    REPORT["dropped_not_at_club"].append(f"{sp['aw']} {season} {name}"); continue
                if not pid and not sid and MU_RE.search(name):
                    recipient, method = "group", "group_award"; needs, why = "false", []
                if sp.get("placing_by_column"):
                    res = {"Onze d'Or": "winner", "Onze d'Argent": "second", "Onze de Bronze": "third"}.get(H[ci_who], "ranked")
                if sp["aw"] in ("AW043", "AW048", "AW051", "AW029", "AW024"):
                    res = "inductee" if sp["aw"] in ("AW043", "AW048") else "winner"
                add(award_id=sp["aw"], award_variant=label, season_id=season, season_id_status=status, award_year=year,
                    award_month=month, award_date=mdate, match_id=mid, team_code=team, recipient_type=recipient,
                    canonical_player_id=pid, staff_id=sid, recipient_name=clean_name(name), recipient_link_method=method,
                    while_at_club=wac, result=res, placing_rank=re.sub(r"\D", "", rank), stat_value=stat,
                    stat_unit=sp["stat"][1] if stat and sp.get("stat") else "", stat_value_status="observed" if stat else "not_applicable",
                    club_text=clubtext[:120] if ci_club is not None else "", source_url=WIKI_URL + sp["page"],
                    needs_review=needs, review_reason="; ".join(why))
                n += 1
    REPORT["rows_by_spec"].append(f"{sp['aw']} {sp['page']}: {n}")

for sp in SPECS:
    run_spec(sp)

# ---------------------------------------------------------------- team selections
def team_cells(text):
    """'Name ( Club ) Name ( Club / Club )' -> [(name, club)]"""
    return [(n.strip(), c.strip()) for n, c in re.findall(r"([^()]+?)\s*\(\s*([^()]+?)\s*\)", text)]

def team_selection(aw, page, sel, team_of, period_of, pos_names):
    path = os.path.join(WIKI, page + ".html")
    for t in wikitables.tables(path):
        if not sel(t): continue
        H = t["header"]
        for texts, links in t["rows"]:
            season, year, status, team = period_of(t, texts)
            if not season: continue
            for ci, h in enumerate(H):
                pos = pos_names(h)
                if not pos or ci >= len(texts): continue
                for name, club in team_cells(texts[ci]):
                    if not MU_RE.search(club): continue
                    lk = [l for l in links[ci] if l.replace("_", " ").startswith(name.split(" ")[0])]
                    pid, method = ("", "not_in_players_table") if team == "women" else resolve_player(name, links[ci] and [l for l in links[ci] if norm(l.replace("_", " "))[-1:] == norm(name)[-1:]], season)
                    add(award_id=aw, season_id=season, season_id_status=status, award_year=year, team_code=team,
                        canonical_player_id=pid or "", recipient_name=name, recipient_link_method=method, result="team_selection",
                        position_in_award=pos, club_text=club, source_url=WIKI_URL + page,
                        needs_review="true" if (team != "women" and not pid) else "false",
                        review_reason="" if (team == "women" or pid) else f"recipient not linked to a player ({method})",
                        notes="Selected while moving between clubs" if "/" in club else "")

POS = lambda h: next((p for k, p in (("Goalkeeper", "goalkeeper"), ("Defender", "defender"), ("Midfielder", "midfielder"), ("Forward", "forward")) if h.startswith(k)), None)
def fifpro_period(t, texts):
    y = re.search(r"\d{4}", texts[0] if texts else "")
    if not y: return None, "", "", ""
    women = "Women" in t["near"] or "Women" in " ".join(t["chain"]) or t["index"] >= 5
    return season_ending(int(y.group(0))), y.group(0), "calculated", "women" if women else "first_team"
team_selection("AW104", "FIFA_FIFPRO_World_11", lambda t: any(h.startswith("Goalkeeper") for h in t["header"]), None, fifpro_period, POS)

# PFA Team of the Year: one table per season and division, rows Pos. | Player | Club
for dec in ("1970s", "1980s", "1990s", "2000s", "2010s", "2020s"):
    page = f"PFA_Team_of_the_Year_({dec})"
    for t in wikitables.tables(os.path.join(WIKI, page + ".html")):
        if not (t["header"][:3] == ["Pos.", "Player", "Club"]): continue
        season = season_of_label(t["chain"][1])
        if not season: continue
        women = re.search(r"Women|WSL", t["chain"][2] + t["near"]) is not None
        div = t["chain"][2] or t["near"]
        for texts, links in t["rows"]:
            if len(texts) < 3 or not MU_RE.search(texts[2]): continue
            if women:
                pid, method = "", "not_in_players_table"
            else:
                pid, method = resolve_player(texts[1], links[1], season)
            add(award_id="AW023", award_variant=div, season_id=season, team_code="women" if women else "first_team",
                canonical_player_id=pid or "", recipient_name=clean_name(texts[1]), recipient_link_method=method,
                result="team_selection", position_in_award={"GK": "goalkeeper", "DF": "defender", "MF": "midfielder", "FW": "forward"}.get(texts[0], texts[0]),
                club_text=texts[2], source_url=WIKI_URL + page,
                needs_review="true" if (not women and not pid) else "false",
                review_reason="" if (women or pid) else f"recipient not linked to a player ({method})")

# UEFA Team of the Year: tables headed Player | Team(s), one per year (heading 'Team of the Year YYYY')
for t in wikitables.tables(os.path.join(WIKI, "UEFA_Team_of_the_Year.html")):
    y = re.search(r"Team of the Year (\d{4})", t["chain"][0] + " " + t["near"])
    if not y or not t["header"] or t["header"][0] != "Player": continue
    for texts, links in t["rows"]:
        if len(texts) < 2 or not MU_RE.search(texts[1]): continue
        pid, method = resolve_player(texts[0], links[0], season_ending(int(y.group(1))))
        add(award_id="AW077", season_id=season_ending(int(y.group(1))), season_id_status="calculated", award_year=y.group(1),
            canonical_player_id=pid or "", recipient_name=clean_name(texts[0]), recipient_link_method=method, result="team_selection",
            club_text=texts[1], source_url=WIKI_URL + "UEFA_Team_of_the_Year",
            needs_review="false" if pid else "true", review_reason="" if pid else f"recipient not linked to a player ({method})")

# FIFA Club World Cup All-Star Team (2000 edition lists United players)
for t in wikitables.tables(os.path.join(WIKI, "FIFA_Club_World_Cup_awards.html")):
    if not t["header"] or t["header"][0] != "Edition": continue
    for texts, links in t["rows"]:
        y = re.search(r"\d{4}", texts[0])
        if not y: continue
        for ci, h in enumerate(t["header"]):
            pos = {"Goalkeepers": "goalkeeper", "Defenders": "defender", "Midfielders": "midfielder", "Forwards": "forward"}.get(h)
            if not pos or ci >= len(texts): continue
            for name, club in team_cells(texts[ci]):
                if not MU_RE.search(club): continue
                season = season_of_month(int(y.group(0)), 1)
                pid, method = resolve_player(name, [], season)
                add(award_id="AW107", award_variant="All-Star Team", season_id=season, season_id_status="calculated", award_year=y.group(0),
                    canonical_player_id=pid or "", recipient_name=name, recipient_link_method=method, result="team_selection",
                    position_in_award=pos, club_text=club, source_url=WIKI_URL + "FIFA_Club_World_Cup_awards",
                    needs_review="false" if pid else "true", notes="2000 FIFA Club World Championship (played January 2000).")

# ---------------------------------------------------------------- MUFCInfo: Sir Matt Busby Player of the Year (primary)
from bs4 import BeautifulSoup
soup = BeautifulSoup(open(POTY_HTML, encoding="utf-8", errors="replace"), "lxml")
seasons, winners = [], []
for el in soup.find_all(string=True):
    s = el.strip()
    if re.fullmatch(r"\d{4}/\d{4}", s): seasons.append(s)
cells = []
for a in soup.find_all("a", href=True):
    if "a-z_player_archive_pages" in a["href"] and a.get_text(strip=True):
        cells.append((a.get_text(" ", strip=True), a["href"].rsplit("/", 1)[-1].replace(".html", "")))
# The page lays out a row of 10 seasons then a row of 10 names; links appear in name order.
mufc_poty = {}
if len(cells) >= len(seasons):
    for s, (nm, slug) in zip(seasons, cells[-len(seasons):]):
        mufc_poty[season_of_label(s)] = (nm, slug)
else:
    REPORT["mufcinfo_poty_parse"].append(f"seasons {len(seasons)} links {len(cells)}")
wiki_busby = {r["season_id"]: r for r in ROWS if r["award_id"] == "AW001"}
ROWS[:] = [r for r in ROWS if r["award_id"] != "AW001"]
MUFC_POTY_URL = "https://www.mufcinfo.com/manupag/player_of_the_year/player_of_the_year.html"
for season, (nm, slug) in sorted(mufc_poty.items()):
    pid = slug2pid.get(slug, "")
    w = wiki_busby.pop(season, None)
    variant = ("Manchester United Supporters' Club Player of the Year" if season <= "1984-85" else
               "Sharp Manchester United Player of the Year" if season <= "1986-87" else "Sir Matt Busby Player of the Year")
    agree = w is not None and (w["canonical_player_id"] == pid)
    add(award_id="AW001", award_variant=variant, season_id=season, canonical_player_id=pid, recipient_name=nm,
        recipient_link_method="mufcinfo_player_page" if pid else "unmatched", source="mufcinfo", source_url=MUFC_POTY_URL,
        secondary_source="wikipedia" if w else "", secondary_source_url=w["source_url"] if w else "",
        verification_status="corroborated" if agree else "single_source",
        needs_review="true" if (w is not None and not agree) or not pid else "false",
        review_reason=(f"Wikipedia names {w['recipient_name']}" if w is not None and not agree else "") + ("" if pid else " player page not matched"))
for season, w in wiki_busby.items():
    w["needs_review"] = "true"; w["review_reason"] = "season not on MUFCInfo list"; ROWS.append(w)

# Ballon d'Or: MUFCInfo confirms the four United winners
MUFC_BDO_URL = "https://www.mufcinfo.com/manupag/ballon-dor-winners/ballon-dor-winners.htm"
for r in ROWS:
    if r["award_id"] == "AW070" and r["result"] == "winner" and r["award_year"] in ("1964", "1966", "1968", "2008"):
        r.update(source="mufcinfo", source_url=MUFC_BDO_URL, secondary_source="wikipedia", secondary_source_url=WIKI_URL + "Ballon_d'Or", verification_status="corroborated")

# ---------------------------------------------------------------- player of the match
FINAL_AWARD = {"LEAGUE_CUP": "AW045", "FA_CUP": "AW057", "CHARITY_SHIELD": "AW058", "EUROPEAN_CUP": "AW082", "UEFA_CUP": "AW082",
               "CUP_WINNERS_CUP": "AW082", "UEFA_SUPER_CUP": "AW082", "INTERCONTINENTAL_CUP": "AW108", "CLUB_WORLD_CUP": "AW107"}
match_by_id = {m["match_id"]: m for m in matches}
lineups = {}
for line in open(LINEUPS, encoding="utf-8"):
    d = json.loads(line)
    lineups[d["source_match_date"]] = d
POTM = []
finals = json.load(open(FINALS_JSON, encoding="utf-8"))
hardaker = {r["season_id"]: r for r in ROWS if r["award_id"] == "AW045"}
for f in finals:
    m = match_by_id[f["match_id"]]
    for mm in f.get("motm", []):
        txt = mm["text"]
        nm = re.sub(r"\s*\(.*\)\s*$", "", txt).strip()
        club = re.search(r"\(\s*(.+?)\s*\)\s*$", txt)
        club = club.group(1) if club else ""
        lineup_names = [x.get("player_page", "").replace(".html", "") for x in lineups.get(m["match_date"], {}).get("lineup", [])]
        pid, method = resolve_player(nm, mm["links"], m["season_id"])
        lineup_pids = {slug2pid.get(s) for s in lineup_names}
        if pid and pid not in lineup_pids:
            pid, method = "", "not_in_united_lineup"
        if not pid and MU_RE.search(club):
            sur = norm(nm)[-1:]
            hits = [slug2pid.get(x["player_page"].replace(".html", "")) for x in lineups.get(m["match_date"], {}).get("lineup", [])
                    if norm(x["name"].split(",")[0])[-1:] == sur]
            if len(hits) == 1 and hits[0]: pid, method = hits[0], "united_lineup_surname"
        is_mu = bool(pid) or bool(MU_RE.search(club))
        early = m["match_date"] < "1980-01-01"
        POTM.append(dict(match_id=m["match_id"], match_date=m["match_date"], season_id=m["season_id"], competition_code=m["competition_code"],
                         award_label=mm["label"], recipient_name=nm, recipient_club=club or ("Manchester United" if pid else ""),
                         is_mufc_player="true" if is_mu else "false", canonical_player_id=pid or "", awarded_by={"UEFA": "UEFA", "Fans'": "fan vote"}.get(mm["label"].replace("Man of the Match", "").strip(), "not stated"),
                         source="wikipedia", source_url=WIKI_URL + f["wiki"], verification_status="single_source",
                         needs_review="true" if early or (is_mu and not pid) else "false",
                         review_reason=("pre-1980 award may be a retrospective selection" if early else "") + ("; United recipient not linked" if is_mu and not pid else "")))
        if is_mu:
            aw = FINAL_AWARD.get(m["competition_code"], "AW010")
            if aw == "AW045" and m["season_id"] in hardaker:
                h = hardaker[m["season_id"]]
                h.update(match_id=m["match_id"], award_date=m["match_date"], secondary_source="wikipedia", secondary_source_url=WIKI_URL + f["wiki"],
                         verification_status="corroborated" if h["canonical_player_id"] == pid else "single_source")
                continue
            add(award_id=aw, award_variant=f"{m['raw_competition_name']} final {mm['label']}".strip(), season_id=m["season_id"],
                award_date=m["match_date"], award_year=m["match_date"][:4], match_id=m["match_id"], canonical_player_id=pid or "",
                recipient_name=nm, recipient_link_method=method, result="winner", club_text=club, source_url=WIKI_URL + f["wiki"],
                needs_review="true" if early or not pid else "false", review_reason="pre-1980 award may be a retrospective selection" if early else "")
# Hardaker Trophy rows: link to the final's match id by year
for h in hardaker.values():
    if not h["match_id"]:
        ms = [m for m in matches if m["competition_code"] == "LEAGUE_CUP" and m["raw_round_name"].startswith("Final") and m["match_date"][:4] == re.sub(r"\D", "", h["award_year"] or h["season_id"][:4] )[:4]]
        if len(ms) == 1: h.update(match_id=ms[0]["match_id"], award_date=ms[0]["match_date"])

# MUFCInfo match notes that name a United player of the match ("MOTM")
for m in matches:
    d = lineups.get(m["match_date"])
    if not d or not re.search(r"\bMOTM\b|man of the match", d.get("misc_info", ""), re.I): continue
    sentences = [s for s in re.split(r"(?<=[.!])\s+", d["misc_info"]) if re.search(r"\bMOTM\b|man of the match", s, re.I)]
    for s in sentences:
        tok = re.search(r"\bMOTM\b|man of the match", s, re.I)
        best = []
        for x in d["lineup"]:
            sur = x["name"].split(",")[0].replace(" Jnr", "").replace(" Snr", "").strip()
            for mm2 in re.finditer(r"\b" + re.escape(sur) + r"\b", s) if sur else []:
                dist = min(abs(mm2.start() - tok.end()), abs(tok.start() - mm2.end()))
                best.append((dist, x))
        best.sort(key=lambda b: b[0])
        hits = [b[1] for b in best if b[0] <= 30][:1] if best and (len(best) == 1 or best[0][0] < best[1][0]) else []
        other, inferred = "", False
        if not hits and re.search(r"(is|also|awarded|being awarded)\s+(the\s+)?MOTM", s):
            before = [(tok.start() - mm2s, x) for mm2s, x in
                      [(m3.start(), x) for x in d["lineup"] for sur in [x["name"].split(",")[0].replace(" Jnr", "").replace(" Snr", "").strip()] if sur
                       for m3 in re.finditer(r"\b" + re.escape(sur) + r"\b", s)] if mm2s < tok.start()]
            if before:
                hits = [min(before, key=lambda b: b[0])[1]]; inferred = True
        if not hits:
            o = re.search(r"MOTM\s+((?:[A-Z][\w'-]+\s?){1,3})|((?:[A-Z][\w'-]+\s){1,3})(?:is|has)\s+(?:a\s+)?(?:fantastic\s+)?MOTM", s)
            if o: other = re.sub(r"^(GK|Keeper)\s+", "", (o.group(1) or o.group(2)).strip())
        pid = slug2pid.get(hits[0]["player_page"].replace(".html", ""), "") if hits else ""
        name = ""
        if hits:
            parts = hits[0]["name"].split(",")
            name = (parts[1].strip() + " " + parts[0].replace(" Jnr", "").replace(" Snr", "").strip()) if len(parts) > 1 else parts[0]
        POTM.append(dict(match_id=m["match_id"], match_date=m["match_date"], season_id=m["season_id"], competition_code=m["competition_code"],
                         award_label="MOTM (MUFCInfo match note)", recipient_name=name or other, recipient_club="Manchester United" if pid else "",
                         is_mufc_player="true" if pid else ("false" if other else "unknown"), canonical_player_id=pid, awarded_by="not stated",
                         source="mufcinfo", source_url=d["source_url"], verification_status="single_source",
                         needs_review="true" if (inferred or not pid) else "false", review_reason=("inferred: nearest United player named before 'MOTM' in the note" if inferred else "") if pid else (f"named player is not in the United line-up (likely an opponent): {s[:120]}" if other else f"note does not name exactly one United line-up player: {s[:120]}")))
        if pid:
            add(award_id="AW010", award_variant="MOTM named in MUFCInfo match note", season_id=m["season_id"], award_date=m["match_date"],
                award_year=m["match_date"][:4], match_id=m["match_id"], canonical_player_id=pid, recipient_name=name,
                recipient_link_method="mufcinfo_lineup", source="mufcinfo", source_url=d["source_url"],
                needs_review="true" if inferred else "false", review_reason="inferred: nearest United player named before 'MOTM' in the note" if inferred else "",
                notes="Who awarded it is not stated in the note.")

# ---------------------------------------------------------------- tournament awards (national teams and Club World Cup)
# (page, table header test, {column regex: (award_id, variant, result, position)}, month of the tournament)
TOURN = [
 ("FIFA_World_Cup_awards", lambda t: t["header"][:2] == ["World Cup", "Golden Ball"], {"^Golden Ball$": ("AW114", "Golden Ball", "winner", ""), "^Silver Ball$": ("AW114", "Golden Ball", "second", ""), "^Bronze Ball$": ("AW114", "Golden Ball", "third", "")}, 6),
 ("FIFA_World_Cup_awards", lambda t: t["header"][:2] == ["World Cup", "FIFA Young Player"], {"^FIFA Young Player$": ("AW114", "Best Young Player", "winner", "")}, 6),
 ("FIFA_World_Cup_awards", lambda t: t["header"][:2] == ["World Cup", "Goalkeepers"], {"^Goalkeepers$": ("AW114", "All-Star Team", "team_selection", "goalkeeper"), "^Defenders$": ("AW114", "All-Star Team", "team_selection", "defender"), "^Midfielders$": ("AW114", "All-Star Team", "team_selection", "midfielder"), "^Forwards$": ("AW114", "All-Star Team", "team_selection", "forward")}, 6),
 ("FIFA_World_Cup_awards", lambda t: "Dream Team" in t["near"], {"^Goalkeeper$": ("AW114", "Dream Team (fan vote)", "team_selection", "goalkeeper"), "^Defenders$": ("AW114", "Dream Team (fan vote)", "team_selection", "defender"), "^Midfielders$": ("AW114", "Dream Team (fan vote)", "team_selection", "midfielder"), "^Forwards$": ("AW114", "Dream Team (fan vote)", "team_selection", "forward")}, 6),
 ("FIFA_World_Cup_awards", lambda t: t["header"][:3] == ["World Cup", "Medium", "First place"], {"^First place$": ("AW114", "Golden Ball (contemporary selection, before FIFA's official award from 1982)", "winner", "")}, 6),
 ("UEFA_European_Championship_awards", lambda t: t["near"] == "Top goalscorer", {"^Golden Boot$": ("AW115", "Top scorer", "winner", ""), "^Silver Boot$": ("AW115", "Top scorer", "second", ""), "^Bronze Boot$": ("AW115", "Top scorer", "third", "")}, 6),
 ("UEFA_European_Championship_awards", lambda t: t["header"][:2] == ["Edition", "Goalkeepers"], {"^Goalkeepers$": ("AW115", "Team of the Tournament", "team_selection", "goalkeeper"), "^Defenders$": ("AW115", "Team of the Tournament", "team_selection", "defender"), "^Midfielders$": ("AW115", "Team of the Tournament", "team_selection", "midfielder"), "^Forwards$": ("AW115", "Team of the Tournament", "team_selection", "forward")}, 6),
 ("UEFA_European_Championship_Player_of_the_Tournament", lambda t: t["near"] == "Player of the Tournament" and t["header"][:2] == ["Edition", "Player"], {"^Player$": ("AW115", "Player of the Tournament", "winner", "")}, 6),
 ("FIFA_Club_World_Cup_awards", lambda t: t["near"] == "Golden Ball" and "Golden Ball" in t["header"], {"^Golden Ball$": ("AW107", "Golden Ball", "winner", ""), "^Silver Ball$": ("AW107", "Golden Ball", "second", ""), "^Bronze Ball$": ("AW107", "Golden Ball", "third", "")}, 12),
]
for page, sel, cmap, month in TOURN:
    path = os.path.join(WIKI, page + ".html")
    if not os.path.exists(path): continue
    for t in wikitables.tables(path):
        if not sel(t): continue
        H = t["header"]
        for texts, links in t["rows"]:
            y = re.search(r"\b(19|20)\d\d\b", texts[0] if texts else "")
            if not y: continue
            year = int(y.group(0)); season = season_of_month(year, month)
            medium = texts[1] if len(H) > 1 and H[1] == "Medium" else ""
            if medium and "France Football" not in medium: continue
            seen_here = set()
            for ci, h in enumerate(H):
                hit = next((v for pat, v in cmap.items() if re.search(pat, h)), None)
                if not hit or ci >= len(links): continue
                for l in links[ci]:
                    pid = title2pid.get(l)
                    if not pid or (pid, hit) in seen_here or at_club(pid, season) != "true": continue
                    seen_here.add((pid, hit))
                    aw, variant, res, pos = hit
                    add(award_id=aw, award_variant=variant, season_id=season, season_id_status="calculated", award_year=str(year),
                        canonical_player_id=pid, recipient_name=players[pid]["display_name"], recipient_link_method="wiki_link",
                        result=res, position_in_award=pos, source_url=WIKI_URL + page,
                        needs_review="true" if "contemporary" in variant else "false",
                        review_reason="selection by France Football and L'Équipe, not an official FIFA award" if "contemporary" in variant else "",
                        notes="United player at the time: appeared for United in the season containing the tournament.")

# ---------------------------------------------------------------- premierleague.com (club and Premier League articles)
# Curated from article titles and summaries (the article bodies are drawn by script and are not in the page).
# One row per article; see tools/awards/README.md.
CURATED = os.path.join(os.path.dirname(os.path.abspath(__file__)), "premierleague_curated.csv")
match_by_id = {m["match_id"]: m for m in matches}
for c in csv.DictReader(open(CURATED, encoding="utf-8")):
    pid = c["canonical_player_id"]
    if pid:
        assert pid in players and norm(players[pid]["display_name"])[-1] == norm(c["recipient_name"])[-1], (pid, c["recipient_name"])
    if c["table"] == "corroborate":
        hits = [r for r in ROWS if r["award_id"] == c["award_id"] and r["season_id"] == c["season_id"] and r["award_month"] == c["award_month"]
                and r["canonical_player_id"] == pid]
        assert len(hits) == 1, c
        hits[0].update(secondary_source="premierleague", secondary_source_url=c["source_url"], verification_status="corroborated")
        continue
    m = match_by_id.get(c["match_id"]) if c["match_id"] else None
    common = dict(award_id=c["award_id"], award_variant=c["award_variant"], season_id=c["season_id"],
                  season_id_status="calculated" if c["award_month"] else "observed", award_month=c["award_month"],
                  award_year=(c["award_month"] or (m["match_date"] if m else ""))[:4], award_date=m["match_date"] if m and c["award_id"] in ("AW010", "AW060") else "",
                  match_id=c["match_id"], team_code=c["team_code"], canonical_player_id=pid, recipient_name=c["recipient_name"],
                  recipient_link_method="curated_name" if pid else ("not_in_players_table" if c["team_code"] == "women" else "unmatched"),
                  while_at_club="true", source="premierleague", source_url=c["source_url"], needs_review=c["needs_review"],
                  review_reason=c["review_reason"], notes=c["notes"])
    if c["award_id"] == "AW010" and not m["season_id"] == c["season_id"]:
        common["season_id"] = m["season_id"]
    add(**common)
    if c["table"] == "potm":
        POTM.append(dict(match_id=m["match_id"], match_date=m["match_date"], season_id=m["season_id"], competition_code=m["competition_code"],
                         award_label="Player of the Match (Manchester United fan vote)", awarded_by="Manchester United (fan vote)",
                         recipient_name=c["recipient_name"], recipient_club="Manchester United", is_mufc_player="true", canonical_player_id=pid,
                         source="premierleague", source_url=c["source_url"], verification_status="single_source", needs_review="false", review_reason=""))
REPORT.setdefault("notes", []).append(f"premierleague.com curated rows: {sum(1 for _ in open(CURATED)) - 1}")

for r in ROWS:
    if r["award_id"] == "AW041" and r["season_id"] < "2017-18":
        r["award_variant"] = "Top assists in the Premier League (before the Playmaker award existed)"
ROWS[:] = [r for r in ROWS if not (r["award_id"] == "AW044" and r["season_id"] >= "1992-93")]

# ---------------------------------------------------------------- de-duplicate, ids, write
seen, out = set(), []
for r in sorted(ROWS, key=lambda r: (r["season_id"], r["award_id"], r["award_month"], r["award_date"], r["award_variant"], r["recipient_name"], r["result"])):
    k = (r["award_id"], r["award_variant"], r["season_id"], r["award_year"], r["award_month"], r["match_id"], r["recipient_name"], r["result"], r["position_in_award"])
    if k in seen: continue
    seen.add(k); out.append(r)
for i, r in enumerate(out, 1):
    r["award_record_id"] = f"AR{i:05d}"
os.makedirs(OUT, exist_ok=True)
AWARD_COLS = list(out[0].keys())
with open(f"{OUT}/mufc_individual_awards.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, AWARD_COLS); w.writeheader(); w.writerows(out)
with open(f"{OUT}/mufc_award_types.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh); w.writerow(CAT_COLUMNS); w.writerows(CATALOGUE)
POTM.sort(key=lambda r: (r["match_date"], r["source"]))
for i, r in enumerate(POTM, 1): r["potm_record_id"] = f"PM{i:05d}"
POTM_COLS = ["potm_record_id", "match_id", "match_date", "season_id", "competition_code", "award_label", "awarded_by", "recipient_name",
             "recipient_club", "is_mufc_player", "canonical_player_id", "source", "source_url", "verification_status", "needs_review", "review_reason"]
with open(f"{OUT}/mufc_player_of_the_match.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, POTM_COLS); w.writeheader(); w.writerows(POTM)

# ---------------------------------------------------------------- coverage: award x season
all_seasons = [r["season_id"] for r in csv.DictReader(open(f"{REPO}/data/published/mufc_seasons.csv", encoding="utf-8"))]
cur = "2025-26"
cov = []
won = collections.defaultdict(int)
for r in out:
    won[(r["award_id"], r["season_id"])] += 1
potm_by_season = collections.Counter(r["season_id"] for r in POTM)
matches_by_season = collections.Counter(m["season_id"] for m in matches if m["match_status"] == "played")
for c in CATALOGUE:
    aw, first, last, status = c[0], c[9], c[10], c[14]
    fs = season_of_label(first) or (season_ending(int(first[:4])) if re.match(r"\d{4}", first or "") else None)
    ls = season_of_label(last) or (season_ending(int(last[:4])) if re.match(r"\d{4}", last or "") else cur)
    for s in all_seasons:
        n = won.get((aw, s), 0)
        if s > cur:
            # season in progress: list only awards already won by a United player this season
            if n: cov.append(dict(award_id=aw, season_id=s, coverage_status="partial", mufc_records=n, note="season in progress"))
            continue
        if fs and s < fs: continue
        if s > ls: continue
        if not fs and status == "partial" and aw != "AW010":
            if n: cov.append(dict(award_id=aw, season_id=s, coverage_status="partial", mufc_records=n, note=c[15]))
            continue
        if not fs and status != "not_collected" and aw != "AW010": continue
        if aw == "AW010":
            k = "partial"
            note = f"{potm_by_season.get(s, 0)} of {matches_by_season.get(s, 0)} matches have a player of the match in mufc_player_of_the_match.csv"
            if not potm_by_season.get(s): continue
        elif status == "not_collected":
            k, note = "not_collected", c[15]
        elif n:
            k, note = "mufc_recipient", ""
        else:
            k, note = "no_mufc_recipient", ""
        cov.append(dict(award_id=aw, season_id=s, coverage_status=k, mufc_records=n, note=note))
with open(f"{OUT}/mufc_award_coverage.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, ["award_id", "season_id", "coverage_status", "mufc_records", "note"]); w.writeheader(); w.writerows(cov)

REPORT["counts"] = [f"awards rows {len(out)}", f"potm rows {len(POTM)}", f"coverage rows {len(cov)}",
                    f"needs_review {sum(r['needs_review'] == 'true' for r in out)}"]
json.dump(REPORT, open(f"{OUT}/awards_build_report.json", "w"), indent=1, ensure_ascii=False)
print("\n".join(REPORT["counts"]))
