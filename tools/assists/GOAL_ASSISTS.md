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

## Coverage and updates

Assists are a work in progress. Clubs and leagues did not record assists for most of United's
history, and no permitted source has a complete list, so the maintainer, Jeff Gibson, is
establishing part of this table personally by watching match footage (MUTV goal highlights and
other public match videos) and recording each goal's assist under the definition below. Those
rows have `source_type` = `video_review` and `evidence_status` = `observed`.

Coverage is incomplete, and a goal with no row is unknown, not unassisted. The video review
is ongoing: the dataset will be updated from time to time with more historical assists and
with current-season data. Each update is listed in `CHANGELOG.md` and published as a new
release, so cite the version you used.

## Files

| File | What it is |
|---|---|
| `assist_claims.csv` | 416 hand-checked statements, one per source sentence, frozen with the quote, URL and match. `goal_ref` is the MUFCInfo minute of the goal, set by hand where the scorer scored more than once. |
| `wyscout_claims.py` | Reads the Wyscout per-match JSON files (38 United Premier League matches, 2017-18) and writes `wyscout_claims.csv`: one claim per United goal whose pass, cross or set piece Wyscout tags as an assist (tag 301), plus goals scored direct from a free kick. Every claim is checked first: the goal must be in MUFCInfo's scorer list (same scorer, minute within 3), and the assister must be in the line-up and on the pitch. `wyscout_crosscheck.csv` lists every United goal with the result of each check and any Wikipedia sentence that describes it. `python tools/assists/wyscout_claims.py <wyscout dir> [<wikipedia player pages dir>]`; the input files are in `raw_cache/wyscout_2017_18_mufc_events_2026-12-09.tar.gz`. |
| `wyscout_claims.csv` | 49 claims (47 assists, 2 direct free kicks), frozen. `source_type` = `wyscout_event_data`; `source_quote` names the Wyscout event ids. |
| `reported_totals_claims.csv` | Season or career totals a source states (e.g. Fernandes' 21 Premier League assists in 2025-26). Copied, never summed. |
| `build_assists.py` | Builds the published tables. `python tools/assists/build_assists.py <path to mufc_matches.csv>` |
| `scorers.py` | MUFCInfo scorer-list parser, copied from the winning-goals tool. |

## Assist definition (owner-approved 2026-12-09)

This is the rule for every claim, whether read from a source or recorded from video. It
follows Opta's published Goal Assist definition (Stats Perform, "Opta Event Definitions":
"the final touch from a teammate, which leads to the recipient of the ball scoring a goal").

**An assist is** the last touch by a United team-mate before the scorer's goal, when the
ball goes from that touch to the scorer without an opponent's save, block or clearance, and
without hitting the woodwork. At most one assist per goal; the pass before it (a "second
assist") is not counted.

| # | Situation | Assist? |
|---|---|---|
| 1 | Intentional pass or cross to the scorer | Yes |
| 2 | Pass to the scorer that an opponent deflects but still reaches him | Yes |
| 3 | Pass meant for another player that an opponent deflects to the scorer | **No**, unless it would have reached the scorer anyway (Opta: the pass must be travelling to the scorer "irrespective of the deflection") |
| 4 | Rebound from a blocked shot | No |
| 5 | Rebound from a goalkeeper's save | No |
| 6 | Shot hits the post or bar and the rebound falls to the scorer | No |
| 7 | Intentional pass played off the woodwork to the scorer | No (flag it in the note; very rare) |
| 8 | Cross that comes off the woodwork to the scorer | No |
| 9 | Pass to the scorer, whose first shot is saved or blocked and who scores the rebound | **No**: the ball came off a save or block. Opta's published text gives no exception for the same player; the fantasy game (FPL) does, but FPL rules are not used here. Flag it in the note. |
| 10 | A shot that a team-mate deflects or redirects into the goal | Yes: the shooter gets the assist, the team-mate the goal (note it) |
| 11 | A shot that touches two or more team-mates before going in | No (flag it in the note) |
| 12 | Indirect free kick, corner or throw-in played to the scorer | Yes |
| 13 | Goal kick or goalkeeper's throw or kick straight to the scorer | Yes |
| 14 | Flick-on or headed knock-down to the scorer | Yes: the flick-on is the last touch |
| 15 | Winning a penalty or a free kick | No |
| 16 | Goal direct from a free kick or corner | No (`unassisted_direct_free_kick` / `unassisted_direct_corner`) |
| 17 | Penalty | No (`unassisted_penalty`), unless the taker passes to a team-mate who scores |
| 18 | Own goal by an opponent | No assist and no row |

**Other rules.** Nothing is guessed. Where the scorer is clear but the goal is not (several
goals in the match), the row stays with `goal_link_status` = `scorer_has_several_goals`.
Where a source gives only a count ("set up three goals"), the row is `match_level_count`.
Rows from the Wyscout data follow Wyscout's own assist tag (tag 301), which is close to the
Opta rule but was not reviewed against video one by one.

## Recording assists from video (`video_review`)

Assists the owner records by watching footage are claims like any other, in
`tools/assists/video_review_claims.csv` (same columns as `assist_claims.csv`; the build reads
it when it exists). They are the observer's own record of match facts, published under
this dataset's CC BY 4.0 licence.

| Column | Value for a video claim |
|---|---|
| `source_type` | `video_review` |
| `evidence_status` | `observed` |
| `source_url` | Where the footage can be found, if it has a public page (e.g. an MUTV or YouTube page). The footage itself is never stored or copied. |
| `source_quote` | Footage reference and time, then what was seen, e.g. `MUTV highlights, 01:42: Giggs crosses from the left, Yorke heads in` |
| `note` | `observer: <name>`, plus any flag the table above asks for |

The observer fills worksheets (one row per goal, built by the scripts in `video_review/`) and keeps
them in `tools/assists/video_review/`. `python tools/assists/video_review_import.py` turns every filled
row into a claim in `video_review_claims.csv`, with the video name and link as the source. Goals
marked `unclear` or `not_shown_in_video` stay unknown. No per-goal video timestamps are recorded.

Where a video claim differs from MUFCInfo, Wikipedia or Wyscout, both claims are kept and
the row is marked `disputed`; where they agree it is `corroborated`.

## Outputs (data/published/)

| Column | Meaning |
|---|---|
| `mufc_goal_assists.csv` | One row per goal with assist information. `goal_list_position` is the goal's place in MUFCInfo's scorer list (not chronological). `goal_assist_status`: `assisted`, `unassisted_direct_free_kick`, `unassisted_direct_corner`, `unassisted_penalty`. `evidence_status`: `reported` (source says "assist"/"set up"), `observed` (recorded from video by the named observer), `inferred_from_description` (source describes the pass), `deduced_from_count`, `by_definition` (penalties). `conflict_status`: `corroborated` when two sources agree. `goal_link_status` says how the goal was identified. |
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
