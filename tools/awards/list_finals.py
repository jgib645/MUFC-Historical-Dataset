import csv, sys, json
rows = [r for r in csv.DictReader(open(sys.argv[1])) if r['raw_round_name'].startswith('Final')]
out = []
for r in rows:
    y = r['match_date'][:4]; c = r['competition_code']
    if c == 'INTERCONTINENTAL_CUP' and y == '1968': pass
    cands = {
     'FA_CUP': [f'{y}_FA_Cup_final'],
     'LEAGUE_CUP': [f'{y}_Football_League_Cup_final', f'{y}_EFL_Cup_final', f'{y}_League_Cup_final'],
     'EUROPEAN_CUP': [f'{y}_European_Cup_final', f'{y}_UEFA_Champions_League_final'],
     'UEFA_CUP': [f'{y}_UEFA_Europa_League_final'],
     'CUP_WINNERS_CUP': [f"{y}_European_Cup_Winners'_Cup_final"],
     'UEFA_SUPER_CUP': [f'{y}_European_Super_Cup', f'{y}_UEFA_Super_Cup'],
     'INTERCONTINENTAL_CUP': [f'{y}_Intercontinental_Cup'],
     'CLUB_WORLD_CUP': [f'{y}_FIFA_Club_World_Cup_final'],
     'CHARITY_SHIELD': [f'{y}_FA_Charity_Shield', f'{y}_FA_Community_Shield'],
    }.get(c, [])
    out.append({'match_id': r['match_id'], 'date': r['match_date'], 'comp': c, 'round': r['raw_round_name'], 'opp': r['opponent_name'], 'titles': cands})
json.dump(out, open(sys.argv[2], 'w'), indent=0)
print(len(out))
