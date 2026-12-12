# Video-review worksheets

Keep the filled assist workbook here as **`mufc_assists_video_review.xlsx`**: one file with a tab per season (all competitions), plus an Assist reels tab. A 2022-23 tab copied in from the first MUTV worksheet loads as well; that layout has no `video_source` column, so its video title (cell A1) is used as the source. The importer reads every `.xlsx` in this folder. Save over a file as you fill more of it; there is no need to wait until it's finished.

To load them:

    python tools/assists/video_review_import.py
    python tools/assists/build_assists.py data/published/mufc_matches.csv

The first command writes `tools/assists/video_review_claims.csv`, one claim per filled goal: `source_type` = `video_review`, `evidence_status` = `observed`, with the video name and link as the source. The second rebuilds the assists tables. Rows marked `unclear` or `not_shown_in_video`, and blank rows, stay unknown. See `../GOAL_ASSISTS.md` for the assist definition.

Player goal-video tabs (one per MUTV "All The Goals" compilation) come from `build_player_tabs.py`; copy them into the same workbook.

The worksheets are built by `build_worksheet.py` and `build_season_worksheet.py` in this folder: `python tools/assists/video_review/build_season_worksheet.py . <data_exchange dir> <out.xlsx>`.
