"""Set the academy fields of mufc_players.csv from MUFCInfo's signing records (owner ruling 2026-12-06:
"update academy signings based on MUFCInfo, as they are an authority resource").

Run after tools/mufcinfo/build.py and tools/transfers/build.py:
  python3 -I tools/transfers/apply_academy_flags.py data/published

- A player whose MUFCInfo "Signing Info" has "Signed Trainee" or "Signed Professional" (and no earlier transfer in)
  is an academy graduate: mufc_academy_graduate = true, academy_start_date = the trainee signing date.
- Players already flagged from the owner's Academy_Grads sheet whom MUFCInfo records as a youth transfer from another
  club (e.g. Pogba from Le Havre, Garnacho from Atletico Madrid) stay flagged: MUFCInfo does not say they were not
  academy players, only that they arrived by transfer. Their note says so and they stay flagged for review.
"""
import csv, os, sys
from collections import defaultdict

PUB = sys.argv[1]
path = os.path.join(PUB, "mufc_players.csv")
with open(path, newline="", encoding="utf-8") as fh:
    rd = csv.DictReader(fh)
    cols, players = rd.fieldnames, list(rd)
moves = defaultdict(list)
for r in csv.DictReader(open(os.path.join(PUB, "mufc_player_transfers.csv"), encoding="utf-8")):
    if r["source"] == "mufcinfo":
        moves[r["canonical_player_id"]].append(r)

SHEET_NOTE = "Listed in the owner's Academy_Grads sheet"
stats = defaultdict(int)
for p in players:
    ms = moves.get(p["canonical_player_id"], [])
    first_spell = [m for m in ms if m["spell_number"] in ("1", "")]
    trainee = next((m for m in first_spell if m["movement_type"] == "academy_trainee"), None)
    pro = next((m for m in first_spell if m["movement_type"] == "signed_professional"), None)
    bought_first = any(m["direction"] == "in" and m["movement_type"] in ("permanent_transfer", "free_transfer", "loan_in")
                       for m in first_spell)
    on_sheet = (p["academy_note"] or "").startswith(SHEET_NOTE)
    if (trainee or pro) and not bought_first:
        src = "; ".join(m["source_text"] for m in (trainee, pro) if m)
        if p["mufc_academy_graduate"] != "true":
            stats["flag_added"] += 1
        else:
            stats["flag_confirmed"] += 1
        p["mufc_academy_graduate"] = "true"
        if trainee and trainee["movement_date"]:
            p["academy_start_date"] = trainee["movement_date"]
            p["academy_start_date_status"] = "observed"
            p["academy_start_date_approximate"] = "false"
            stats["start_date_set"] += 1
        p["academy_note"] = ("MUFCInfo signing record: " + src + "." + (" Also listed in the owner's Academy_Grads sheet."
                                                                         if on_sheet else ""))
        p["academy_needs_review"] = "false"
    elif p["mufc_academy_graduate"] == "true":
        arr = next((m for m in first_spell if m["direction"] == "in"), None)
        if arr:
            p["academy_note"] = (SHEET_NOTE + "; MUFCInfo records a transfer in, not a trainee signing: " +
                                 arr["source_text"] + ". Kept as an academy graduate (joined as a youth player).")
        stats["sheet_only_kept"] += 1
with open(path, "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, cols, lineterminator="\r\n")  # the file uses CRLF
    w.writeheader()
    w.writerows(players)
print(dict(stats), "graduates:", sum(p["mufc_academy_graduate"] == "true" for p in players))
