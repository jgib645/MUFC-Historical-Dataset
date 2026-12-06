# Player movements and wages (Part 12, datasets 37 and 39)

How every player joined and left United: academy trainee, professional contract, transfer with fee, free
transfer, loan in or out, release, retirement and so on, plus weekly wages where a permitted source states one.

Player data is from **MUFCInfo.com** (© Mark Graham), used with the site owner's permission; credit MUFCInfo when
sharing. Wikipedia (CC BY-SA, `/wiki/` pages only) is the secondary source. Transfermarkt is never used.

## Build

```
python3 -I tools/mufcinfo/parse_players.py RAW/players /tmp/work/players.jsonl        # cached MUFCInfo pages
tools/transfers/fetch_wiki_seasons.sh                                                  # -> /tmp/wiki_seasons
python3 -I tools/transfers/wiki_player_titles.py                                       # -> /tmp/work/all_titles.tsv
tr "\t\n" "\0\0" < /tmp/work/all_titles.tsv | xargs -0 -P 4 -n 2 tools/transfers/fetch_wiki_player.sh
python3 -I tools/transfers/build.py /tmp/work/players.jsonl /tmp/wiki_seasons data/published \
    MUFC_OPPONENTS_CSV /tmp/wiki_players /tmp/work/all_titles.tsv
python3 -I tools/transfers/build_wages.py data/published
```

Raw caches (no need to re-fetch): `raw_cache/mufcinfo_player_pages_2026-12-04.tar.gz` and
`raw_cache/wikipedia_transfers_seasons_and_players_2026-12-06.tar.gz` in the project files.
`MUFC_OPPONENTS_CSV` is `mufc_opponents.csv` from PR 8 (pass `-` to skip opponent ids).

## What is in `mufc_player_transfers.csv` (3,245 rows)

- **MUFCInfo, 2,250 rows, all 988 players.** Every player has an arrival row (or a professional signing) and, unless
  still at the club, a departure row. Parsed from the free-text "Signing Info" and "Farewell" lines, split into spells.
- **Wikipedia season tables, 1984-85 onward.** Matched to MUFCInfo rows by player, direction and date: 325 corroborated,
  27 conflicts (MUFCInfo fee kept, Wikipedia's fee in `secondary_fee_text`), 47 blank MUFCInfo fees filled. Rows MUFCInfo
  does not have are added: 545 loans out, plus departures of youth players who never played for the first team
  (554 rows with no player id, `not_in_players_table`).
- **Wikipedia player infoboxes**: 117 more loans out and wartime guest spells, mostly before 1984 (year precision).

### Fee coverage (arrivals by transfer)

Fees before 1960 are mostly not recorded: MUFCInfo prints "£" with no amount (`fee_status = not_recorded`). From the
1960s on, most arrivals have a fee. Undisclosed fees are common after 2000.

| Decade | reported | not recorded | free | undisclosed |
|---|---|---|---|---|
| 1890s | 5 | 110 | | |
| 1920s | 16 | 56 | 1 | |
| 1950s | 8 | 8 | 1 | |
| 1970s | 27 | 7 | | |
| 1990s | 31 | | 2 | 2 |
| 2010s | 36 | 2 | 4 | 13 |
| 2020s | 31 | 1 | 10 | 16 |

### For review

- 18 rows `needs_review` (text the parser only partly understood, e.g. "16,000k", "£5.1m loan fee & £38m").
- Academy flag vs. movements: 51 players have a MUFCInfo trainee/professional signing but `mufc_academy_graduate` is blank;
  21 are flagged academy graduates with no trainee row. The players table was not changed.
- Fees are as printed: the record fee (Pogba 2016) is £93.2m in MUFCInfo, £89m in Wikipedia (conflict, MUFCInfo kept).

## Wages (`mufc_player_wages.csv`, 9 rows)

Every Wikipedia player article was scanned for weekly-wage sentences; only wages paid by United were kept, with the
sentence quoted (Duncan Edwards £15/£12, Arnie Sidebottom £22 in 1972, Jonathan Greening £400 in 1998, Rio Ferdinand
c. £130,000 in 2008, Falcao £265,000 on loan in 2014, Ibrahimović £200,000 in 2016, Rashford £20,000 in 2016 and
£325,000 in 2023). MUFCInfo has no wage data. Wage databases (Capology, Spotrac) are blocked by the network policy and
publish estimates, so nothing else is included.

## Academy graduates (owner ruling 2026-12-06)

The owner ruled that MUFCInfo's signing records decide the academy flag. `apply_academy_flags.py` (run after the
builds) updates `mufc_players.csv`: a player MUFCInfo records as "Signed Trainee" or "Signed Professional" before any
transfer in is an academy graduate, with `academy_start_date` from the trainee signing. Result: 295 graduates
(224 confirmed, 50 added, 225 start dates). The 21 players on the owner's Academy_Grads sheet whom MUFCInfo records
as youth transfers (e.g. Pogba from Le Havre, Garnacho from Atlético Madrid, Piqué from Barcelona) stay flagged,
with a note and `academy_needs_review = true`.
