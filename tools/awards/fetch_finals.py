import json, subprocess, os, time, urllib.parse, sys
F = json.load(open(sys.argv[1])); D = sys.argv[2]
UA = "MUFC-history-research/1.0 (dataset build)"
for f in F:
    for t in f['titles']:
        p = os.path.join(D, t.replace('/', '_') + '.html')
        if os.path.exists(p) and os.path.getsize(p) > 0: f['wiki'] = t; break
        u = "https://en.wikipedia.org/wiki/" + urllib.parse.quote(t, safe="()_,'")
        code = subprocess.run(["curl", "-sS", "-L", "-m", "40", "-A", UA, "-o", p, "-w", "%{http_code}", u], capture_output=True, text=True).stdout
        time.sleep(1)
        if code == "200": f['wiki'] = t; break
        os.remove(p)
    print(f['match_id'], f['date'], f['comp'], f.get('wiki'))
json.dump(F, open(sys.argv[1], 'w'), indent=0)
