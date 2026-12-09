"""Turn the owner's filled video-review worksheets into assist claims.

Reads every .xlsx in tools/assists/video_review/ (the worksheets built by
build_worksheet.py / build_season_worksheet.py, filled in by the observer) and writes
tools/assists/video_review_claims.csv, which build_assists.py reads.

    python tools/assists/video_review_import.py [--observer "Jeff Gibson"]

A row becomes a claim only when assist_status is filled. "unclear" and
"not_shown_in_video" are skipped, so those goals stay unknown. "no_assist" becomes
goal_assist_status "unassisted" (an observed goal with no assist under the definition in
GOAL_ASSISTS.md); the first import PR adds that status to
build_assists.py's coverage counts and rebuilds the release. Penalties and own goals are skipped unless the observer filled them.
The same goal filled on two tabs (e.g. 2022-23 and Calendar 2023) is kept once.
"""
import csv, glob, os, sys
from openpyxl import load_workbook

HERE = os.path.dirname(os.path.abspath(__file__))
COLS = ['claim_id', 'match_id', 'match_date', 'opponent', 'scorer_name', 'assister_name', 'assist_kind',
        'evidence_status', 'goal_assist_status', 'goal_minute', 'goal_ref', 'assist_count', 'source_type',
        'source_url', 'source_quote', 'note']
SKIP = {'', 'unclear', 'not_shown_in_video', 'own_goal'}
STATUS = {'assisted': 'assisted', 'no_assist': 'unassisted', 'unassisted_direct_free_kick': 'unassisted_direct_free_kick',
          'unassisted_direct_corner': 'unassisted_direct_corner', 'unassisted_penalty': 'unassisted_penalty'}


def sheet_rows(ws):
    """Yield (tab title, tab url, row dict) for a goal tab; header is on row 4."""
    head = [c.value for c in ws[4]] if ws.max_row >= 4 else []
    if 'match_id' not in head or 'assist_status' not in head:
        return
    title, url = ws['A1'].value or ws.title, ws['A2'].value or ''
    for vals in ws.iter_rows(min_row=5, values_only=True):
        r = {h: ('' if v is None else str(v).strip()) for h, v in zip(head, vals)}
        if r.get('match_id'):
            yield title, url, r


def main(observer):
    claims, seen, problems = [], set(), []
    for path in sorted(glob.glob(os.path.join(HERE, 'video_review', '*.xlsx'))):
        wb = load_workbook(path, data_only=True)
        for ws in wb.worksheets:
            for title, url, r in sheet_rows(ws):
                st = r['assist_status'].lower()
                if st in SKIP:
                    continue
                if st not in STATUS:
                    problems.append(f"{os.path.basename(path)}/{ws.title} {r['match_id']}: unknown status {st}")
                    continue
                if st == 'assisted' and not r['assister']:
                    problems.append(f"{os.path.basename(path)}/{ws.title} {r['match_id']} {r['scorer']}: assisted but no assister")
                    continue
                key = (r['match_id'], r['goal_list_position'])
                if key in seen:
                    continue
                seen.add(key)
                video = r.get('video_source') or title
                link = r.get('video_url') or (url if url.startswith('http') else '')
                seen_txt = f"{r['assister']} to {r['scorer']}" if st == 'assisted' else f"{r['scorer']}, {st.replace('_', ' ')}"
                claims.append(dict(
                    match_id=r['match_id'], match_date=r['date'], opponent=r['opponent'], scorer_name=r['scorer'],
                    assister_name=r['assister'] if st == 'assisted' else '', assist_kind=r['assist_kind'],
                    evidence_status='observed', goal_assist_status=STATUS[st], goal_minute=r['minute'].split('+')[0].replace('??', ''),
                    goal_ref=r['goal_ref'], assist_count='', source_type='video_review', source_url=link,
                    source_quote=f"{video}: {seen_txt}" + (f" ({r['assist_kind']})" if r['assist_kind'] else ''),
                    note='; '.join(x for x in (f'observer: {observer}', r['notes']) if x)))
    claims.sort(key=lambda c: (c['match_date'], c['match_id'], int(c['goal_ref'] or 0)))
    for i, c in enumerate(claims, 1):
        c['claim_id'] = f'VR{i:05d}'
    out = os.path.join(HERE, 'video_review_claims.csv')
    with open(out, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, COLS, lineterminator='\n')
        w.writeheader(); w.writerows(claims)
    print(f'{len(claims)} claims -> {out}')
    for p in problems:
        print('PROBLEM', p)


if __name__ == '__main__':
    obs = sys.argv[sys.argv.index('--observer') + 1] if '--observer' in sys.argv else 'Jeff Gibson'
    main(obs)
