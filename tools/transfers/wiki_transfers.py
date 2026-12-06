"""Read the Transfers tables (In, Out, Loan in, Loan out) of cached Wikipedia
"YYYY-YY Manchester United F.C. season" pages."""
import os, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "awards"))
from wikitables import tables  # noqa: E402

MONTHS = {m: i + 1 for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july",
                                          "august", "september", "october", "november", "december"])}


def wdate(t):
    t = re.sub(r"\[.*?\]", "", t or "").strip()
    m = re.search(r"(\d{1,2}) ([A-Za-z]+) (\d{4})", t)
    if m and m.group(2).lower() in MONTHS:
        return f"{m.group(3)}-{MONTHS[m.group(2).lower()]:02d}-{int(m.group(1)):02d}", "day"
    m = re.search(r"([A-Za-z]+) (\d{4})", t)
    if m and m.group(1).lower() in MONTHS:
        return f"{m.group(2)}-{MONTHS[m.group(1).lower()]:02d}", "month"
    m = re.search(r"\b(\d{4})\b", t)
    if m:
        return m.group(1), "year"
    return "", "unknown"


def wfee(t):
    """Return (fee_gbp, fee_status, add_ons_gbp, note)."""
    raw = re.sub(r"\[.*?\]", "", t or "").strip()
    low = raw.lower()
    if not raw or raw in ("—", "–", "-", "N/A"):
        return "", "not_recorded", "", ""
    if "free" in low or "released" in low or "end of contract" in low or "contract expired" in low:
        return "0", "free", "", "" if low in ("free", "free transfer") else raw
    if "undisclosed" in low:
        return "", "undisclosed", "", ""
    if "€" in raw or "$" in raw and "£" not in raw:
        return "", "reported_non_gbp", "", raw
    nums = re.findall(r"£\s?([\d,]*\.?\d+)\s?(m|million|k|bn)?", raw, re.I)
    vals = []
    for n, u in nums:
        v = float(n.replace(",", ""))
        u = (u or "").lower()
        v *= {"m": 1e6, "million": 1e6, "k": 1e3, "bn": 1e9}.get(u, 1)
        vals.append(int(round(v)))
    if not vals:
        return "", "not_recorded", "", raw
    addon = ""
    if len(vals) > 1 and re.search(r"add|rising|plus|\+", low):
        addon = str(vals[1])
    note = "" if re.fullmatch(r"£\s?[\d,.]+\s?(m|million|k)?", raw, re.I) else raw
    return str(vals[0]), "reported", addon, note


def section_kind(t):
    lab = " ".join([t["near"]] + t["chain"]).lower()
    near = t["near"].lower()
    for k, pat in (("loan_out", r"loan(s|ed)? out|out on loan|loaned out"), ("loan_in", r"loan(s|ed)? in|on loan in"),
                   ("in", r"^(transfers? )?in\b|arrivals|incoming"), ("out", r"^(transfers? )?out\b|departures|outgoing")):
        if re.search(pat, near):
            return k
    if "transfer" not in lab:
        return None
    h = [x.lower() for x in t["header"]]
    if any(x.startswith("from") for x in h) and not any("date to" in x or "until" in x or "end" in x for x in h):
        return "in"
    if any(x.startswith("to") for x in h) and not any("date to" in x or "until" in x or "end" in x for x in h):
        return "out"
    return None


def season_rows(path, url):
    out = []
    for t in tables(path):
        kind = section_kind(t)
        if not kind:
            continue
        h = [x.lower() for x in t["header"]]
        if not h or not any("name" in x or "player" in x for x in h):
            continue

        def col(*names):
            for i, x in enumerate(h):
                if any(x == n or x.startswith(n) for n in names):
                    return i
            return None
        ci_name = col("name", "player")
        ci_date = col("date", "date from", "start")
        ci_to = col("date to", "end date", "until", "end")
        if ci_to is not None and ci_to == ci_date:
            ci_date = col("date from", "start date", "date")
        ci_club = col("from", "to", "club", "loaned to", "loaned from")
        if ci_club in (ci_date, ci_to):
            ci_club = next((i for i, x in enumerate(h) if x in ("from", "to", "club", "team")), None)
        ci_fee = col("fee", "transfer fee")
        for texts, links in t["rows"]:
            def g(i):
                return texts[i] if i is not None and i < len(texts) else ""
            name = re.sub(r"\[.*?\]", "", g(ci_name)).strip()
            if not name or name.lower() in ("name", "player"):
                continue
            plink = links[ci_name][-1] if ci_name is not None and ci_name < len(links) and links[ci_name] else ""
            clink = links[ci_club][-1] if ci_club is not None and ci_club < len(links) and links[ci_club] else ""
            d, p = wdate(g(ci_date))
            d2, p2 = wdate(g(ci_to)) if ci_to is not None else ("", "unknown")
            out.append(dict(kind=kind, name=name, player_link=plink, club=re.sub(r"\[.*?\]", "", g(ci_club)).strip(),
                            club_link=clink, date=d, precision=p, end_date=d2, end_precision=p2, fee_text=g(ci_fee),
                            url=url))
    return out
