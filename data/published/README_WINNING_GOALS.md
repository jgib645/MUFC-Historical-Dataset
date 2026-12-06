# Match-winning goals

Built by `python tools/winning_goals/build.py <mufc_matches.csv> <mufcinfo_matches.jsonl>[,<supplement.jsonl>] <player_source_identities.csv> <mufc_match_appearances.csv> data/published`. Checked by `tests/test_winning_goals.py`.

Goal data is from **MUFCInfo.com** (© Mark Graham), used with the site owner's permission, read from the match pages already crawled for Part 7. Nothing was re-scraped. Player ids come from the Stage 3 player tables (PR 4).

## Definition

In a United win, the winning goal is United's goal number `opponent_goals + 1`, counted in time order. In a 1-0 it is the only goal, in a 4-3 the fourth, in a 4-1 the second, in a 3-0 the first. Only United's goals need ordering; when the opponents scored does not change which goal it is.

## Rules

- **Which matches:** every official United win (`counts_as_competitive = true`, `match_status = played`). Pre-season games such as the Watney Cup are left out; the Charity/Community Shield and UEFA Super Cup are in. The expunged 1939-40 league games are left out.
- **Goal order:** by minute, then added time, so 45'+2 comes before 46' and 90'+3 before 91'.
- **Extra time:** goals in extra time count like any other, because the score on the day includes them. `winning_goal_type = extra_time` marks a winner after the 90th minute's added time (for example Mark Robins 114' v Oldham, 1990).
- **Penalty shootouts (owner ruling, 2026-12-05):** for a match drawn and won on penalties, the winner is the last United player to score in the shootout, read from the kick lists in the MUFCInfo match notes. These rows have `winning_goal_type = penalty_shootout`, no `winning_goal_number` or minute, and the shootout score. `shootout_clinched_by` says whether United's kick ended the shootout (`mufc_kick`) or an opponent's miss after it did (`opponent_failed_kick`, for example Anelka's saved kick in Moscow 2008, after Giggs had scored). It is worked out by replaying the kick lists in both kicking orders; where both orders fit, the order comes from Wikipedia (5 matches, URL in `review_reason`). A match United won on the night but lost on penalties on aggregate (2014 League Cup semi-final v Sunderland) still has a winning goal for that match.
- **Two-legged ties and replays:** each match stands alone; there is no winning goal for a tie.
- **Own goals (owner ruling, 2026-12-05):** an opponent's own goal can be the winner. It is shown as `scorer_name = own goal`, `scorer_type = own_goal`, with no player named. The MUFCInfo scorer text in `mufc_scorers` still holds the original wording.
- **Unknown order:** nothing is guessed. If some United goals have no minute (`??` on MUFCInfo) or two different scorers share a minute, the winner is only recorded when every goal that could be in that position belongs to the same player. If so the scorer is kept with `scorer_determined_minute_unknown` (for example a hat-trick in a 3-0 with no minutes). If not, the status is `ambiguous_order` and `candidate_scorers` lists who it could be.

## `mufc_match_winning_goals.csv`

One row per official United win or shootout win (3,080 rows; rebuilt on 2026-12-06 after the merge added the official 1884-1902 Alliance, Combination and local-cup matches).

| Column | Meaning |
|---|---|
| `match_id` ... `opponent_goals` | Copied from `mufc_matches.csv` |
| `decided_by` | Copied; often blank before the Part 7 notes recorded it |
| `winning_goal_number` | `opponent_goals + 1`; blank for shootout rows |
| `winning_goal_type` | `normal_time`, `extra_time`, `penalty_shootout`, or `unknown` when the minute is unknown |
| `winning_goal_status` | `determined`, `scorer_determined_minute_unknown`, `ambiguous_order`, `unknown` (scorer list does not add up to the score) |
| `canonical_player_id` | Link to `mufc_players.csv`; blank for own goals and unresolved rows |
| `scorer_name` | Name as written on the MUFCInfo match page, or `own goal` |
| `scorer_type` | `player` or `own_goal` |
| `winning_goal_minute`, `winning_goal_added_time` | 90 and 3 for 90'+3 |
| `winning_goal_minute_status` | `observed` or `unknown` |
| `is_penalty`, `is_last_minute_winner` | `true`/`false` when the minute is known; a penalty here is one in open play, not a shootout kick; last minute means the 90th or 120th minute including added time |
| `shootout_score`, `shootout_clinched_by` | Shootout rows only |
| `candidate_scorers` | For `ambiguous_order` rows |
| `review_reason` | Why a row is not fully determined |
| `mufc_scorers`, `source_url` | The scorer text the result was read from, and its MUFCInfo page |
| `data_origin` | `calculated` |

## `mufc_player_winning_goals.csv`

One row per player with at least one recorded winner: winning goals (normal and extra time), 1-0 winners, winning penalties, extra-time winners, last-minute winners, and shootout winning kicks, which are counted separately and not added to `winning_goals`. It counts only rows where the scorer is known.

## Coverage

| Status | Rows |
|---|---|
| determined (normal or extra time) | 2,786 |
| determined (penalty shootout) | 11 |
| scorer_determined_minute_unknown | 30 |
| ambiguous_order | 217 |
| unknown | 36 |

The gaps are almost all before 1940, where MUFCInfo has no minute for many goals: the 1884-1902 Newton Heath matches from Wikipedia often have no scorers at all (35 of the 36 `unknown` rows), 1890s wins are about one third resolved, 1900s about two thirds, and from the 1920s on more than 95%. Three later matches are ambiguous because two different United scorers share a minute (Derby 1980, Stoke 1982, Arsenal 1990). Wikipedia was not used to fill these; it rarely has minutes for early matches, and it would be a secondary source.
