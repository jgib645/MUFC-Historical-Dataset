# Goal assists (Part 13)

Assists were never recorded officially before the Premier League era, and no permitted
source publishes a complete United assist list. This tool collects every assist that a
permitted source states or describes, links it to the goal, and says how sure we are.

**Sources used:** MUFCInfo match notes and player biographies (credited with permission),
Wikipedia season articles, finals and match articles (`/wiki/` pages only), and for the
2017-18 Premier League the Wyscout public event data set (Pappalardo et al., *Scientific
Data* 6, 236, 2019, doi:10.1038/s41597-019-0247-7; collected by Wyscout, released under
CC BY 4.0). It is the only open event data set found with United assists under a licence
that allows republishing; it covers that one season. Checked and
found to hold no assists: mufc1878.com match pages, stretfordend.co.uk (Flash site, no
crawlable pages), MUFCInfo season tables. Not used: Transfermarkt (robots.txt bans
ClaudeBot), FBref and premierleague.com (not on the allowed network list), StatsBomb open
data (its licence forbids redistribution).

## Files

| File | What it is |
|---|---|
| `assist_claims.csv` | 416 hand-checked statements, one per source sentence, frozen with the quote, URL and match. `goal_ref` is the MUFCInfo minute of the goal, set by hand where the scorer scored more than once. |
| `wyscout_claims.py` | Reads the Wyscout per-match JSON files (38 United Premier League matches, 2017-18) and writes `wyscout_claims.csv`: one claim per United goal whose pass, cross or set piece Wyscout tags as an assist (tag 301), plus goals scored direct from a free kick. Every claim is checked first: the goal must be in MUFCInfo's scorer list (same scorer, minute within 3), and the assister must be in the line-up and on the pitch. `wyscout_crosscheck.csv` lists every United goal with the result of each check and any Wikipedia sentence that describes it. `python tools/assists/wyscout_claims.py <wyscout dir> [<wikipedia player pages dir>]`; the input files are in `raw_cache/wyscout_2017_18_mufc_events_2026-12-09.tar.gz`. |
| `wyscout_claims.csv` | 49 claims (47 assists, 2 direct free kicks), frozen. `source_type` = `wyscout_event_data`; `source_quote` names the Wyscout event ids. |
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

## Wyscout 2017-18 cross-check (2026-12-09)

Of 66 United open-play and free-kick goals in the 2017-18 Premier League (penalties and own
goals excluded), Wyscout tags an assist for 48 and none for 16; two goals were direct free
kicks. One tag was dropped: Pogba's first goal at Manchester City on 7 April 2018 carries an
assist tag on Pogba's own action, so that goal keeps no assist. Every other claim matched
MUFCInfo's scorer and minute and had the assister on the pitch. Independent text agrees
where it exists: MUFCInfo's note of 26 August 2017 ("Mkhitaryan makes it 5 assists in 3
games") matches Wyscout's five Mkhitaryan assists in those games; Wikipedia says Lukaku set
up Lingard's winner against Chelsea on 25 February 2018, as Wyscout does. Wikipedia says
Pogba assisted both goals against Everton on 1 January 2018; Wyscout tags only the first,
so Lingard's goal that day stays without an assist. A goal Wyscout leaves untagged is
unknown, not unassisted.

Credit: *Pappalardo, L., Cintia, P., Rossi, A. et al. A public data set of spatio-temporal
match events in soccer competitions. Sci Data 6, 236 (2019). Data: Wyscout, CC BY 4.0.*

## Relation to `mufc_assist_observations.csv` (PR 10)

PR 10 keeps 58 assist mentions from MUFCInfo match notes at player-per-match grain. Every
one of them is also in this table (linked to the goal where possible) or in
`mufc_assist_totals_reported.csv`, except Beckham's 1999-2000 league total, which PR 10
derives from a note that does not give the number. This table can replace dataset 38.
