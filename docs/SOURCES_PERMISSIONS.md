# Source permissions

Record of what each data source has permitted, and what the project owes it in return. SPEC §5.6 and EXECUTION_PLAN Rule 7 apply to every source; this file records source-specific permission only.

## MUFCInfo.com

- **Operator:** Mark Graham (site About page). Contact published on the site.
- **Request:** the owner's permission letter of 2026-11-21 asked about manual and automated access, use of match-report and player-profile pages (including paths that `robots.txt` disallows), extracting factual information into a structured dataset, publishing it on GitHub and Kaggle, attribution requirements, and any restrictions.
- **Reply (2026-11-21, from the MUFCInfo team):** permission to use the site's data "as much as you want"; the site exists for anyone to learn about and research the club. **The one condition: credit MUFCInfo for the research work.** No pages or access methods were excluded.
- **Status:** PERMISSION GRANTED 2026-11-21 (recorded 2026-12-04). This resolves the MUFCInfo part of open decision 2 in `PROJECT_STATE.md`.

**How the project honours it**

1. Credit MUFCInfo (www.mufcinfo.com) in the README, in every published release note, and in the `sources.csv` registry entry for `mufcinfo` (P-8-12 proposal).
2. Every value taken from the site keeps `source` = `mufcinfo` and its page URL, so the credit is traceable row by row (Part 1 §3).
3. Access stays polite even with permission: one request at a time, with the configured delay (`config/settings.yaml`, 3 to 7 seconds), and cached raw pages so nothing is fetched twice.
4. Articles, photographs and other expressive material are not copied into the dataset; only facts with references, as the letter promised.
5. The owner intends to send MUFCInfo a link to the dataset once it is published.

## Transfermarkt

- **Status:** terms and `robots.txt` review NOT DONE. No permission requested.

## StretfordEnd.co.uk

- **Status:** terms and `robots.txt` review NOT DONE. No permission requested.
