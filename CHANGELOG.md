# Changelog

The dataset is updated from time to time. Each update gets a new version number and a GitHub release, so analyses can cite the exact version they used. Match, player and staff ids are never renumbered between versions.

Planned in later versions:

- **More goal assists.** Clubs did not record assists for most of United's history, and no source we are allowed to use has a complete list. The maintainer, Jeff Gibson, is filling the gap by personally watching match videos (MUTV goal highlights and other match footage) and recording each goal's assist under the written definition in `tools/assists/GOAL_ASSISTS.md`. These rows carry `source_type` = `video_review` and `evidence_status` = `observed`. There are many videos to review, so assists will be added gradually.
- **Current-season data.** New matches, line-ups and player statistics for the current season and the seasons after it.

## 1.0.0 (December 2026)

First public release.

- 6,637 matches from 20 November 1880 to 2 December 2026 (6,203 official), with 72,932 player line-up rows, staff in charge, captains, winning goals and opponents.
- 1,059 player records (988 official players and 71 wartime-only guests) with competition and season statistics, honours, finals, captaincy, international careers, transfers, wages and individual awards. Goalkeeping, winning-goal and penalty statistics are calculated from the match data where sources lack them.
- Managers, coaches and executives with dated tenures; ownership periods, owners and stakes; annual finance from FY2006; share listings, share capital, market value, dividends and payouts to owners from the 1991 flotation. No daily share prices are shipped (price feeds forbid redistribution); `tools/stock/fetch_daily.py` builds them locally with the user's own key.
- Seasons, club names, grounds, competition progress and dated club events.
- A leakage-free match modelling table and player network edge lists in `release/research/`.
- **Goal assists are partial.** 1,023 goals have assist information, from MUFCInfo match notes, Wikipedia and the Wyscout public event data set (2017-18 Premier League). No assists recorded from video review are in this version yet; they will arrive in later updates. Premier League and UEFA assist data are not included: permission to use them has been requested and is pending.
- Packages in CSV, Parquet and SQLite; data and documentation under CC BY 4.0, build code under MIT.

Historical data is drawn, with permission, from [MUFCInfo](https://www.mufcinfo.com). Please credit MUFCInfo alongside this dataset.
