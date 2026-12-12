# Calculated statistics (owner request 2026-12-06)

`fill_calculated.py` fills six player-stat fields that the published data itself supports, in
`mufc_competition_stats.csv` and `mufc_seasonal_stats.csv`, and adds provenance rows to `sources.csv`.
It never changes a MUFCInfo value and can be rerun safely (it replaces its own earlier output).

Build order: after the MUFCInfo build, `tools/fixes`, the wartime-player build and `tools/winning_goals`;
before `tools/release/build_release.py`.

| Field | Rule id | How |
|---|---|---|
| `clean_sheets`, `goals_conceded` | `GK_FROM_LINEUP_AND_SCORE_v1` | Goalkeepers only (others `not_applicable`). A goalkeeper who played the whole match is charged all opponent goals. If the goalkeeper changed, goals are split by the opponent scorers' minutes. A clean sheet needs 60+ minutes on the pitch in a match United did not concede. Unclear matches (no goalkeeper or two in the line-up, keeper sent off while conceding, change with goal minutes missing) are left out and the row is `partial`. |
| `winning_goals` | `WINNING_GOALS_FROM_MATCH_TABLE_v1` | Sum of `mufc_match_winning_goals.csv` (normal or extra time; shootout kicks excluded). `at_least` where the player scored in a win whose winning goal can't be placed. |
| `penalties_missed`, `penalties_saved`, `penalties_taken` | `PENALTY_EVENTS_FROM_MATCH_NOTES_v1` | `penalty_events.csv`: 179 misses and saves hand-read from MUFCInfo match notes (retakes counted once; shootouts and VAR-overturned awards excluded). MUFCInfo does not note every miss, so these are `at_least`; rows with nothing noted stay `not_tracked`. `penalties_taken` = scored + missed. |
