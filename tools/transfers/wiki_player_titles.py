"""Find Wikipedia article titles for players: links on the cached season pages whose text matches a player who
played that season, plus titles already used by tools/mufcinfo (/tmp/work/wiki_titles.tsv). Writes /tmp/work/all_titles.tsv.
Run from the repo root."""
import csv, glob, os, re, sys, urllib.parse, unicodedata, collections
from bs4 import BeautifulSoup
def norm(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z ]", "", re.sub(r"\(.*?\)", "", s).replace("-", " ")).strip()
pub = "data/published"
players = {r["canonical_player_id"]: r for r in csv.DictReader(open(f"{pub}/mufc_players.csv"))}
by_season = collections.defaultdict(set)
for r in csv.DictReader(open(f"{pub}/mufc_seasonal_stats.csv")):
    by_season[r["season_id"]].add(r["canonical_player_id"])
known = dict(l.rstrip("\n").split("\t") for l in open("/tmp/work/wiki_titles.tsv"))
votes = collections.defaultdict(collections.Counter)
dirs = ["/tmp/wiki_seasons"]
for f in glob.glob("/tmp/wiki_seasons/*.html"):
    y = int(os.path.basename(f)[:4]); sid = f"{y}-{str(y+1)[-2:]}" if y != 1999 else "1999-00"
    cands = by_season.get(sid, set())
    idx = collections.defaultdict(set)
    for pid in cands:
        p = players[pid]; n = norm(p["display_name"]).split()
        for nm in [p["display_name"], p["full_name"]]:
            idx[norm(nm)].add(pid)
        if n: idx[n[-1]].add(pid); idx[(n[0][:1] + " " + n[-1])].add(pid)
    soup = BeautifulSoup(open(f, encoding="utf-8"), "lxml")
    for a in soup.select('#mw-content-text a[href*="/wiki/"]'):
        t = urllib.parse.unquote(a["href"].split("/wiki/",1)[1].split("#")[0])
        if ":" in t: continue
        txt = norm(a.get_text())
        if not txt: continue
        parts = txt.split()
        hits = idx.get(txt) or (idx.get(parts[0][:1] + " " + parts[-1]) if len(parts) > 1 else None) or (idx.get(txt) if len(parts) == 1 else None)
        if hits and len(hits) == 1:
            votes[next(iter(hits))][t] += 1
out = {}
for pid, c in votes.items():
    t, n = c.most_common(1)[0]
    out[pid] = t
out.update(known)
with open("/tmp/work/all_titles.tsv", "w") as fh:
    for pid, t in sorted(out.items()): fh.write(f"{pid}\t{t}\n")
print(len(out), "of", len(players))
