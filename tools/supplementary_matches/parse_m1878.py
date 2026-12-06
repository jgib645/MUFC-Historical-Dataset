"""Parse cached mufc1878.com match_result pages into simple JSON records."""
import re, html, json, sys, glob, os
def text(path):
    t = open(path, encoding='utf-8', errors='replace').read()
    t = re.sub(r'<script.*?</script>|<style.*?</style>', '', t, flags=re.S)
    s = html.unescape(re.sub(r'<[^>]+>', '\n', t))
    return [x.strip() for x in s.split('\n') if x.strip()]
out = []
for p in sorted(glob.glob(os.path.join(sys.argv[1], 'm_*.html'))):
    L = text(p)
    date = re.search(r'm_(\d{4}-\d\d-\d\d)', p).group(1)
    i = L.index('Media') + 1
    title = L[i]; comp, dtxt = L[i+1].split(' · ', 1)
    home, score, away = L[i+2], L[i+3], L[i+4]
    j = i + 5; scorers = {}; cur = None
    while L[j] not in ('Stadium',) and not L[j+1:j+2] == ['Stadium']:
        if L[j].endswith(' scorers'): cur = L[j][:-8]; scorers[cur] = []
        else:
            if re.match(r"^\d+'|^\d+\+\d+'|^\(", L[j]) and scorers.get(cur): scorers[cur][-1][1].append(L[j])
            else: scorers[cur].append([L[j], []])
        j += 1
    rec = dict(date=date, title=title, competition=comp, date_text=dtxt, home=home, score=score, away=away, scorers=scorers)
    k = j
    while k < len(L) and L[k] != 'MUFC':
        if L[k] in ('Stadium', 'Manager', 'Result', 'Round', 'Attendance', 'Referee'): rec[L[k].lower()] = L[k-1]
        k += 1
    rec['extra_labels'] = [L[x] for x in range(j, k) if L[x] not in ('Stadium', 'Manager', 'Result')][:60]
    lu = []
    if 'Man United line-up' in L or any(x.endswith(' line-up') for x in L):
        s = next(x for x in range(len(L)) if L[x].endswith(' line-up')) + 1
        e = L.index('MUFC', s)
        shirt = None
        for x in L[s:e]:
            if re.fullmatch(r'\d+', x): shirt = x; continue
            if (' · ' in x or x.startswith('·')) and lu: lu[-1]['pos'] = x; continue
            if x.startswith('No line-up'): break
            lu.append(dict(name=x, shirt=shirt)); shirt = None
    rec['lineup'] = lu
    rec['no_lineup'] = any(x.startswith('No line-up') for x in L)
    out.append(rec)
json.dump(out, open(sys.argv[2], 'w'), indent=1, ensure_ascii=False)
