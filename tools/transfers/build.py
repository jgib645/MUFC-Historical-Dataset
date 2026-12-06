"""Build mufc_player_transfers.csv (dataset 37) from MUFCInfo player pages and Wikipedia season pages.

Usage:
  python3 -I tools/transfers/build.py PLAYERS_JSONL WIKI_SEASON_DIR PUBLISHED_DIR [OPPONENTS_CSV]

PLAYERS_JSONL is the output of tools/mufcinfo/parse_players.py on the cached MUFCInfo pages.
WIKI_SEASON_DIR holds YYYY.html season pages (tools/transfers/fetch_wiki_seasons.sh).
OPPONENTS_CSV (optional) is mufc_opponents.csv from PR 8, used to fill counterparty_opponent_id.
"""
import csv, glob, json, os, re, sys, unicodedata, collections
from datetime import date

sys.path.insert(0, os.path.dirname(__file__))
from mufcinfo_moves import split_spells, SPELL_SPLIT, FAREWELL_SPLIT, parse_signing_segment, parse_farewell_segment  # noqa
from wiki_transfers import season_rows, wfee  # noqa
from wiki_infobox_loans import infobox_spells  # noqa

PJ, WD, PUB = sys.argv[1], sys.argv[2], sys.argv[3]
OPP = sys.argv[4] if len(sys.argv) > 4 and sys.argv[4] != "-" else None
WP = sys.argv[5] if len(sys.argv) > 5 else None  # optional: dir of P#####.html Wikipedia player articles
WT = sys.argv[6] if len(sys.argv) > 6 else None  # optional: P#####<TAB>title list for those articles
WIKI_SEASON_URL = "https://en.wikipedia.org/wiki/{y}%E2%80%93{y2}_Manchester_United_F.C._season"

COLS = ["transfer_id", "canonical_player_id", "player_name", "player_link_status", "spell_number", "direction",
        "movement_type", "movement_date", "movement_date_precision", "season_id", "counterparty_club",
        "counterparty_opponent_id", "loan_end_date", "fee_gbp", "fee_status", "add_ons_gbp", "fee_note",
        "fee_source", "source", "source_url", "source_text", "secondary_source", "secondary_source_url",
        "secondary_fee_text", "corroboration_status", "needs_review", "review_note"]


def norm(s):
    s = (s or "").translate(str.maketrans({"ø": "o", "Ø": "O", "æ": "ae", "ß": "ss", "ł": "l", "đ": "d", "ı": "i"}))
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"\(.*?\)", "", s)
    return re.sub(r"[^a-z ]", "", s.replace("-", " ")).strip()


def season_of(d):
    if not d or len(d) < 4:
        return ""
    y = int(d[:4])
    m = int(d[5:7]) if len(d) >= 7 else 7
    s = y if m >= 7 else y - 1
    return f"{s}-{str(s + 1)[-2:]}" if s != 1999 else "1999-00"


def to_date(d):
    if not d:
        return None
    p = d.split("-")
    try:
        return date(int(p[0]), int(p[1]) if len(p) > 1 else 7, int(p[2]) if len(p) > 2 else 1)
    except ValueError:
        return None


# ---------- players ----------
players = {r["canonical_player_id"]: r for r in csv.DictReader(open(os.path.join(PUB, "mufc_players.csv")))}
slug2pid = {r["source_player_id"]: r["canonical_player_id"]
            for r in csv.DictReader(open(os.path.join(PUB, "player_source_identities.csv"))) if r["source"] == "mufcinfo"}

# ---------- opponents ----------
opp = {}
if OPP and os.path.exists(OPP):
    for r in csv.DictReader(open(OPP)):
        for k in (r["opponent_name"], r["lineage_name"]):
            opp.setdefault(norm(k), r["opponent_id"])
ALIASES = {"glasgow celtic": "celtic", "glasgow rangers": "rangers", "paris st germain": "paris saintgermain",
           "real madrid cf": "real madrid", "fc juventus": "juventus", "staleybridge celtic": "stalybridge celtic",
           "fc barcelona": "barcelona", "inter milan": "internazionale", "fc porto": "porto"}


def opp_id(club):
    n = norm(club)
    n = ALIASES.get(n, n)
    return opp.get(n) or opp.get(re.sub(r"^(fc|afc|sc|ac) | (fc|afc)$", "", n)) or ""


# ---------- MUFCInfo ----------
rows = []
for line in open(PJ):
    r = json.loads(line)
    pid = slug2pid.get(r["slug"])
    if not pid:
        continue
    name = players[pid]["display_name"]
    si = r["info"].get("Signing Info") or ""
    fw = r["info"].get("Farewell") or ""
    if fw.strip() == "None":
        fw = ""
    for direction_text, splitter, fn in ((si, SPELL_SPLIT, parse_signing_segment), (fw, FAREWELL_SPLIT, parse_farewell_segment)):
        segs = split_spells(direction_text, splitter)
        for i, seg in enumerate(segs):
            if fn is parse_signing_segment and re.search(r"Transferred to", seg) and "from" not in seg.lower():
                seg2 = seg.replace("Transferred to", "Transferred from")
                moves = fn(seg2)
                for m in moves:
                    m["extra"] = "source says 'Transferred to' in its signing text; read as an arrival"
            else:
                moves = fn(seg)
            if not moves:
                rows.append(dict(canonical_player_id=pid, player_name=name, player_link_status="mufcinfo_player_page",
                                 spell_number=i + 1, direction="in" if fn is parse_signing_segment else "out",
                                 movement_type="unknown", movement_date="", movement_date_precision="unknown",
                                 fee_status="not_recorded", source="mufcinfo", source_url=r["url"], source_text=seg,
                                 needs_review="true", review_note="source text not understood"))
                continue
            for m in moves:
                f = m["fee"]
                review = []
                if not f["clean"]:
                    review.append("fee text only partly understood")
                if m.get("extra"):
                    review.append(m["extra"] if m["extra"] != "no verb in source text" else "no verb in source text")
                if m["precision"] == "unknown" and m["movement_type"] not in ("academy_trainee", "signed_professional"):
                    review.append("date missing or unreadable")
                rows.append(dict(
                    canonical_player_id=pid, player_name=name, player_link_status="mufcinfo_player_page",
                    spell_number=i + 1, direction=m["direction"], movement_type=m["movement_type"],
                    movement_date=m["date"], movement_date_precision=m["precision"], season_id=season_of(m["date"]),
                    counterparty_club=m["club"], counterparty_opponent_id=opp_id(m["club"]) if m["club"] else "",
                    fee_gbp=f["fee_gbp"], fee_status=f["fee_status"], add_ons_gbp=f["add_ons_gbp"], fee_note=f["fee_note"],
                    fee_source="mufcinfo" if f["fee_status"] in ("reported", "free", "undisclosed", "swap") else "",
                    source="mufcinfo", source_url=r["url"], source_text=m["raw"],
                    needs_review="true" if review else "false", review_note="; ".join(review)))

# ---------- Wikipedia season transfer tables ----------
name_idx = collections.defaultdict(set)
for pid, p in players.items():
    for n in [p["display_name"], p["full_name"]] + [a for a in (p["aliases"] or "").split(";") if a]:
        name_idx[norm(n)].add(pid)
sur_idx = collections.defaultdict(set)
for pid, p in players.items():
    parts = norm(p["display_name"]).split()
    if parts:
        sur_idx[(parts[0][:1], parts[-1])].add(pid)


def career_ok(pid, d, slack=2):
    p = players[pid]
    try:
        a = int(p["mufc_first_season"][:4]) - slack
        b = int(p["mufc_last_season"][:4]) + slack
    except ValueError:
        return True
    y = int(d[:4]) if d else None
    return y is None or a <= y <= b + 1


def match_player(name, d):
    n = norm(name)
    c = {pid for pid in name_idx.get(n, set()) if career_ok(pid, d)}
    if len(c) == 1:
        return c.pop(), "name"
    if len(c) > 1:
        return "", "ambiguous"
    parts = n.split()
    if len(parts) >= 2:
        c = {pid for pid in sur_idx.get((parts[0][:1], parts[-1]), set()) if career_ok(pid, d, 1)}
        if len(c) == 1:
            return c.pop(), "initial_surname"
    return "", "not_in_players_table"


IN_TYPES = {"permanent_transfer", "free_transfer", "loan_in", "loan_made_permanent", "re_signed", "unknown",
            "returned_from_retirement", "non_contract"}
OUT_TYPES = {"permanent_transfer", "free_transfer", "released", "contract_expired", "contract_cancelled", "retired",
             "loan_in_ended", "unknown"}

wiki_stats = collections.Counter()
for f in sorted(glob.glob(os.path.join(WD, "*.html"))):
    y = int(os.path.basename(f)[:4])
    url = WIKI_SEASON_URL.format(y=y, y2="2000" if y == 1999 else f"{(y + 1) % 100:02d}")
    seen = set()
    for w in season_rows(f, url):
        key = (w["kind"], norm(w["name"]), w["date"], norm(w["club"]))
        if key in seen:
            continue
        seen.add(key)
        pid, how = match_player(w["name"], w["date"])
        fee_gbp, fee_status, addon, fnote = wfee(w["fee_text"])
        club = w["club"]
        lowc = club.lower()
        kind = w["kind"]
        if kind == "in":
            direction, mt = "in", ("free_transfer" if fee_status == "free" else "permanent_transfer")
            if re.search(r"youth|academy|promoted|scholar", lowc + " " + w["fee_text"].lower()):
                mt, fee_status, fee_gbp = "academy_trainee", "not_applicable", ""
        elif kind == "out":
            direction = "out"
            if re.search(r"^released|^free agent|^unattached|end of contract|contract expired|^none$|^—$", lowc) or not club:
                mt, club = "released", ""
                fee_gbp, fee_status = "", "not_applicable"
            elif "deceased" in lowc or "died" in lowc:
                mt, club, fee_gbp, fee_status = "died", "", "", "not_applicable"
            elif "retire" in lowc or "retire" in w["fee_text"].lower():
                mt, club, fee_gbp, fee_status = "retired", "", "", "not_applicable"
            else:
                mt = "free_transfer" if fee_status == "free" else "permanent_transfer"
        elif kind == "loan_in":
            direction, mt = "in", "loan_in"
        else:
            direction, mt = "out", "loan_out"
        if kind.startswith("loan") and fee_status == "not_recorded":
            fee_status = "not_recorded"
        wiki_stats[kind] += 1
        # try to corroborate a MUFCInfo row
        hit = None
        if pid and kind in ("in", "out", "loan_in"):
            cands = [r for r in rows if r["canonical_player_id"] == pid and r["source"] == "mufcinfo"
                     and r["direction"] == direction
                     and r["movement_type"] in (IN_TYPES if direction == "in" else OUT_TYPES)]
            wd = to_date(w["date"])
            best = None
            for r in cands:
                rd = to_date(r["movement_date"])
                if wd and rd:
                    gap = abs((wd - rd).days)
                    tol = 75 if r["movement_date_precision"] == "day" else 400
                    same_club = norm(club) and norm(club) in norm(r["counterparty_club"]) or (
                        norm(r["counterparty_club"]) and norm(r["counterparty_club"]) in norm(club))
                    if (gap <= tol or (same_club and gap <= 250)) and (best is None or gap < best[0]):
                        best = (gap, r)
            if best:
                hit = best[1]
        if hit:
            hit["secondary_source"] = "wikipedia"
            hit["secondary_source_url"] = url
            hit["secondary_fee_text"] = w["fee_text"]
            if not hit["counterparty_club"] and club:
                hit["counterparty_club"] = club
                hit["counterparty_opponent_id"] = opp_id(club)
            mf = hit["fee_status"]
            if mf == "not_recorded" and fee_status in ("reported", "free", "undisclosed"):
                hit.update(fee_gbp=fee_gbp, fee_status=fee_status, add_ons_gbp=hit.get("add_ons_gbp") or addon,
                           fee_source="wikipedia")
                if fnote:
                    hit["fee_note"] = "; ".join(x for x in [hit.get("fee_note", ""), fnote] if x)
                hit["corroboration_status"] = "filled_from_secondary"
            elif mf == "reported" and fee_status == "reported" and fee_gbp:
                a, b = float(hit["fee_gbp"]), float(fee_gbp)
                hit["corroboration_status"] = "corroborated" if abs(a - b) <= 0.1 * max(a, b) else "conflict"
            elif mf == fee_status:
                hit["corroboration_status"] = "corroborated"
            elif mf in ("reported", "free", "undisclosed") and fee_status in ("reported", "free", "undisclosed"):
                hit["corroboration_status"] = "conflict" if not (mf == "reported" and fee_status == "undisclosed") else "corroborated"
            else:
                hit["corroboration_status"] = "corroborated"
            continue
        rows.append(dict(
            canonical_player_id=pid, player_name=w["name"],
            player_link_status=("wikipedia_" + how) if pid else how,
            spell_number="", direction=direction, movement_type=mt, movement_date=w["date"],
            movement_date_precision=w["precision"], season_id=season_of(w["date"]) or f"{y}-{str(y + 1)[-2:]}",
            counterparty_club=club, counterparty_opponent_id=opp_id(club) if club else "",
            loan_end_date=w["end_date"] if kind.startswith("loan") else "",
            fee_gbp=fee_gbp, fee_status=fee_status if not kind.startswith("loan") or w["fee_text"] else "not_recorded",
            add_ons_gbp=addon, fee_note=fnote, fee_source="wikipedia" if fee_status in ("reported", "free", "undisclosed") else "",
            source="wikipedia", source_url=url, source_text=" | ".join(x for x in [w["name"], w["club"], w["fee_text"]] if x),
            corroboration_status="secondary_only", needs_review="true" if how == "ambiguous" else "false",
            review_note="several players share this name" if how == "ambiguous" else ""))
        if kind == "loan_in" and pid:
            pass

# ---------- Wikipedia player infoboxes: loans out and wartime guest spells ----------
titles = dict(l.rstrip("\n").split("\t") for l in open(WT)) if WT else {}
infobox_added = 0
if WP:
    for f in sorted(glob.glob(os.path.join(WP, "P*.html"))):
        pid = os.path.basename(f)[:-5]
        if pid not in players:
            continue
        url = "https://en.wikipedia.org/wiki/" + titles.get(pid, "")
        for sp in infobox_spells(f):
            mt = "loan_out" if sp["kind"] == "loan" else "wartime_guest"
            dup = False
            for r in rows:
                if (r["canonical_player_id"] == pid and r["movement_type"] == "loan_out"
                        and norm(r["counterparty_club"])[:8] == norm(sp["club"])[:8]
                        and (not sp["start_year"] or abs(int((r["movement_date"] or "0")[:4]) - int(sp["start_year"])) <= 1)):
                    dup = True
                    break
            if dup:
                continue
            y0, y1 = sp["start_year"], sp["end_year"]
            rows.append(dict(
                canonical_player_id=pid, player_name=players[pid]["display_name"], player_link_status="wikipedia_article",
                spell_number="", direction="out", movement_type=mt, movement_date=y0,
                movement_date_precision="year" if y0 else "unknown", season_id="",
                counterparty_club=sp["club"], counterparty_opponent_id=opp_id(sp["club"]),
                loan_end_date=y1 if (y1 and mt == "loan_out") else "", fee_gbp="", fee_status="not_recorded",
                add_ons_gbp="", fee_note="", fee_source="", source="wikipedia", source_url=url,
                source_text="infobox: " + sp["raw"], corroboration_status="secondary_only", needs_review="false",
                review_note="" if y0 else ""))
            infobox_added += 1

# MUFCInfo-only rows
for r in rows:
    r.setdefault("corroboration_status", "")
    if not r["corroboration_status"]:
        r["corroboration_status"] = "primary_only" if r["source"] == "mufcinfo" else "secondary_only"

# ---------- ids, sorting, write ----------
DIR_ORDER = {"in": 0, "contract": 1, "out": 2}
rows.sort(key=lambda r: (r.get("canonical_player_id") or "P99999", r.get("canonical_player_id") and "" or norm(r["player_name"]),
                         (r.get("movement_date") or "9999"), DIR_ORDER[r["direction"]]))
for i, r in enumerate(rows, 1):
    r["transfer_id"] = f"TR{i:05d}"
out = os.path.join(PUB, "mufc_player_transfers.csv")
with open(out, "w", newline="") as fh:
    w = csv.DictWriter(fh, COLS, extrasaction="ignore", lineterminator="\n")
    w.writeheader()
    for r in rows:
        w.writerow({c: r.get(c, "") for c in COLS})

# ---------- report ----------
rep = {
    "rows": len(rows),
    "by_source": collections.Counter(r["source"] for r in rows),
    "by_movement_type": collections.Counter(f'{r["direction"]}:{r["movement_type"]}' for r in rows),
    "by_fee_status": collections.Counter(r["fee_status"] for r in rows if r["direction"] != "contract"),
    "corroboration": collections.Counter(r["corroboration_status"] for r in rows),
    "player_link_status": collections.Counter(r["player_link_status"] for r in rows),
    "needs_review": sum(r["needs_review"] == "true" for r in rows),
    "players_with_rows": len({r["canonical_player_id"] for r in rows if r["canonical_player_id"]}),
    "wikipedia_rows_read": wiki_stats,
    "wikipedia_infobox_rows_added": infobox_added,
    "counterparty_linked_to_opponent": sum(bool(r["counterparty_opponent_id"]) for r in rows),
    "counterparty_named": sum(bool(r["counterparty_club"]) for r in rows),
}
json.dump(rep, open(os.path.join(PUB, "transfers_build_report.json"), "w"), indent=1, default=dict)
print(json.dumps(rep, indent=1, default=dict))
