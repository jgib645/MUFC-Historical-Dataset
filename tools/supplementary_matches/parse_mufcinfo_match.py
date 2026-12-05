"""Parse cached MUFCInfo match_sql.php pages into the mufcinfo_matches.jsonl record format."""
import re, html, json, sys, os

def clean(x):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', x))).strip()

def parse(path, date):
    s = open(path, encoding='utf-8', errors='replace').read()
    s = re.sub(r'<script.*?</script>|<style.*?</style>', '', s, flags=re.S)
    title = clean(re.search(r'<title>(.*?)</title>', s, re.S).group(1))
    sb = s[s.find('scoreboard.jpg'):s.find('misc_match_information')]
    teams = re.findall(r'Team_Header_match_page">\s*<td[^>]*>(.*?)</td>\s*<td[^>]*>(.*?)</td>\s*</tr>\s*<tr>\s*<td class="articles_main_text" colspan="2">(.*?)</td>', sb, re.S)
    (t1, g1, sc1), (t2, g2, sc2) = [tuple(clean(v) for v in t) for t in teams[:2]]
    mi = s[s.find('misc_match_information'):]
    misc = clean(re.search(r'articles_main_text" align="left">\s*<td colspan="2">(.*?)</td>', mi, re.S).group(1))
    mgr = s[s.find('the_managers.jpg'):s.find('match_details.jpg') + 20000]
    mm = re.findall(r'href="/manupag/mufc_manager/([^"]+)">\s*([^<]+?)\s*</a>', mgr)
    om = re.findall(r'href="/manupag/opponent_manager/([^"]+)">\s*([^<]+?)\s*</a>', mgr)
    dedup = lambda xs: [list(x) for x in dict.fromkeys((html.unescape(n), slug) for slug, n in xs)]
    det = re.search(r'class="articles_main_text_centre" valign="top" align="center" rowspan="4">(.*?)</td>', s, re.S).group(1)
    details = [clean(x) for x in re.split(r'<br\s*/?>', det) if clean(x)]
    xi = s[s.find('starting_xi.jpg'):]
    xi = xi[:xi.find('match_shirt.jpg')] if 'match_shirt.jpg' in xi else xi
    lineup = []
    for row in re.findall(r'<tr align="center">(.*?)</tr>', xi, re.S):
        tds = re.findall(r'<td[^>]*>(.*?)</td>', row, re.S)
        if len(tds) < 9 or 'a-z_player_archive_pages' not in tds[2]:
            continue
        shirt = re.search(r'shirt_numbers/(\w+)\.jpg', tds[0])
        page = re.search(r'a-z_player_archive_pages/([^"]+)"', tds[2]).group(1)
        flag = re.search(r'flags/(\w+?)_flag', tds[5])
        sub = clean(tds[6])
        lineup.append(dict(shirt=shirt.group(1) if shirt else '', name=clean(tds[2]), player_page=page,
                           age=clean(tds[3]), red_card=True if re.search(r'<img', tds[4]) else '',
                           nation_flag=flag.group(1) if flag else '', sub_detail=sub,
                           goal_icons=len(re.findall(r'<img', tds[7])), goal_times=clean(tds[8]),
                           role='substitute' if sub.upper().startswith('ON') else 'starter'))
    return dict(source_match_date=date, source_url='https://www.mufcinfo.com/manupag/match_data/match_sql.php?my_match_date=' + date,
                page_title=title, team1=t1, team1_goals=g1, team2=t2, team2_goals=g2, team1_scorers=sc1, team2_scorers=sc2,
                misc_info=misc, mufc_managers=dedup(mm), opponent_managers=dedup(om), details=details, lineup=lineup)

if __name__ == '__main__':
    d, out = sys.argv[1], sys.argv[2]
    with open(out, 'w', encoding='utf-8') as f:
        for date in sys.argv[3:]:
            f.write(json.dumps(parse(os.path.join(d, f'p_{date}.html'), date), ensure_ascii=False) + '\n')
