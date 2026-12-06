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
452 scorer rows are matched to a United player by full name (nicknames such as Jack/John allowed). The other scorers
are now linked to the wartime player records described below.
Attendance is mostly not given. No manager tenure covers 15 Feb to 1 Oct 1945 (Busby was appointed but not yet in
charge), so those matches have no manager link. Home matches are placed at Old Trafford before 11 March 1941 and at
Maine Road after the bombing; this is inferred.

## Wartime player records (added 2026-12-06)

Owner request: honour the wartime players who had no player record, mostly guests from other clubs. Built by
`python tools/wartime_players/build.py data/published` (run after the wartime match build and after anything that
rewrites `mufc_players.csv`). The hand-checked identifications and their evidence are in
`tools/wartime_players/identifications.csv`.

- **71 new records in `mufc_players.csv`, P00989 to P01059** (no existing id changed), with the new column
  `player_scope` = `wartime_only`. Every earlier record is `official`. Wartime-only records have no official
  appearance, so debut, last appearance and first/last season are blank (`not_applicable`), `player_record_status`
  is `candidate`, and they never appear in the appearance or stats tables. **Count official players with
  `player_scope` = `official`.**
- **`mufc_wartime_players.csv`**: one row per wartime record: war, role (`guest`, `club_player` = registered with
  United but never played officially, or `unknown`), how sure the identification is, recorded scoring matches and
  goals, Wikipedia link and the evidence note.
  - 28 `identified`: a Wikipedia article says the person played for United in wartime (e.g. Harry Catterick, Jock
    Dodds, Alf Bellis, Billy Halligan, Arthur Rowley, Fred Worrall). 20 of them did not score, so they come from
    Wikipedia's "Manchester United F.C. wartime guest players" category rather than the scorer list.
  - 3 `probable` (Bobby Hughes, Jock Davie, Jimmy McInnes): only the Wikipedia category links them to United, so the
    season is not confirmed. `needs_review` = true.
  - 40 `name_only`: the match report gives only a surname (or initial and surname). One record per name per war;
    one record may cover two people with the same surname, and two records may be one person. `needs_review` = true.
- **`mufc_wartime_scorers.csv`** now has `candidate_player_id` and `link_note`. Link statuses:
  `matched_wartime_record` (44 rows), `matched_wartime_record_probable` (3), `matched_wartime_record_name_only` (93),
  `matched_by_wikipedia_link` (2: Lal Hilditch and Harry Worrall, existing official players), and `uncertain`
  (9 rows, left unlinked with a candidate): "Wilson" 1915 and "Connor" 1917 (the earlier surname-only matches to
  players who had left United years before were withdrawn), "Jones" 1940, and "Sid Ireland" 1944 (the Wikipedia
  link points to a First World War guest who would have been 58).

**Sources:** MUFCInfo (the authority for players) has no wartime squads or line-ups, so identification comes from
Wikipedia only (secondary), cached at `raw_cache/wikipedia_wartime_players_2026-12-06.tar.gz`. All wartime records are
single-source; nationality, height and foot are left `unknown`.
