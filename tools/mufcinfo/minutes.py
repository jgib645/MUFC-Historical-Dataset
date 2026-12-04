"""Minutes played per line-up entry (rule MINUTES_FROM_LINEUP_v1).

Starter: 0 -> minute substituted off, else full match length.
Substitute: minute on -> minute off, else full match length.
Match length: 120 when the match went to extra time (decided_by extra_time / penalty_shootout,
or a goal minute above 90 that is not stoppage time); otherwise 90. In cup matches whose
decided_by is unknown the length may have been 120, so minutes are a lower bound there.
Sent-off players, and substitutions without a minute, give unknown minutes.
"""
import difflib
import re
import unicodedata

LEAGUE = {"FIRST_DIV", "SECOND_DIV", "PREMIER_LEAGUE"}


TRANS = str.maketrans({"ø": "o", "Ø": "O", "æ": "ae", "Æ": "AE", "ß": "ss", "đ": "d", "Đ": "D", "ł": "l", "Ł": "L", "ı": "i"})


def norm(s):
    s = (s or "").translate(TRANS)
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z ]+", " ", s).split()


def keys(name):
    """'Aston, John Jnr' -> {'aston', 'john aston jnr', 'john aston', ...}"""
    if "," in (name or ""):
        sur, first = name.split(",", 1)
    else:
        parts = (name or "").rsplit(" ", 1)
        first, sur = (parts[0], parts[1]) if len(parts) == 2 else ("", name or "")
    s, f = " ".join(norm(sur)), " ".join(norm(first))
    out = {s, (f + " " + s).strip()}
    fw = f.split()
    if fw:
        out.add(fw[0] + " " + s)
        out.add(" ".join(fw[:1] + [s] + fw[1:]))
        out.add(f[:1] + " " + s)
    return out


def match_length(mr, lineup):
    if mr["decided_by"] == "extra_time" or (mr["decided_by"] == "penalty_shootout" and mr["competition_code"] != "CHARITY_SHIELD"):
        return 120, "exact"
    for e in lineup:
        for t in re.findall(r"(\d+)(\+\d+)?'", e.get("goal_times") or ""):
            if int(t[0]) > 90 and not t[1]:
                return 120, "exact"
    if mr["competition_code"] in LEAGUE or mr["decided_by"] == "not_applicable":
        return 90, "exact"
    return 90, "at_least"


def minutes_for_match(mr, lineup, report):
    """Return list parallel to lineup of (minutes or None, precision or None)."""
    L, prec = match_length(mr, lineup)
    off = {}  # index -> minute or None
    on = {}
    for i, e in enumerate(lineup):
        if e["role"] != "substitute":
            continue
        m = re.match(r"ON for (.+?)(?:\s+(\d+)(?:\+\d+)?')?\s*$", (e.get("sub_detail") or "").strip())
        if not m:
            on[i] = None
            continue
        minute = int(m.group(2)) if m.group(2) else None
        on[i] = minute
        target = " ".join(norm(m.group(1)))
        cands = [j for j, x in enumerate(lineup) if j != i and target in keys(x.get("name"))]
        if len(cands) != 1:
            # fall back: 'Aston' / 'Gibson, C.' -> first word of surname, then initial
            raw = m.group(1)
            sur_t = (norm(raw.split(",")[0]) or [""])[0] if "," in raw else (target.split() or [""])[-1]
            init = (norm(raw.split(",", 1)[1]) or [""])[0][:1] if "," in raw else ""
            def sur_first(x):
                return (norm((x.get("name") or "").split(",")[0]) or [""])[0]
            def first_init(x):
                n = x.get("name") or ""
                return (norm(n.split(",", 1)[1]) or [""])[0][:1] if "," in n else ""
            cands = [j for j, x in enumerate(lineup) if j != i and sur_t and (sur_t == sur_first(x) or sur_t in norm((x.get("name") or "").split(",")[0]))]
            if len(cands) > 1 and init:
                cands = [j for j in cands if first_init(lineup[j]) == init]
            if not cands and target:   # known by first name (e.g. 'Rafael', 'Fabio')
                fc = [j for j, x in enumerate(lineup) if j != i and "," in (x.get("name") or "") and " ".join(norm(x["name"].split(",", 1)[1])) == target]
                if not fc and len(target) >= 4:   # 'Fred' for 'Rodrigues, Fredico'
                    fc = [j for j, x in enumerate(lineup) if j != i and "," in (x.get("name") or "") and (norm(x["name"].split(",", 1)[1]) or [""])[0].startswith(target)]
                if len(fc) == 1:
                    cands = fc
            if not cands and sur_t:   # source typos such as 'Cryuff', 'Daventport'
                full_t = " ".join(norm(raw.split(",")[0]))
                def full_sur(x):
                    return " ".join(norm((x.get("name") or "").split(",")[0]))
                scored = [(max(difflib.SequenceMatcher(None, sur_t, sur_first(x)).ratio(),
                               difflib.SequenceMatcher(None, full_t, full_sur(x)).ratio()), j) for j, x in enumerate(lineup) if j != i]
                good = [j for r, j in scored if r >= 0.8]
                if len(good) == 1:
                    cands = good
                    report["minutes_sub_target_fuzzy"].append(f"{mr['match_date']}: '{raw}' -> {lineup[good[0]].get('name')}")
        if len(cands) == 1:
            off[cands[0]] = minute
        else:
            report["minutes_sub_target_unmatched"].append(f"{mr['match_date']}: '{e.get('sub_detail')}' ({len(cands)} candidates)")
            for j, x in enumerate(lineup):
                off.setdefault(("?", j), None)
    unmatched = any(isinstance(k, tuple) for k in off)
    out = []
    for i, e in enumerate(lineup):
        if e.get("red_card"):
            out.append((None, None))
            continue
        start = 0 if e["role"] != "substitute" else on.get(i)
        if e["role"] == "substitute" and start is None:
            out.append((None, None))
            continue
        if i in off:
            end = off[i]
            if end is None:
                out.append((None, None))
                continue
        else:
            if unmatched:   # someone left the pitch and we could not tell who
                out.append((None, None))
                continue
            end = L
        out.append((max(end - start, 0), prec if i not in off else "exact"))
    return out
