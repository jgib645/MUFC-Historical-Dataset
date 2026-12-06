"""Build mufc_assist_observations.csv (dataset 38) from curated MUFCInfo match notes.

MUFCInfo match pages do not record assists; a few match notes mention them in prose. Those mentions were read by hand
into tools/assists/mufcinfo_assist_notes.csv (one row per player per note, with the quote). This script links each
row to a player id and match id.

Usage: python3 -I tools/assists/build.py PUBLISHED_DIR MATCHES_CSV
"""
import csv, os, re, sys, unicodedata, collections

PUB, MATCHES = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
COLS = ["assist_observation_id", "canonical_player_id", "player_name", "observation_type", "match_id", "match_date",
        "season_id", "assists", "assists_qualifier", "assisted_player_ids", "assisted_player_names", "source",
        "source_url", "source_quote", "link_note"]


def norm(s):
    s = (s or "").translate(str.maketrans({"ø": "o", "Ø": "O", "æ": "ae", "ß": "ss", "ł": "l", "đ": "d", "ı": "i"}))
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z ]", "", s.replace("-", " ")).strip()


def season_of(d):
    y, m = int(d[:4]), int(d[5:7])
    s = y if m >= 7 else y - 1
    return "1999-00" if s == 1999 else f"{s}-{str(s + 1)[-2:]}"


players = {r["canonical_player_id"]: r for r in csv.DictReader(open(os.path.join(PUB, "mufc_players.csv")))}
date2match = {}
for r in csv.DictReader(open(MATCHES)):
    if r["match_category"] in ("official", "") or True:
        date2match.setdefault(r["match_date"], []).append(r["match_id"])
apps = collections.defaultdict(set)  # match_id -> players
for r in csv.DictReader(open(os.path.join(PUB, "mufc_match_appearances.csv"))):
    apps[r["match_id"]].add(r["canonical_player_id"])
name_idx = collections.defaultdict(set)
for pid, p in players.items():
    for n in [p["display_name"], p["full_name"]] + [a for a in (p["aliases"] or "").split(";") if a]:
        name_idx[norm(n)].add(pid)
    parts = norm(p["display_name"]).split()
    if parts:
        name_idx["~" + parts[-1]].add(pid)

SPECIAL = {"Juan Sebastian Veron": "juan sebastian veron", "Fred": "fred", "Angel Di Maria": "angel di maria"}


def find(name, mids):
    n = norm(name)
    cand = set(name_idx.get(n, set()))
    if not cand:
        cand = set(name_idx.get("~" + n.split()[-1], set()))
    if mids:
        on = {p for p in cand if any(p in apps[m] for m in mids)}
        if on:
            cand = on
    if len(cand) > 1:  # keep the one whose career covers the date
        cand = {p for p in cand if mids and any(p in apps[m] for m in mids)} or cand
    return (cand.pop() if len(cand) == 1 else ""), len(cand)


rows = []
for i, r in enumerate(csv.DictReader(open(os.path.join(HERE, "mufcinfo_assist_notes.csv"))), 1):
    d = r["match_date"]
    mids = date2match.get(d, [])
    is_match = r["observation_type"] == "match"
    pid, n = find(r["player_name"], mids if is_match or True else [])
    if not pid:
        pid, n = find(r["player_name"], [])
    note = []
    mid = mids[0] if len(mids) == 1 else ""
    if len(mids) > 1:
        note.append("several matches on this date")
    if not pid:
        note.append("player not linked")
    if not is_match:
        note.append("total reported in the note of match on this date; the match id is where the note appears")
    season = "1999-00" if r["player_name"] == "David Beckham" else season_of(d)
    a_ids, a_names = [], [x.strip() for x in r["assisted_player"].split(";") if x.strip()]
    for an in a_names:
        ap, _ = find(an, mids)
        a_ids.append(ap)
    rows.append(dict(canonical_player_id=pid, player_name=players[pid]["display_name"] if pid else r["player_name"],
                     observation_type=r["observation_type"], match_id=mid, match_date=d, season_id=season,
                     assists=r["assists"], assists_qualifier=r["assists_qualifier"],
                     assisted_player_ids=";".join(a_ids), assisted_player_names=";".join(a_names), source="mufcinfo",
                     source_url=f"https://www.mufcinfo.com/manupag/match_data/match_sql.php?my_match_date={d}",
                     source_quote=r["source_quote"], link_note="; ".join(note)))
rows.sort(key=lambda r: (r["match_date"], r["player_name"]))
for i, r in enumerate(rows, 1):
    r["assist_observation_id"] = f"AO{i:04d}"
with open(os.path.join(PUB, "mufc_assist_observations.csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, COLS, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
print(len(rows), "rows;", sum(1 for r in rows if not r["canonical_player_id"]), "unlinked;",
      sum(1 for r in rows if r["observation_type"] == "match" and not r["match_id"]), "match rows without match id")
for r in rows:
    if not r["canonical_player_id"] or (r["assisted_player_names"] and "" in r["assisted_player_ids"].split(";")):
        print("  check:", r["match_date"], r["player_name"], r["assisted_player_names"], r["assisted_player_ids"])
