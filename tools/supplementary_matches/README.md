# Supplementary matches (owner request 2026-12-05)

mufc1878.com lists 6,091 matches; the Part 7 match register had 6,063. These scripts add the difference
without renumbering existing rows (new ids start at M06064, in date order).

| Script | What it does |
|---|---|
| `parse_mufcinfo_match.py PAGE_DIR OUT_JSONL DATE...` | Parses cached MUFCInfo `match_sql.php` pages (saved as `p_<date>.html`) into the same JSONL record format as `mufcinfo_matches.jsonl`. Checked against two existing records: identical output. |
| `parse_m1878.py PAGE_DIR OUT_JSON` | Parses cached mufc1878.com `match_result` pages (`m_<date>.html`): competition, teams, score, scorers, stadium, manager, result, line-up if stored. |
| `build_supplement.py MATCHES_CSV MUFCINFO_JSONL M1878_JSON WIKI_SEASON_DIR PART7_BUILD_PY OUT_DIR` | Appends the new rows to `mufc_matches.csv` (MUFCInfo pages through the Part 7 builder's own `build_matches`; mufc1878 matches with round, attendance and extra time from the Wikipedia season pages), writes the MUFCInfo line-ups to `mufcinfo_matches_supplement.jsonl` and every date or score conflict to `match_date_conflicts.csv`. |

What was added (27 matches):

- 7 from MUFCInfo: 4 that the MUFCInfo sitemap listed under a different date (1897-01-15, 1900-01-20, 1962-10-24,
  1969-02-11) and 3 Premier League matches the first crawl missed (2025-01-26, 2025-03-16, 2026-01-07).
- 20 from mufc1878.com that MUFCInfo does not cover: the three 1939-40 First Division matches (`match_status` =
  `expunged`), two wartime Lancashire Cup matches (`counts_as_competitive` = `false`), and the Watney Cup (4),
  Anglo-Italian Cup (4), Football League Super Cup (4) and Football League Centenary Trophy (3).

MUFCInfo stays the authority: where mufc1878 gives another date for a MUFCInfo match, MUFCInfo's date is kept
and the difference is listed in `data/review/match_date_conflicts.csv`. mufc1878.com's robots.txt allows these
pages; they were fetched one at a time.
