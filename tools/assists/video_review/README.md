# Video-review worksheets

Put the filled assist worksheets here: the 2022-23 MUTV sheet, the season-by-season sheet, and any later ones. Suggested names: `mufc_assists_video_review_2022-23.xlsx` and `mufc_assists_video_review_seasons.xlsx`; the importer reads any `.xlsx` here. Save over a file as you fill more of it; there is no need to wait until it's finished.

To load them:

    python tools/assists/video_review_import.py
    python tools/assists/build_assists.py data/published/mufc_matches.csv

The first command writes `tools/assists/video_review_claims.csv`, one claim per filled goal: `source_type` = `video_review`, `evidence_status` = `observed`, with the video name and link as the source. The second rebuilds the assists tables. Rows marked `unclear` or `not_shown_in_video`, and blank rows, stay unknown. See `../GOAL_ASSISTS.md` for the assist definition.

The worksheets are built by `build_worksheet.py` and `build_season_worksheet.py` in this folder: `python tools/assists/video_review/build_season_worksheet.py . <data_exchange dir> <out.xlsx>`.
