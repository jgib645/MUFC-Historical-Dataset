"""Build the sample-view HTML: first 10 rows of every published table."""
import csv, html, json, os, sys
MINE, P7, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
EXTRA = sys.argv[4:]   # more folders to look in (e.g. data_exchange/awards)
GROUPS = [
 ("Players", ["mufc_players.csv", "player_source_identities.csv", "international_careers.csv", "nations.csv"]),
 ("Player statistics", ["external_player_season_stats.csv", "mufc_competition_stats.csv", "mufc_seasonal_stats.csv", "mufc_seasonal_breakdown.csv", "mufc_match_appearances.csv", "mufc_squad_membership.csv"]),
 ("Honours and captaincy", ["mufc_honors.csv", "mufc_finals.csv", "mufc_seasonal_captaincy.csv", "mufc_historical_notes.csv"]),
 ("Competitions and seasons", ["competitions.csv", "mufc_competition_progress.csv", "mufc_seasons.csv"]),
 ("Club history", ["mufc_club_identities.csv", "mufc_club_events.csv", "mufc_club_event_players.csv", "grounds.csv", "ground_names.csv", "mufc_home_grounds.csv"]),
 ("Matches", ["mufc_matches.csv", "mufc_match_staff.csv", "teams.csv"]),
 ("Staff", ["mufc_staff.csv", "mufc_staff_tenures.csv", "staff_roles.csv"]),
 ("Ownership and finance", ["mufc_owners.csv", "mufc_ownership_stakes.csv", "mufc_finance_events.csv", "mufc_club_finances.csv"]),
 ("Awards", ["mufc_award_types.csv", "mufc_individual_awards.csv", "mufc_player_of_the_match.csv", "mufc_award_coverage.csv"]),
 ("Provenance", ["sources.csv"]),
]
def path(n):
    for d in (MINE, P7, *EXTRA):
        if os.path.exists(os.path.join(d, n)):
            return os.path.join(d, n)
tables = []
for g, names in GROUPS:
    for n in names:
        p = path(n)
        if not p:
            continue
        with open(p, encoding="utf-8") as f:
            r = list(csv.reader(f))
        rows = r[1:11]
        if n == "mufc_matches.csv":   # also show the matches added on 2026-12-05 (M06064 onward)
            rows = r[1:4] + [x for x in r[1:] if x[0] >= "M06064"]
        tables.append({"g": g, "n": n, "cols": r[0], "rows": rows, "total": len(r) - 1})
missing = [n for g, ns in GROUPS for n in ns if not path(n)]
json.dump({"tables": tables, "missing": missing}, open(OUT, "w"), ensure_ascii=False)
print(len(tables), "tables; missing:", missing)
