# Goal assists (Part 13)

Assists were never recorded officially before the Premier League era, and no permitted
source publishes a complete United assist list. This tool collects every assist that a
permitted source states or describes, links it to the goal, and says how sure we are.

**Sources used:** MUFCInfo match notes and player biographies (credited with permission),
Wikipedia season articles, finals and match articles (`/wiki/` pages only). Checked and
found to hold no assists: mufc1878.com match pages, stretfordend.co.uk (Flash site, no
crawlable pages), MUFCInfo season tables. Not used: Transfermarkt (robots.txt bans
ClaudeBot), FBref and premierleague.com (not on the allowed network list), StatsBomb open
data (its licence forbids redistribution).

## Files

| File | What it is |
|---|---|
| `assist_claims.csv` | 416 hand-checked statements, one per source sentence, frozen with the quote, URL and match. `goal_ref` is the MUFCInfo minute of the goal, set by hand where the scorer scored more than once. |
| `reported_totals_claims.csv` | Season or career totals a source states (e.g. Fernandes' 21 Premier League assists in 2025-26). Copied, never summed. |
| `build_assists.py` | Builds the published tables. `python tools/assists/build_assists.py <path to mufc_matches.csv>` |
| `scorers.py` | MUFCInfo scorer-list parser, copied from the winning-goals tool. |

## Rules applied when reading sources

- An assist is the last pass, cross, corner, free kick, flick-on or knock-down by a United
  player before the goal. A mis-hit shot that a team-mate redirects counts, with a note.
- No assist when the ball came off the woodwork, a goalkeeper save or a defender's
  clearance, and none for own goals. A deflected shot keeps its assist status.
- Goals direct from a free kick or corner are recorded as unassisted. Every penalty in
  MUFCInfo's scorer lists is recorded as unassisted by definition.
- Nothing is guessed. Where the scorer is clear but the goal is not (several goals in the
  match), the row stays with `goal_link_status` = `scorer_has_several_goals`. Where a
  source gives only a count ("set up three goals"), the row is `match_level_count`.

## Outputs (data/published/)

| Column | Meaning |
|---|---|
| `mufc_goal_assists.csv` | One row per goal with assist information. `goal_list_position` is the goal's place in MUFCInfo's scorer list (not chronological). `goal_assist_status`: `assisted`, `unassisted_direct_free_kick`, `unassisted_direct_corner`, `unassisted_penalty`. `evidence_status`: `reported` (source says "assist"/"set up"), `inferred_from_description` (source describes the pass), `deduced_from_count`, `by_definition` (penalties). `conflict_status`: `corroborated` when two sources agree. `goal_link_status` says how the goal was identified. |
| `mufc_assist_coverage.csv` | Per season: United goals in competitive matches and how many have assist information. |
| `mufc_assist_totals_reported.csv` | Source-stated totals, with the date they applied to. |
| `assists_build_report.json` | Counts, coverage by era, and any problems (none at build time). |

A goal with no row has an **unknown** assist, never zero.

## Relation to `mufc_assist_observations.csv` (PR 10)

PR 10 keeps 58 assist mentions from MUFCInfo match notes at player-per-match grain. Every
one of them is also in this table (linked to the goal where possible) or in
`mufc_assist_totals_reported.csv`, except Beckham's 1999-2000 league total, which PR 10
derives from a note that does not give the number. This table can replace dataset 38.
