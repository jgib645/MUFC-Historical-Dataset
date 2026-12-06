# Assists (Part 12, dataset 38)

## What exists in permitted sources

- **MUFCInfo match pages** have no assist field. 58 assists are mentioned in match notes ("Stan Pearson provides 4
  assists", 1937; "George Best creates two assists for Law then Charlton", 1971). These were read by hand into
  `mufcinfo_assist_notes.csv` with the quote, and linked to players and matches by `build.py`. 45 are single-match
  counts (1937 to 2026); 13 are running totals or season/career totals quoted in a note (e.g. Bruno Fernandes' 100th assist, 2026).
- **MUFCInfo biographies** mention assists in prose on 62 player pages, mostly round career figures; not tabulated.
- **Wikipedia** season and player articles do not carry assist columns.

So the dataset's assist columns stay `not_tracked`, and dataset 38 is a record of observed assists, not a total.

## Where a complete record could come from

| Source | Coverage | Status |
|---|---|---|
| premierleague.com (official PL stats, Opta) | Premier League only, 1992-93 on | Blocked by the network policy |
| FBref (Opta) | PL from 1992-93 (basic), all comps from 2017-18 | Blocked; terms limit scraping |
| Understat | PL from 2014-15 | Blocked |
| manutd.com match centre | Recent seasons | Blocked |
| Newspaper match reports (British Newspaper Archive) | 1880s on, but "assist" not recorded as a stat; would need reading goal descriptions | Paid, manual |

Before about 1992 nobody recorded assists as a statistic, so a pre-1992 count can only come from reading match
reports goal by goal. The match notes above are the "word of mouth" record MUFCInfo has.

Build: `python3 -I tools/assists/build.py data/published MUFC_MATCHES_CSV` (`mufc_matches.csv` from PR 3).
