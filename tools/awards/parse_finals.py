import json, sys, re, os, urllib.parse
from bs4 import BeautifulSoup
F = json.load(open(sys.argv[1])); D = sys.argv[2]
for f in F:
    s = BeautifulSoup(open(os.path.join(D, f['wiki'].replace('/', '_') + '.html'), encoding='utf-8'), 'lxml')
    found = []
    for ib in s.select('table.infobox'):
        for tr in ib.find_all('tr'):
            th = tr.find('th'); td = tr.find('td')
            if th and td and re.search(r'(Man|Player) of the (Match|match)', th.get_text()):
                for sup in td.find_all('sup'): sup.decompose()
                links = [urllib.parse.unquote(re.sub(r'^.*?/wiki/', '', a['href'])) for a in td.find_all('a', href=True) if '/wiki/' in a['href'] and not re.search('/wiki/(File|Help):', a['href'])]
                found.append({'label': th.get_text(' ', strip=True), 'text': td.get_text(' ', strip=True), 'links': links})
    f['motm'] = found
    print(f['match_id'], f['date'], f['comp'], f['round'][:12], '|', found)
json.dump(F, open(sys.argv[1], 'w'), indent=0)
