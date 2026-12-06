"""Parse cached MUFCInfo player pages into one JSON record per player.

Usage: python3 -I parse_players.py RAW_DIR OUT_JSONL
"""
import html
import json
import os
import re
import sys

from bs4 import BeautifulSoup

RAW, OUT = sys.argv[1], sys.argv[2]
BASE = "https://www.mufcinfo.com/manupag/a-z_player_archive/a-z_player_archive_pages/"

SEASON_COMPS = ["league", "league_cup", "fa_cup", "charity_shield", "european_cup",
                "europa_league", "super_cup", "cup_winners_cup", "intercontinental_cup", "club_world_cup"]

LABELS = ["Name", "Birthdate", "Birthplace", "Height", "Weight", "Years at Club", "Signing Info",
          "Previous Clubs", "Debut", "Farewell", "Passed Away"]


def clean(t):
    return re.sub(r"\s+", " ", html.unescape(t or "")).strip()


def to_int(t):
    t = clean(t)
    return int(t) if re.fullmatch(r"-?\d+", t) else None


def parse(path, slug):
    soup = BeautifulSoup(open(path, encoding="utf-8", errors="replace").read(), "lxml")
    rec = {"slug": slug, "url": BASE + slug + ".html"}
    h1 = soup.find("h1", class_="pagetitle-red-left")
    rec["display_name"] = clean(h1.get_text()) if h1 else None
    h2s = soup.find_all("h2", class_="data_fields_left")
    rec["position_raw"] = None
    rec["nationality_raw"] = None
    for h in h2s:
        t = clean(h.get_text())
        if t.startswith("Position:"):
            rec["position_raw"] = clean(t[len("Position:"):]) or None
        elif t:
            rec["nationality_raw"] = t
    # info block
    info = {}
    for strong in soup.find_all("strong"):
        lab = clean(strong.get_text()).rstrip(":").strip()
        if lab in LABELS and lab not in info:
            td = strong.find_parent("td")
            if td is not None:
                txt = clean(td.get_text(" "))
                txt = re.sub(r"^" + re.escape(lab) + r"\s*:\s*", "", txt)
                info[lab] = txt or None
    rec["info"] = info
    # season table: rows whose 2nd cell links to results_archive ?season=
    seasons = []
    for a in soup.find_all("a", href=re.compile(r"results_archive\.html\?season=")):
        tr = a.find_parent("tr")
        tds = tr.find_all("td")
        if len(tds) < 24:
            continue
        vals = [to_int(td.get_text()) for td in tds[2:24]]
        row = {"season": clean(a.get_text())}
        for i, c in enumerate(SEASON_COMPS):
            row[c + "_goals"] = vals[2 * i]
            row[c + "_apps"] = vals[2 * i + 1]
        row["season_goals"], row["season_apps"] = vals[20], vals[21]
        seasons.append(row)
    rec["seasons"] = seasons
    # all matches played: rows whose date links to match_sql
    matches = []
    for a in soup.find_all("a", href=re.compile(r"match_sql\.php\?my_match_date=")):
        tr = a.find_parent("tr")
        if tr is None:
            continue
        tds = tr.find_all("td")
        if len(tds) < 10:
            continue
        date = re.search(r"my_match_date=([0-9-]+)", a["href"]).group(1)
        comp_img = tds[2].find("img")
        comp = clean(comp_img.get("alt")) if comp_img else clean(tds[2].get_text())
        opp = clean(tds[4].get_text())
        texts = [clean(td.get_text()) for td in tds]
        matches.append({
            "date": date,
            "competition": comp,
            "opponent": opp,
            "wdl": texts[5] or None,
            "score": texts[6] or None,
            "han": texts[7] or None,
            "player_goals": to_int(texts[8]),
            "scorers": texts[9] if len(texts) > 9 else None,
            "opp_scorers": texts[10] if len(texts) > 10 else None,
        })
    # keep only the "All Matches played" table: de-duplicate by (date, opponent)
    seen, uniq = set(), []
    for m in matches:
        k = (m["date"], m["opponent"])
        if k in seen:
            continue
        seen.add(k)
        uniq.append(m)
    rec["matches"] = uniq
    rec.update(parse_sections(soup))
    return rec


SECTION_HEADERS = {
    ("No", "Date", "Opponent", "Competition"): "red_cards",
    ("No", "Date", "Opponent", "WDL", "F-A", "Competition"): "finals",
    ("No", "Date", "Opponents", "Competition", "Penaltys"): "penalties",
    ("No", "Date", "Opponent", "Competition", "Own Goals"): "own_goals",
    ("No", "Date", "Opponent", "Competition", "Goals"): "hat_tricks",
}


def parse_sections(soup):
    out = {v: None for v in SECTION_HEADERS.values()}
    for t in soup.find_all("table"):
        if t.find("table"):
            continue
        rows = t.find_all("tr")
        if not rows:
            continue
        hdr = tuple(clean(c.get_text(" ")) for c in rows[0].find_all(["td", "th"]))
        key = SECTION_HEADERS.get(hdr)
        if key is None or out[key] is not None:
            continue
        body_rows = rows[1:]
        if not body_rows:
            nxt = t.find_next("table")
            body_rows = nxt.find_all("tr") if nxt is not None else []
        items = []
        for r in body_rows:
            a = r.find("a", href=re.compile(r"my_match_date="))
            cells = [clean(c.get_text(" ")) for c in r.find_all("td")]
            if a is None:
                if len(cells) >= len(hdr):
                    m = re.match(r"(\d{2})-(\d{2})-(\d{4})", cells[1])
                    if not m:
                        continue
                    date = f"{m.group(3)}-{m.group(2)}-{m.group(1)}"
                else:
                    continue
            else:
                date = re.search(r"my_match_date=([0-9-]+)", a["href"]).group(1)
            items.append({"date": date, "cells": cells[2:]})
        out[key] = items
    return out


with open(OUT, "w", encoding="utf-8") as out:
    n = 0
    for f in sorted(os.listdir(RAW)):
        if not f.endswith(".html"):
            continue
        rec = parse(os.path.join(RAW, f), f[:-5])
        out.write(json.dumps(rec, ensure_ascii=False) + "\n")
        n += 1
print("parsed", n)
