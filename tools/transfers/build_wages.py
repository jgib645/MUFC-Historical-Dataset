"""Build mufc_player_wages.csv (dataset 39) from tools/transfers/wikipedia_wages.csv.

The rows were read by hand from Wikipedia player articles: every sentence giving a weekly wage was
scanned and only wages paid by Manchester United were kept, with the sentence quoted.
Usage: python3 -I tools/transfers/build_wages.py PUBLISHED_DIR
"""
import csv, os, sys, urllib.parse

PUB = sys.argv[1]
HERE = os.path.dirname(os.path.abspath(__file__))
COLS = ["wage_record_id", "canonical_player_id", "player_name", "wage_gbp_per_week", "wage_context", "amount_status",
        "effective_date", "effective_date_precision", "season_id", "source", "source_url", "source_quote"]
players = {r["canonical_player_id"]: r for r in csv.DictReader(open(os.path.join(PUB, "mufc_players.csv")))}


def season_of(d):
    if not d:
        return ""
    y = int(d[:4]); m = int(d[5:7]) if len(d) >= 7 else 7
    s = y if m >= 7 else y - 1
    return f"{s}-{str(s + 1)[-2:]}"


rows = []
for r in csv.DictReader(open(os.path.join(HERE, "wikipedia_wages.csv"))):
    rows.append(dict(canonical_player_id=r["canonical_player_id"], player_name=players[r["canonical_player_id"]]["display_name"],
                     wage_gbp_per_week=r["wage_gbp_per_week"], wage_context=r["wage_context"], amount_status=r["amount_status"],
                     effective_date=r["effective_date"], effective_date_precision=r["effective_date_precision"],
                     season_id=season_of(r["effective_date"]), source="wikipedia",
                     source_url="https://en.wikipedia.org/wiki/" + urllib.parse.quote(r["source_title"]),
                     source_quote=r["source_quote"]))
rows.sort(key=lambda r: (r["effective_date"] or "0000", r["canonical_player_id"]))
for i, r in enumerate(rows, 1):
    r["wage_record_id"] = f"WG{i:04d}"
with open(os.path.join(PUB, "mufc_player_wages.csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, COLS, lineterminator="\n")
    w.writeheader(); w.writerows(rows)
print(len(rows), "wage rows")
