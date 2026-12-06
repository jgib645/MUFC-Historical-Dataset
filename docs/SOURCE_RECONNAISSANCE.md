# Source Reconnaissance (Stage 2) — first pass

**Date:** 2026-12-04. **Status:** PARTIAL. MUFCInfo is assessed. StretfordEnd and Transfermarkt could not be assessed (see §3, §4).

**Method and its limits.** The cloud environment's network policy blocks direct access to all three hosts (proxy 403). The owner chose on 2026-12-04 to allow them in the environment settings; until then, pages were read through a page-reading tool that returns the page text but **cuts long pages at about 40,000 characters and summarises the rest**. Facts below are from verbatim page text unless marked **(S)**, meaning they rest on the tool's summary of a truncated tail and must be rechecked from raw HTML. No player data was extracted into the project, and no page under a path that `robots.txt` disallows was requested. Figures quoted below (appearance counts and so on) are observations of what a page showed, for structure assessment only. They are not reconciled values.

## 1. Capability matrix

| Need (SPEC domain) | MUFCInfo | StretfordEnd | Transfermarkt |
|---|---|---|---|
| Player universe (§1.3, Stage 3) | **Yes.** A–Z archive states 988 players "since 1878" | Not assessed | Not assessed |
| Player identity: DOB, birthplace, position, nationality (§3) | **Yes**, on all five sample pages; height, weight, signing info, previous clubs, farewell, date of death also labelled | Not assessed | Not assessed |
| Stable player ID (§3, P-1b-2) | Slug only (`surname_given.html`, with `_01`, `_02` suffixes for namesakes). No numeric ID | — | — |
| Debut date and opponent | **Yes** | — | — |
| Appearances and goals by season | **Yes** | — | — |
| By competition (§2.1, dataset 3) | **Yes**: per-player competition split, and per-season match lists with a competition column | — | — |
| Sub appearances, minutes (§8.2–8.3) | **No** on player pages. Match pages show "ON for X nn'" text, so they could be derived per match (needs testing) | — | — |
| Cards (§8.4) | Red cards only (match pages, and "never sent off" notes). No yellows seen | — | — |
| Match register (Part 7, dataset 16) | **Yes.** One page per match, keyed by date (`match_sql.php?my_match_date=YYYY-MM-DD`), with venue, attendance, managers, line-up, scorers with minutes | — | — |
| Managers per match (Part 7) | **Yes**, both club and opponent manager on match and season pages | — | — |
| Grounds (Part 8) | Stadium per match; stadium counts on player pages | — | — |
| Seasons (Part 8, dataset 30) | **Yes.** 129 season records from 1886-87; wartime seasons absent from the squads selector (1915–19, 1939–45) | — | — |
| Season captain (§2.7) | **Yes**, club captains page: tenures 1878 to present, with "Unknown" periods and co-captain footnotes | — | — |
| Vice-captain, match captain (§2.7) | **No.** No vice-captains; no captain marker in line-ups | — | — |
| International career (§2.4) | Prose mentions only; no structured caps | — | — |
| Honours (§2.3) | Prose mentions only; club honours not structured per player | — | — |
| Academy status (§2.5) | Not seen | — | — |

## 2. MUFCInfo.com

**Access.** Permission granted 2026-11-21, with credit required (`docs/SOURCES_PERMISSIONS.md`). `robots.txt`: `Allow: /`; disallows `/manupag/match_reports/` (except club crests), 14 `player_profile_*` PHP modules, and filtered-search query strings. It lists 11 sitemaps, including `sitemap-players.xml`, `sitemap-matches.xml`, `sitemap-by-season.xml` and `sitemap-squads-by-season.xml`. The permission covers the disallowed paths, but they are not needed: everything in §1 is on allowed pages.

**Pages and structure**

| Page | URL pattern | One row = | Notes |
|---|---|---|---|
| A–Z index | `/manupag/a-z_player_archive/legegendsexunited.html` | one letter, with a count | Counts sum to 988. Letter pages: `legegendsexunited{letter}.html` (not yet read) |
| Player page | `/manupag/a-z_player_archive/a-z_player_archive_pages/{slug}.html` | one player | Info block labels: Name, Birthdate, Birthplace, Height, Weight, Years at Club, Signing Info, Previous Clubs, Debut, Farewell, Passed Away. Per-season and per-competition tables |
| Players sitemap | `/sitemap-players.xml` | one player URL + `lastmod` | Truncated; about 203 entries seen. Whether it lists all 988 is unverified |
| Season index | `/manupag/season/` | one season | Columns `No, Season, P, W, D, L, F, A, Diff, Win%`; 129 records (S for the tail) |
| Season page | `/manupag/season/YYYY-YYYY` | one season | Player apps and goals; match list `No, Date, Opponent, Comp, WDL, F-A, HAN, Scorers, Opp Scorers` |
| Match page | `/manupag/match_data/match_sql.php?my_match_date=YYYY-MM-DD` | one match | Keyed by date only, so two matches on one day need checking |
| Club captains | `/manupag/club_captains/club_captains.html` | one captaincy tenure | `Years as Captain, Name, Portrait, Position, Nationality, Total Apps, Total Goals` |
| Appearance records hub | `/manupag/complete_all_time_apps_records/…` | links only | Sub-pages per competition (league, FA Cup, League Cup, Charity Shield, European competitions, world club competitions) |

**Samples read (five eras):** John Powell (1886–1890), Frank Barson (1922–1928, S), Roger Byrne (1951–1958, S), Eric Cantona (1992–1997, S), Bruno Fernandes (2020–present, S). All five had position, nationality, DOB, birthplace, debut, appearances and goals split by competition and season. None had sub appearances, minutes, card counts, or structured caps, honours or captaincy.

**Quality issues seen (to raise at Stage 9):**
1. The 1892-93 season page marks two own goals in its match list but says "No own goals recorded" in its own-goal table.
2. Biography text and stats disagree: Barson's biography says 140 appearances, but the table totals 152 (140 equals his league games, so one figure is league-only). Fernandes's biography is out of date. **Rule: take statistics from the tables, never from the biography prose.**
3. Captaincy: the main table shows Robson 1982–1994 and Bruce 1994–1996, while a footnote says Bruce co-captained 1992–1994. Co-captaincy dates are not given for Maguire. These are season-role facts for Part 4, each needing `needs_review` until corroborated.
4. Abbreviations (`HAN`, `WDL`, `Comp`, `TM`) are not defined, and two season-table headers are both labelled "CWC". The site does not define "competitive". The 1892-93 count includes Test Matches (`TM`), which P-2a-5 must classify.
5. Captains-page "Total Apps/Goals" do not say whether they are career or captaincy-period totals; treat them as unverified career totals.
6. Some biography and DOB details are credited on the page to outside contributors, so they are a secondary source.

## 3. StretfordEnd.co.uk — NOT ASSESSABLE as found

The homepage (about 1.6 KB) says the site is built in Adobe Flash and can be viewed with a Flash emulator (it recommends Ruffle). It describes itself as launched in 2002 and "The official statistics website of Manchester United" from 2005. The menu page has no text links: navigation is inside the Flash movie. `robots.txt` returned a client error (4xx). No terms page, player pages or season pages could be found.

**Consequence:** StretfordEnd's data, if any is still served, sits inside Flash files (`.swf`) or data files the movie loads. Extracting from it means reverse-engineering those files, which is a larger and more fragile job. **Recommend:** demote StretfordEnd to an occasional cross-check source, used by hand for specific conflicts (SPEC §5 item 5). Revisit only if raw access shows usable data files.

## 4. Transfermarkt — BLOCKED

Every fetch, including `robots.txt`, was refused by the site ("Access to this website has been blocked"). Its terms of use, club ID (985 is believed but unverified), page structure and coverage remain unassessed. The project's own log from 2026-10-22 shows one earlier 404 from a malformed season URL, and a saved homepage.

**Recommend:** keep Transfermarkt for its intended modern-era role (minutes, sub appearances, cards, assists: the fields MUFCInfo lacks), but only after (a) the owner reads its terms of use in a browser and confirms automated access is allowed, and (b) raw access from the environment is tested. Transfermarkt is known to use anti-bot protection; if it blocks raw access, the project must not bypass it (EXECUTION_PLAN Rule 7), and the modern-era minutes and cards stay `not_tracked` or come from another permitted source.

## 5. Existing project data

`data/inputs/seasonal_titles_original.xlsx`: the issues found on 2026-12-04 still stand (Premier League titles under "Division One"; Community Shield years apparently calendar years, against the U-1 rule; shared shields not flagged). The `Players` sheet is a single current-season Transfermarkt snapshot and the `Academy_Grads` sheet lists 258 debutants from 1931. Neither is a player universe.

## 6. Recommended extraction strategy

1. **MUFCInfo is the primary source for Stages 3–5,** for every era: the player universe, identity fields, debuts, apps and goals by season and competition, seasons, matches, managers and season captains.
2. **Stage 3 (player inventory):** read the 26 A–Z letter pages and cross-check them against `sitemap-players.xml`. Expect 988 players. Record each slug in `player_source_identities.csv` with `source` = `mufcinfo`. Needs raw HTML (not summaries), one request at a time with the configured 3–7 second delay, and cached pages.
3. **Matches before per-player stats:** collect the season pages and match pages, then derive player appearances from line-ups, and compare the totals with the player pages (two independent views from one source; disagreement flags review).
4. **Fill MUFCInfo's gaps from elsewhere:** minutes, sub appearances and cards (modern era) from Transfermarkt if it can be accessed permissibly; international caps from a separate source (to be chosen at Stage 12); vice-captains and match captains from match reports and club histories (Stage 2 captaincy follow-up).
5. **Credit MUFCInfo** on every row it supplies and in each release.

## 7. Still to do in Stage 2

- Recheck every (S) item from raw HTML once the hosts are allowed.
- Read one A–Z letter page, one 1890s squad page and the full players sitemap to confirm the inventory method.
- Test whether two matches on one date break the date-keyed match page.
- Owner: check Transfermarkt's terms of use in a browser.
- Choose sources for international caps (Stage 12) and match-level captaincy.
