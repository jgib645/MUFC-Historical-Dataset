"""Read every wikitable of a cached Wikipedia page into rows (rowspan/colspan expanded)."""
import re, urllib.parse
from bs4 import BeautifulSoup

def link_title(a):
    h = re.sub(r"^https://en\.wikipedia\.org", "", a.get("href", ""))
    if not h.startswith("/wiki/"):
        return None
    t = urllib.parse.unquote(h[6:].split("#")[0])
    if re.match(r"(File|Help|Template|Category|Wikipedia|Special|Portal):", t):
        return None
    return t

def _expand(tbl):
    grid, spans = [], {}
    for tr in tbl.find_all("tr"):
        if tr.find_parent("table") is not tbl:
            continue
        row, col, ci = [], 0, 0
        cells = tr.find_all(["td", "th"], recursive=False)
        while ci < len(cells) or col in spans:
            if col in spans:
                cell, left = spans[col]
                row.append(cell)
                if left == 1: del spans[col]
                else: spans[col] = (cell, left - 1)
                col += 1
                continue
            c = cells[ci]; ci += 1
            rs = int(re.sub(r"\D", "", c.get("rowspan", "1")) or 1)
            cs = int(re.sub(r"\D", "", c.get("colspan", "1")) or 1)
            for _ in range(min(cs, 30)):
                row.append(c)
                if rs > 1: spans[col] = (c, rs - 1)
                col += 1
        grid.append(row)
    return grid

def _txt(c):
    for s in c.find_all(["sup", "style"]):
        s.decompose()
    return re.sub(r"\s+", " ", c.get_text(" ", strip=True)).strip()

def tables(path):
    """Yield dicts: index, chain (h2,h3,h4 headings before the table), header, rows (list of (texts, links))."""
    soup = BeautifulSoup(open(path, encoding="utf-8"), "lxml")
    body = soup.select_one("#mw-content-text") or soup
    for ti, tbl in enumerate(body.select("table.wikitable")):
        chain = []
        for lvl in ("h2", "h3", "h4"):
            h = tbl.find_previous(lvl)
            chain.append(h.get_text(" ", strip=True) if h else "")
        near = tbl.find_previous(["h2", "h3", "h4"])
        grid = _expand(tbl)
        header, rows = None, []
        for row in grid:
            if not row:
                continue
            if header is None and all(c.name == "th" for c in row):
                header = [_txt(c) for c in row]
                continue
            rows.append(([_txt(c) for c in row], [[t for t in (link_title(a) for a in c.find_all("a")) if t] for c in row]))
        yield {"index": ti, "chain": chain, "near": near.get_text(" ", strip=True) if near else "", "header": header or [], "rows": rows}
