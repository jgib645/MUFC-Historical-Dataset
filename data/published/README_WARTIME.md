# Wartime matches (1915-16 to 1918-19 and 1939-40 to 1945-46)

Owner request 2026-12-05: keep wartime football "to honour the effort of those players, even if they were not the
regulars". Built by `python tools/wartime_matches/build.py <wiki_html_dir> data/published <mufc_players.csv>`, then
`tools/match_links/build.py` sets `match_category` = `wartime` and `counts_as_competitive` = `false`.

| What | Rows |
|---|---|
| Matches added to `mufc_matches.csv` (M06235 to M06637) | 403 |
| Wartime matches in total (also the two 1943 Lancashire Cup games from mufc1878.com) | 405 |
| `mufc_wartime_scorers.csv`: one scorer in one match | 611 |
| `wartime_matches_overlap.csv`: Wikipedia rows already in the register (kept as they were) | 8 |
| Manager links added to `mufc_match_staff.csv` (from the tenure in force, `derived_from_tenure`) | 379 |

Competitions: `WARTIME_LANCASHIRE_PRINCIPAL` and `WARTIME_LANCASHIRE_SUBSIDIARY` (1915-19 Lancashire Section),
`WARTIME_REGIONAL_LEAGUE` (1939-40 Western Division, 1940-41 and 1945-46 North, and the First Championship 1941-45),
`WARTIME_LEAGUE_SECOND_CHAMPIONSHIP` (1941-45, which included War Cup ties) and `WAR_LEAGUE_CUP` (1939-41).

**Source:** the Wikipedia season pages (cached at `raw_cache/wikipedia_wartime_seasons_2026-12-05.tar.gz`). MUFCInfo and
mufc1878.com do not cover wartime regional football.

**What is missing:** the source gives the date, opponent, venue, score and scorers, but no line-ups, so wartime matches
have no rows in `mufc_match_appearances.csv`. Scorers are kept as text in `mufc_scorers`; in `mufc_wartime_scorers.csv`
452 scorer rows are matched to a United player by full name (nicknames such as Jack/John allowed) and 15 by surname
alone (weaker); 138 are unmatched and are likely guest players, who have no player record; 6 are ambiguous.
Attendance is mostly not given. No manager tenure covers 15 Feb to 1 Oct 1945 (Busby was appointed but not yet in
charge), so those matches have no manager link. Home matches are placed at Old Trafford before 11 March 1941 and at
Maine Road after the bombing; this is inferred.
