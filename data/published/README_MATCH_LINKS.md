# Match links: ownership periods, opponents and captains

Built by `python tools/match_links/build.py data/published <player tables dir> <awards cache dir> <mufcinfo_matches.jsonl>`.
Run it **after** `tools/part7/build.py`, `tools/early_matches/build.py` and `tools/wartime_matches/build.py`, because it adds columns to `mufc_matches.csv`
(re-running it replaces them, so it is safe to repeat). `tests/test_match_links.py` checks the outputs.

| File | Rows | What one row is |
|---|---|---|
| `mufc_ownership_periods.csv` | 12 | One ownership period, Newton Heath LYR (1878) to the Glazers with the Ratcliffe/INEOS minority (2024 onward) |
| `mufc_opponents.csv` | 288 | One opponent name as used in `mufc_matches.csv`, with an `opponent_id` per club lineage |
| `mufc_match_captains.csv` | 6,637 | One match: the captain where a source names him, and a separate derived season-captain field |
| `match_links_report.json` | | Counts and any captain lines that could not be matched |

New columns in `mufc_matches.csv`: `ownership_period_id`, `ownership_period_status` (after `season_id`), `match_category`
(after `counts_as_competitive`) and `opponent_id` (before `opponent_name`). Opponent ids are stable: a rebuild keeps the
id already published for a club and gives new clubs the next number.

## Match category (official or not)

Owner ruling 2026-12-05: expunged, void and wartime matches stay in the dataset to honour the players' efforts, but they
are not official. `match_category` is one of `official` (6,203), `wartime` (405), `friendly` (18), `preseason` (4, Watney Cup),
`expunged` (3, the 1939-40 First Division), `void` (3) and `abandoned` (1). `counts_as_competitive` is `true` only for
`official`, so official records are unchanged; to include other matches, filter on `match_category` instead, for example
`m[m.match_category.isin(['official', 'wartime'])]`. The three expunged and three void matches changed from `true` to `false`.

## Ownership periods

Each match falls in exactly one period by the half-open rule `start_date <= match_date < end_date`.
`ownership_era` groups the periods into newton_heath, davies, interregnum, gibson, edwards, plc, glazer and glazer_ineos;
`ownership_structure` says what kind of ownership it was (works club, members' limited company, benefactor owner,
board with no controlling owner, majority owner, listed plc, leveraged private, NYSE dual-class, dual-class with a strategic minority).

The boundaries follow `mufc_ownership_stakes.csv`, refined where Wikipedia gives a closer date (Davies's rescue in March 1902,
his death on 24 Oct 1927, Gibson's death in Sep 1951, Louis Edwards's death on 25 Feb 1980, the June 1991 flotation).
Where a start date is known only to the month, matches in that month have `ownership_period_status` = `boundary_uncertain` (23 matches).

## Captains

**Observed** (`captain_status` = `observed`): 104 matches.
- 82 from Wikipedia articles on finals and Charity/Community Shields, whose line-up tables mark the captain "(c)".
- 22 from MUFCInfo match notes that name the United captain for that match (for example "Scott McTominay captains Utd").
  MUFCInfo is the authority, so a MUFCInfo note wins if the two disagree (none do).
  Notes about other teams' captains, former or future captains, or a captain who missed the match are not used.
- MUFCInfo match pages do not mark the captain in their line-ups, so there is no complete source for the other matches.
  The owner asked for manutd.com first, then MUFCInfo; manutd.com is not yet reachable from the build environment.

**Derived** (separate columns, never mixed with the observed field): `season_captain_player_id` is the club captain for the
season from `mufc_seasonal_captaincy.csv`; `derived_captain_player_id` is filled only when that captain started the match
(`derived_captain_basis` = `season_captain_started`, 4,026 matches). It is a reasonable guess for who wore the armband,
not an observation. Other bases: `season_captain_did_not_play`, `season_captain_came_off_bench`,
`multiple_season_captains` (two captains in a season without dates), `no_season_captain_recorded`, `no_line_up`.

## Example: win record by owner, manager or captain

```python
import pandas as pd
m = pd.read_csv('mufc_matches.csv')
m = m[m.match_category == 'official']   # or add 'wartime', 'expunged' etc. on purpose
by_owner = m.merge(pd.read_csv('mufc_ownership_periods.csv'), on='ownership_period_id') \
            .groupby('period_name').result.value_counts().unstack()
staff = pd.read_csv('mufc_match_staff.csv').query('in_charge_of_team')
by_manager = m.merge(staff, on='match_id').groupby('staff_name').result.value_counts().unstack()
caps = pd.read_csv('mufc_match_captains.csv')
caps['captain'] = caps.captain_player_id.fillna(caps.derived_captain_player_id)   # observed first, then derived
by_captain = m.merge(caps[['match_id', 'captain']], on='match_id').groupby('captain').result.value_counts().unstack()
```
