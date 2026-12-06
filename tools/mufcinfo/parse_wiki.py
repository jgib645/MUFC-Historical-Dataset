"""Parse Wikipedia Manchester United season pages (squad statistics tables) and player pages
(club career statistics tables, Manchester United rows; national team tables).
Usage: python3 -I parse_wiki.py WIKI_DIR OUT_JSONL
"""
import glob, json, os, re, sys
from bs4 import BeautifulSoup

WIKI, OUT = sys.argv[1], sys.argv[2]


def txt(c):
    for s in c.find_all(["sup"]):
        s.decompose()
    return re.sub(r"\s+", " ", c.get_text(" ")).strip()


def num(t):
    """'15(2)' -> (starts 15, subs 2); '17' -> (17, None); '–'/'' -> None."""
    t = (t or "").replace("−", "-").strip()
    m = re.fullmatch(r"(\d+)\s*\(\s*(\d+)\s*\)", t)
    if m:
        return int(m.group(1)), int(m.group(2))
    m = re.fullmatch(r"\d+", t)
    if m:
        return int(t), None
    return None


def expand(table):
    """Return the table as a grid of cell objects with rowspan/colspan expanded."""
    grid, spans = [], {}
    for tr in table.find_all("tr"):
        row, col = [], 0
        cells = tr.find_all(["th", "td"], recursive=False)
        it = iter(cells)
        while True:
            if (len(row)) in spans and spans[len(row)][0] > 0:
                n, c = spans[len(row)]
                row.append(c)
                spans[len(row) - 1] = (n - 1, c)
                continue
            try:
                c = next(it)
            except StopIteration:
                break
            cs = int(re.sub(r"\D", "", c.get("colspan", "1")) or 1)
            rs = int(re.sub(r"\D", "", c.get("rowspan", "1")) or 1)
            for _ in range(cs):
                if rs > 1:
                    spans[len(row)] = (rs - 1, c)
                row.append(c)
        # trailing spans
        while len(row) in spans and spans[len(row)][0] > 0:
            n, c = spans[len(row)]
            row.append(c)
            spans[len(row) - 1] = (n - 1, c)
        grid.append(row)
    return grid


def season_pages():
    out = []
    for f in sorted(glob.glob(os.path.join(WIKI, "seasons", "*.html"))):
        y = int(os.path.basename(f)[:4])
        sid = f"{y}-{str(y + 1)[2:]}"
        soup = BeautifulSoup(open(f, encoding="utf-8").read(), "lxml")
        canon = soup.find("link", rel="canonical")
        url = canon["href"] if canon else None
        for t in soup.select("table.wikitable"):
            ths = " ".join(x.get_text(" ") for x in t.find_all("th")[:14])
            if not ("Apps" in ths and "Name" in ths):
                continue
            grid = expand(t)
            if len(grid) < 3:
                continue
            h1 = [txt(c) for c in grid[0]]
            h2 = [txt(c) for c in grid[1]]
            try:
                ni = h1.index("Name")
            except ValueError:
                continue
            cols = []   # (index, group, kind)
            for i, (a, b) in enumerate(zip(h1, h2)):
                if i <= ni:
                    continue
                if b in ("Apps", "Goals"):
                    cols.append((i, a, b.lower()))
                elif a == "Discipline":
                    cols.append((i, "Discipline", None))
            disc = [i for i, g, k in cols if g == "Discipline"]
            for r in grid[2:]:
                if len(r) <= ni:
                    continue
                name_cell = r[ni]
                name = re.sub(r"\s*\(\s*c\s*\)\s*$", "", txt(name_cell)).strip()
                if not name or name.lower().startswith(("own goal", "total")):
                    continue
                link = None
                for a in name_cell.find_all("a", href=True):
                    h = a["href"]
                    if "/wiki/" in h and "File:" not in h and a.get_text(strip=True) and a.get_text(strip=True) in name:
                        link = h.split("/wiki/")[-1].split("#")[0]
                        break
                groups = {}
                for i, g, k in cols:
                    if g == "Discipline" or i >= len(r):
                        continue
                    v = num(txt(r[i]))
                    groups.setdefault(g, {})[k] = v
                rec = {"season_id": sid, "source": "season_page", "source_url": url, "name": name, "wiki_title": link,
                       "position": txt(r[ni - 1]) if ni >= 1 else None, "groups": groups}
                if len(disc) >= 2 and disc[1] < len(r):
                    y_, r_ = num(txt(r[disc[0]])), num(txt(r[disc[1]]))
                    rec["yellow_cards"] = y_[0] if y_ else None
                    rec["red_cards"] = r_[0] if r_ else None
                out.append(rec)
            break
    return out


def player_pages():
    out = []
    for f in sorted(glob.glob(os.path.join(WIKI, "players", "*.html"))):
        title = os.path.basename(f)[:-5]
        soup = BeautifulSoup(open(f, encoding="utf-8").read(), "lxml")
        canon = soup.find("link", rel="canonical")
        url = canon["href"] if canon else None
        for t in soup.select("table.wikitable"):
            grid = expand(t)
            if len(grid) < 3:
                continue
            h1 = [txt(c) for c in grid[0]]
            h2 = [txt(c) for c in grid[1]]
            if h1[:2] != ["Club", "Season"]:
                continue
            cols = [(i, re.sub(r"\s*\[.*?\]", "", h1[i]).strip(), h2[i].lower()) for i in range(len(h2)) if h2[i] in ("Apps", "Goals")]
            for r in grid[2:]:
                if len(r) < 2:
                    continue
                club, season = txt(r[0]), txt(r[1])
                if not re.fullmatch(r"(Manchester United|Newton Heath( LYR)?)( F\.?C\.?)?", club):
                    continue   # excludes U21 / U23 / reserve and women's sides
                m = re.match(r"^(\d{4})[–-](\d{2,4})", season)
                if not m:
                    continue
                y = int(m.group(1))
                sid = f"{y}-{str(y + 1)[2:]}"
                groups = {}
                for i, g, k in cols:
                    if i < len(r):
                        groups.setdefault(g, {})[k] = num(txt(r[i]))
                out.append({"season_id": sid, "source": "player_page", "source_url": url, "name": None,
                            "wiki_title": title, "groups": groups})
            break
        # national team table
        for t in soup.select("table.wikitable"):
            grid = expand(t)
            if len(grid) < 2:
                continue
            h1 = [txt(c) for c in grid[0]]
            if h1[:2] != ["National team", "Year"] or "Apps" not in h1:
                continue
            ai, gi = h1.index("Apps"), h1.index("Goals") if "Goals" in h1 else None
            for r in grid[1:]:
                if len(r) < 2:
                    continue
                team, year = txt(r[0]), txt(r[1])
                if not re.fullmatch(r"\d{4}", year):
                    continue
                a = num(txt(r[ai])) if ai < len(r) else None
                g = num(txt(r[gi])) if gi is not None and gi < len(r) else None
                out.append({"source": "player_page_national", "source_url": url, "wiki_title": title,
                            "national_team": team, "year": int(year), "apps": a[0] if a else None, "goals": g[0] if g else None})
    return out


recs = season_pages() + player_pages()
with open(OUT, "w", encoding="utf-8") as fo:
    for r in recs:
        fo.write(json.dumps(r, ensure_ascii=False) + "\n")
print("records", len(recs))
