"""Read loans and wartime guest spells away from United from the "Senior career" rows of
cached Wikipedia player infoboxes. A row starting with an arrow belongs to the club row above it;
only arrows under Manchester United or Newton Heath are kept."""
import re
from bs4 import BeautifulSoup

PARENT_RE = re.compile(r"Manchester United|Newton Heath", re.I)


def infobox_spells(path):
    soup = BeautifulSoup(open(path, encoding="utf-8").read(), "lxml")
    box = soup.select_one("table.infobox")
    if not box or "Manchester United" not in box.get_text():
        return []
    out, sec, parent = [], False, ""
    for tr in box.find_all("tr"):
        th = tr.find("th")
        t = re.sub(r"\[.*?\]", "", tr.get_text(" ", strip=True))
        if th and "Senior career" in th.get_text():
            sec = True
            continue
        if th and re.search(r"International career|Managerial career|Teams managed|Medal record", th.get_text()):
            sec = False
        if not sec:
            continue
        cells = tr.find_all(["th", "td"])
        if len(cells) < 2:
            continue
        years = re.sub(r"\s+", "", cells[0].get_text(" ", strip=True))
        club_txt = cells[1].get_text(" ", strip=True)
        if "→" not in club_txt:
            parent = club_txt
            continue
        if not PARENT_RE.search(parent):
            continue
        m = re.match(r"→\s*(.+?)\s*\((loan|guest|wartime|wartime guest)\)", club_txt)
        if not m:
            continue
        ys = re.findall(r"\d{4}", years)
        out.append(dict(club=m.group(1).strip(), kind=m.group(2), start_year=ys[0] if ys else "",
                        end_year=ys[-1] if ys else "", raw=f"{years} {club_txt}".strip()))
    return out
