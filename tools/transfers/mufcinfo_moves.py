"""Turn MUFCInfo "Signing Info" and "Farewell" text into player movement rows.

MUFCInfo writes these as free text, for example
  "Transferred from: Leeds United, 27/11/1992, £1.2m"
  "Signed Trainee: 08/1961. Signed Professional: 22/05/1963"
  "1st Farewell: Transferred to Juventus, 03/07/2012, £1.5m. 2nd Farewell: ..."
The parser splits the text into spells, then each spell into movements. Anything it cannot
read cleanly keeps its raw text and gets needs_review = true.
"""
import re

DATE_RE = r"(\d{1,2}/\d{1,2}/\d{4}|\d{1,2}/\d{4}|\d{1,2},\d{4}|(?<![\d£,.])\d{4}(?!\d|,\d{3}))"
UNKNOWN_DATE_RE = r"(\?\?/\?\?\?\?|\?\?|\?)"


def parse_date(t):
    """Return (iso_date_or_partial, precision)."""
    if not t:
        return "", "unknown"
    t = t.strip().replace(",", "/")
    m = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", t)
    if m:
        d, mo, y = int(m.group(1)), int(m.group(2)), m.group(3)
        if 1 <= mo <= 12 and 1 <= d <= 31:
            return f"{y}-{mo:02d}-{d:02d}", "day"
    m = re.fullmatch(r"(\d{1,2})/(\d{4})", t)
    if m and 1 <= int(m.group(1)) <= 12:
        return f"{m.group(2)}-{int(m.group(1)):02d}", "month"
    m = re.fullmatch(r"\d{4}", t)
    if m:
        return t, "year"
    return "", "unknown"


def money(t):
    """'£1.2m' -> 1200000, '£1,250' -> 1250, '93.2m' -> 93200000, '£175.00' -> 175."""
    t = t.replace("£", "").replace(" ", "").lower()
    t = re.sub(r"^(\d),(\d)(m|million)$", r"\1.\2\3", t)  # "£3,5m" = £3.5m
    m = re.fullmatch(r"([\d,]*\.?\d+)(m|million|k)?", t)
    if not m:
        return None
    v = float(m.group(1).replace(",", ""))
    if m.group(2) in ("m", "million"):
        v *= 1_000_000
    elif m.group(2) == "k":
        v *= 1_000
    return int(round(v))


AMOUNT = r"\d[\d,]*\s?pounds|£?\s?[\d,]*\.?\d+\s?(?:m|million|k)?(?![\w/])"


def parse_fee(rest):
    """Parse the fee part of a transfer.

    Returns dict(fee_gbp, fee_status, add_ons_gbp, fee_note, clean) where clean is False
    when text was left over that the parser did not understand.
    """
    out = {"fee_gbp": "", "fee_status": "not_recorded", "add_ons_gbp": "", "fee_note": "", "clean": True}
    r = (rest or "").strip().strip(",.").strip()
    if not r:
        return out
    low = r.lower()
    note = []
    if "swap" in low or "exchange" in low or "including" in low or re.search(r"\bwith [A-Z]", r) or "combined" in low:
        note.append(r)
    if re.fullmatch(r"£?\s*\?*m?", r) or r == "£":
        out["fee_status"] = "not_recorded"
        return out
    if re.search(r"\bfree\b", low):
        out["fee_status"], out["fee_gbp"] = "free", "0"
        return out
    if "undis" in low:
        out["fee_status"] = "undisclosed"
        return out
    if re.search(r"(?:\+|&|inc|plus)\s*add[ -]?ons\s*$", r, re.I):
        note.append("add-ons, amount not stated")
        r = re.sub(r"\s*(?:\+|&|inc|plus)\s*add[ -]?ons\s*$", "", r, flags=re.I)
    m_players = re.search(r"&\s*([A-Z][a-z]+ [A-Z][a-z]+)\s*$", r)
    if m_players:
        note.append("deal included " + m_players.group(1))
        r = r[:m_players.start()].strip()
    if re.search(r"\(joint deal\)", r):
        note.append("joint deal")
        r = r.replace("(joint deal)", "").strip()
    r = re.sub(r"^Initially\s+", "", r)
    # add-ons: "+ £5m add ons", "+ rising to £18m", "+ £300,000 based on appearances", "+ £100,000 compensation"
    addon = re.search(r"(?:\+|&|plus)\s*(?:rising to\s*)?(" + AMOUNT + r")\s*(.*)$", r)
    base_txt = r
    if addon:
        base_txt = r[:addon.start()].strip().rstrip(",")
        extra = addon.group(2).lower()
        val = money(addon.group(1))
        if "rising" in r[addon.start():addon.end()].lower() and val is not None:
            note.append(f"rising to £{val:,}")
        elif "compensation" in extra:
            note.append(r)
        elif val is not None and re.search(r"add|appearance|success", extra) or (val is not None and not extra):
            out["add_ons_gbp"] = str(val)
            if extra and not re.fullmatch(r"(in )?add[ -]?ons?", extra.strip()):
                note.append("add-ons: " + extra.strip())
        else:
            note.append(r[addon.start():])
            out["clean"] = False
    m = re.match(r"(?:combined fee of\s*)?(" + AMOUNT + r")", base_txt.strip(), re.I)
    if m:
        txt = m.group(1)
        v = money(txt.replace("pounds", ""))
        if v is not None:
            out["fee_gbp"], out["fee_status"] = str(v), "reported"
        leftover = base_txt.strip()[m.end():].strip(" ,.")
        if leftover and not note:
            note.append(leftover)
            out["clean"] = False
    elif base_txt.strip() in ("", "£"):
        pass
    else:
        if not note:
            out["clean"] = False
        note.append(base_txt)
    if "swap" in low or "exchange" in low:
        if out["fee_status"] == "not_recorded":
            out["fee_status"] = "swap"
    if re.search(r"k$", r.replace(" ", "")) and "," in r:  # e.g. "16,000k" means £16,000
        out["fee_gbp"] = str(money(r.replace("k", "")))
        out["fee_note"] = "printed as " + r
        out["clean"] = False
        return out
    out["fee_note"] = "; ".join(dict.fromkeys(n for n in note if n))
    return out


SPELL_SPLIT = re.compile(r"(?:^|[.,]?\s*)(?:1st [Ss]pell:?|(?:2nd|3rd) [Ss]pell,?:?)\s*", re.I)
FAREWELL_SPLIT = re.compile(r"(?:^|[.,]?\s*)(?:-\s*2nd [Ss]pell:|1st [Ff]arewell:?|2nd [Ff]arewell:?|[Ff]inal [Ff]arewe(?:ll)?:?|1st spell:|2nd spell:)\s*")


def split_spells(text, splitter):
    parts = [p.strip(" ,.") for p in splitter.split(text or "")]
    return [p for p in parts if p]


def parse_signing_segment(seg):
    """Return a list of movement dicts for one arrival spell."""
    moves = []
    s = seg.strip()
    # academy route
    tr = re.search(r"Signed Trainee\s*:?\s*([^.,]*?)(?=[.,]|$)", s, re.I)
    pr = re.search(r"Signed Professional\s*:?\s*([^.,]*?)(?=[.,]|$)", s, re.I)
    if tr or pr:
        if tr:
            d, p = parse_date(tr.group(1).strip())
            moves.append(dict(direction="in", movement_type="academy_trainee", club="", date=d, precision=p,
                              fee={"fee_gbp": "", "fee_status": "not_applicable", "add_ons_gbp": "", "fee_note": "", "clean": True},
                              raw=tr.group(0)))
        if pr:
            d, p = parse_date(pr.group(1).strip())
            moves.append(dict(direction="contract", movement_type="signed_professional", club="", date=d, precision=p,
                              fee={"fee_gbp": "", "fee_status": "not_applicable", "add_ons_gbp": "", "fee_note": "", "clean": True},
                              raw=pr.group(0)))
        rest = s
        for m in (tr, pr):
            if m:
                rest = rest.replace(m.group(0), "")
        rest = rest.strip(" .,")
        if rest:
            sub = parse_signing_segment(rest) if re.search(r"[Tt]ransferred|[Ll]oaned|[Rr]e-?signed", rest) else []
            if sub:
                moves.extend(sub)
            else:
                moves[-1]["extra"] = rest
        return moves
    m = re.search(r"Re-?signed(?: from retirement)?\s*,?\s*" + DATE_RE + r"?\s*,?\s*(.*)$", s, re.I)
    if m and not re.search(r"[Tt]ransferred from|Loaned", s):
        d, p = parse_date(m.group(1))
        mt = "returned_from_retirement" if "retirement" in s.lower() else "re_signed"
        moves.append(dict(direction="in", movement_type=mt, club="", date=d, precision=p, fee=parse_fee(m.group(2)), raw=s))
        return moves
    m = re.search(r"Loaned\s+[Ff]rom\s*:?\s*([^,]+?),\s*" + DATE_RE + r"?\s*,?\s*(.*)$", s)
    if m:
        d, p = parse_date(m.group(2))
        rest = m.group(3)
        mv = dict(direction="in", movement_type="loan_in", club=m.group(1).strip(), date=d, precision=p,
                  fee=parse_fee(rest) if rest and "Transferred" not in rest else
                  {"fee_gbp": "", "fee_status": "not_recorded", "add_ons_gbp": "", "fee_note": "", "clean": True}, raw=s)
        if mv["fee"]["fee_status"] == "not_recorded" and not rest:
            mv["fee"]["fee_status"] = "not_recorded"
        moves.append(mv)
        if rest and "Transferred" in rest:
            t = re.search(r"Transferred from\s*:?\s*([^,]+?)\s*,?\s*" + DATE_RE, rest)
            if t:
                d2, p2 = parse_date(t.group(2))
                moves.append(dict(direction="in", movement_type="loan_made_permanent", club=t.group(1).strip(), date=d2,
                                  precision=p2, fee={"fee_gbp": "", "fee_status": "not_recorded", "add_ons_gbp": "",
                                                     "fee_note": "", "clean": True}, raw=rest))
        return moves
    m = re.search(r"[Tt]ransferred from\s*:?\s*(.*)$", s)
    if m:
        body = m.group(1)
        if body.lower().startswith("non contract player"):
            dm = re.search(DATE_RE, body)
            d, p = parse_date(dm.group(1) if dm else "")
            moves.append(dict(direction="in", movement_type="non_contract", club="", date=d, precision=p,
                              fee={"fee_gbp": "", "fee_status": "not_applicable", "add_ons_gbp": "", "fee_note": "", "clean": True}, raw=s))
            return moves
        dm = re.search(r",?\s*" + DATE_RE, body)
        if dm:
            club = body[:dm.start()].strip(" ,")
            d, p = parse_date(dm.group(1))
            rest = body[dm.end():]
        else:
            # "Transferred from X, £..." with no date
            parts = body.split(",", 1)
            club, d, p = parts[0].strip(), "", "unknown"
            rest = parts[1] if len(parts) > 1 else ""
        if re.fullmatch(r"\?*", club):
            club = ""
        fee = parse_fee(rest)
        if "suspension" in rest.lower():
            fee.update(fee_status="not_recorded", fee_note=rest.strip(" ,"), clean=True)
        if "trail" in rest.lower():
            fee.update(fee_note="trial", clean=True)
        mt = "free_transfer" if fee["fee_status"] == "free" else "permanent_transfer"
        moves.append(dict(direction="in", movement_type=mt, club=club, date=d, precision=p, fee=fee, raw=s))
        return moves
    # "?, 09/1919, £" or "West Ham United, 03/1906, £" — arrival without the word "Transferred"
    dm = re.search(DATE_RE, s)
    if dm:
        d, p = parse_date(dm.group(1))
        club = s[:dm.start()].strip(" ,?")
        moves.append(dict(direction="in", movement_type="permanent_transfer" if club else "unknown", club=club, date=d,
                          precision=p, fee=parse_fee(s[dm.end():]), raw=s, extra="no verb in source text"))
        return moves
    return []


def parse_farewell_segment(seg):
    s = seg.strip()
    s = re.sub(r"^iled\s+", "", s)  # MUFCInfo typo on one page
    low = s.lower()
    nofee = {"fee_gbp": "", "fee_status": "not_applicable", "add_ons_gbp": "", "fee_note": "", "clean": True}

    def dated(mt, note="", club=""):
        dm = re.search(DATE_RE, s)
        d, p = parse_date(dm.group(1) if dm else "")
        f = dict(nofee)
        f["fee_note"] = note
        return [dict(direction="out", movement_type=mt, club=club, date=d, precision=p, fee=f, raw=s)]

    m = re.search(r"End of loan from\s*:?\s*(?:Returned to\s*)?([^,]+?)\s*,\s*" + DATE_RE, s, re.I)
    if m:
        d, p = parse_date(m.group(2))
        return [dict(direction="out", movement_type="loan_in_ended", club=m.group(1).strip(), date=d, precision=p, fee=nofee, raw=s)]
    m = re.search(r"Returned to\s+([^,(]+?)\s*(\([^)]*\))?\s*,\s*" + DATE_RE, s)
    if m:
        d, p = parse_date(m.group(3))
        f = dict(nofee)
        f["fee_note"] = (m.group(2) or "").strip("() ")
        return [dict(direction="out", movement_type="released", club=m.group(1).strip(), date=d, precision=p, fee=f, raw=s)]
    m = re.search(r"Tr\w*sferred to\s*:?\s*(.*)$", s, re.I)
    if m:
        body = m.group(1)
        dm = re.search(r",?\s*" + DATE_RE, body)
        if dm:
            club = body[:dm.start()].strip(" ,")
            d, p = parse_date(dm.group(1))
            rest = body[dm.end():]
        else:
            parts = body.split(",", 1)
            club, d, p = parts[0].strip(), "", "unknown"
            rest = parts[1] if len(parts) > 1 else ""
        club = club.strip(" ,?")
        fee = parse_fee(rest)
        mt = "free_transfer" if fee["fee_status"] == "free" else "permanent_transfer"
        return [dict(direction="out", movement_type=mt, club=club, date=d, precision=p, fee=fee, raw=s)]
    if "died" in low or "killed" in low:
        return dated("died", note=s)
    if "retired" in low:
        return dated("retired", note=s)
    if "released" in low:
        return dated("released", note=s if "injury" in low else "")
    if "contract expired" in low:
        return dated("contract_expired")
    if "contract cancelled" in low:
        return dated("contract_cancelled", note="by mutual consent" if "mutual" in low else "")
    if "suspended" in low:
        return dated("suspended", note=s)
    if "army" in low or "joined raf" in low:
        return dated("joined_armed_forces")
    if "trail ended" in low or "trial ended" in low:
        return dated("released", note="trial ended")
    return []
