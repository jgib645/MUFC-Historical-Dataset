# Early Newton Heath matches (1880 to 1902)

This adds 144 matches to `mufc_matches.csv` (M06091 to M06234) that MUFCInfo does not cover, and two supporting files. Built by `python tools/early_matches/build.py <wiki_html_dir> data/published [mufc_players.csv]`, then `tools/part7/build.py data/published/mufc_matches.csv data/published` to refresh the staff links. The cached source pages are in the project's raw cache (`wikipedia_newton_heath_seasons_2026-12-05.tar.gz`).

**Sources.** Wikipedia's Newton Heath season articles (1883-84 to 1902-03), which cite Shury and Landamore, *The Definitive Newton Heath F.C.* (SoccerData, 2005) and contemporary newspapers; the Wikipedia *Manchester Senior Cup* and *Lancashire Senior Cup* articles for three finals the season pages leave out; and the *Manchester United F.C.* article for the first recorded match (20 November 1880). Every row carries its source URL. MUFCInfo stays the authority: where it already has a match, that row is kept untouched.

| Competition | Code | Rows | Counts as official |
|---|---|---|---|
| Football Alliance, 1889-90 to 1891-92 | `FOOTBALL_ALLIANCE` | 68 (3 seasons of 22, plus 2 annulled games) | Yes (a league) |
| The Combination, 1888-89 | `THE_COMBINATION` | 12 | Yes (a league; it folded in April 1889 before finishing) |
| Manchester and District Challenge Cup / Manchester Senior Cup | `MANCHESTER_SENIOR_CUP` | 35 | Yes (regional cup) |
| Lancashire Cup / Lancashire Senior Cup | `LANCASHIRE_CUP` | 10 | Yes (regional cup) |
| Friendlies (1880, 1883-84, and the 1891 Heywood game) | `FRIENDLY` | 19 | No (owner rule: friendlies never count) |

**Match status.** Three matches were annulled and are `void` (Eccles, 31 Jan 1885, disputed goal; Walsall Town Swifts, 21 Dec 1889, and Grimsby Town, 4 Jan 1890, both after protests about the ground). One friendly (Hurst Brook Olympic, 1 Mar 1884) was abandoned when the ball went in the river. On 24 Oct 1891 Heywood scratched from the FA Cup and the game was played as a friendly, so it is `FRIENDLY`, not FA Cup.

**What is and isn't recorded.**
- Scores and dates for every row. Scorers where the source lists them (full names from the Wikipedia player links where a link exists; otherwise as printed, such as "J. Davies"). Own goals are written as `own goal (Name)`. Unknown scorers are written `unknown scorer`, and the row is flagged.
- Line-ups are not recorded match by match in any source we can use for these years. For 1889-90 the season article has a squad table, published as `early_season_player_totals.csv` (appearances and goals per player for the Alliance and FA Cup). 16 of its 36 rows link to a `canonical_player_id`; the rest are players who never appeared in a MUFCInfo-covered match.
- Home ground is inferred (North Road until 1893, then Bank Street) and the note says so. Away grounds are blank unless the source names one.
- Opponents use their names at the time (Ardwick, Small Heath, The Wednesday, Walsall Town Swifts), as the data dictionary asks. MUFCInfo rows use modern names (Manchester City, Birmingham City), so join on both when grouping by club.
- `mufcinfo_manager` is set to Albut from September 1889, following the Wikipedia infobox ("Manager: A. H. Albut"), and to West for the 1901 and 1902 finals. Matches before 1889 have no manager: the club was run by a committee. Those rows have no in-charge link in `mufc_match_staff.csv`.

**Checked against what we already had.** `early_matches_overlap.csv` lists the 398 Wikipedia rows (FA Cup, Football League and Test Matches, 1886 to 1903) that MUFCInfo already has. Every score agrees. Two Manchester Senior Cup ties fall on the same day as a first-team match (14 Feb 1891 v Hurst, 3 Feb 1894 v Bolton); both are kept and flagged, because the club probably fielded a second XI in one of them.

**Left out.** The 1888-89 Lancashire Junior Cup: a bye, and a match played by the reserve side, Newton Heath Swifts. The 26 friendlies of 1882-83 that the history article mentions: no list of them exists in our sources. Manchester and Lancashire Cup ties from 1894 to 1902 other than the three finals: the season articles don't list them.

**Open points.**
- The 1898 Lancashire Senior Cup final (2-1 v Blackburn Rovers at Goodison Park) has no day in the source, so it is stored as `1898` with granularity `year` and flagged.
- Two finals disagree between Wikipedia articles: the 1888 Manchester Cup final is 23 April in the season article and 28 April in the cup article, and the 1890 final venue is Brooke's Bar in one and Hullard Hall in the other. The season article's values are used and the rows are not changed elsewhere.

## Test Matches are not friendlies

The eight `TEST_MATCH` rows (1893 v Small Heath twice, 1894 v Liverpool, 1895 v Stoke, 1897 v Burnley twice and Sunderland twice) are the Football League's promotion and relegation play-offs of 1893 to 1898. They were competitive and decided which division a club played in, so they keep `counts_as_competitive` = `true` and are not renamed. No friendly in the register is labelled a test match; every friendly uses `FRIENDLY`. MUFCInfo's round labels for the 1893 pair ("1st Leg (Agg 1-1)", "1st Leg (Agg 6-3)") are kept as raw text, but the second game was a replay at a neutral ground, not a second leg.
