"""Scorer-list parsing, copied from tools/winning_goals/build.py (PR 6) so this tool runs on its own."""
import re, unicodedata

MIN_RE = re.compile(r"(\?\?|\d+)\s*'?\s*(?:\+\s*(\d+))?\s*'?")
FLAG_RE = re.compile(r"\((pen|o\.?g\.?)\)", re.I)


def norm(s):
    for a, b in (('æ', 'ae'), ('Æ', 'Ae'), ('ø', 'o'), ('Ø', 'O'), ('ß', 'ss'), ('-', ' ')):
        s = s.replace(a, b)
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode()
    s = re.sub(r'"[^"]*"', ' ', s)          # drop nicknames: Ron "Tudor" Davies
    s = re.sub(r"[^a-z ]", ' ', s.lower())
    return ' '.join(s.split())


def parse_scorers(text):
    """Return list of goals: dict(name, minute, added, pen, og, raw)."""
    goals, problems = [], []
    text = (text or '').strip().rstrip(',').strip()
    if not text:
        return goals, problems
    # split before a new name: comma, or a minute followed directly by a capitalised word
    text = re.sub(r"(\d'|\?\?'?)\s*\*{0,2}(?=[A-Z])", r"\1, ", text)
    name = None
    for piece in [p.strip() for p in text.split(',')]:
        if not piece:
            continue
        flags = {f.lower().replace('.', '') for f in FLAG_RE.findall(piece)}
        body = FLAG_RE.sub(' ', piece)
        m = re.match(r"^\s*\*{0,2}([^\d?]*?)\s*((?:\?\?|\d).*)?$", body)
        lead, rest = (m.group(1).strip(), m.group(2) or '') if m else ('', body)
        if lead:
            name = lead.strip(' *')
        if name is None:
            problems.append(f'no scorer name before "{piece}"')
            continue
        mins = MIN_RE.findall(rest)
        if not lead and goals and goals[-1]['name'] == name and goals[-1].get('placeholder'):
            goals.pop()   # "Johnny Berry, 5'": the minute belongs to the name before the comma
        placeholder = not mins
        if not mins:
            mins = [('??', '')]   # name listed without a minute
        # a "(pen) 49'" placed before the minute applies to that goal; "(pen)" after
        # the first of several minutes is ambiguous, so it goes to the first goal.
        for i, (mn, add) in enumerate(mins):
            goals.append(dict(
                name=name,
                minute=None if mn == '??' else int(mn),
                added=int(add) if add else 0,
                pen='pen' in flags and i == 0,
                og='og' in flags,
                raw=piece, placeholder=placeholder))
    return goals, problems


OWN_GOAL = 'own goal'

# Kicking order where MUFCInfo's list cannot settle whose kick ended the shootout.
# Wikipedia is a secondary source; it only fills this field, never the taker.
CLINCHER_WIKIPEDIA = {
    'M04176': ('opponent_failed_kick', 'https://en.wikipedia.org/wiki/1993_FA_Charity_Shield'),
    'M04753': ('opponent_failed_kick', 'https://en.wikipedia.org/wiki/2003_FA_Community_Shield'),
    'M04985': ('mufc_kick', 'https://en.wikipedia.org/wiki/2007_FA_Community_Shield'),
    'M05041': ('opponent_failed_kick', 'https://en.wikipedia.org/wiki/2008_UEFA_Champions_League_final'),
    'M05886': ('mufc_kick', 'https://en.wikipedia.org/wiki/2022%E2%80%9323_Manchester_United_F.C._season'),
}
