"""Write the Kaggle starter notebook (mufc-starter.ipynb) and its kernel-metadata.json.

    python tools/kaggle/notebook/build_notebook.py <kaggle-username>
    kaggle kernels push -p tools/kaggle/notebook

The notebook finds the dataset's CSVs under /kaggle/input on Kaggle, or release/ locally.
"""
import json, sys
from pathlib import Path
import nbformat as nbf

HERE = Path(__file__).resolve().parent
md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell

cells = [
md("""# Manchester United Historical Dataset: starter notebook

Every Newton Heath and Manchester United first-team match since 1880, with line-ups, players, managers and owners. This notebook shows how to load the tables, join them, chart a few long-run trends, fit a simple pre-match outcome model, and build the player co-appearance network.

Most match and player data comes from **[MUFCInfo](https://www.mufcinfo.com)**, used with permission: please credit MUFCInfo when you use this dataset. Cite the dataset as Gibson, J. (2026), *Manchester United Historical Dataset (MUFC)*, Zenodo, [doi:10.5281/zenodo.25138976](https://doi.org/10.5281/zenodo.25138976). Read `DATASHEET.md` for coverage gaps and leakage warnings."""),
code("""import glob, os
import pandas as pd
import matplotlib.pyplot as plt

# Find the folder holding the CSVs: on Kaggle it is under /kaggle/input; locally, the repo's release/ folder.
hits = glob.glob('/kaggle/input/**/mufc_matches.csv', recursive=True)
if hits:
    DATA = os.path.dirname(hits[0])
    def path(table): return os.path.join(DATA, f'{table}.csv')
else:
    DATA = 'release'
    def path(table): return glob.glob(f'{DATA}/*/csv/{table}.csv')[0]

def load(table, **kw):
    return pd.read_csv(path(table), low_memory=False, **kw)

matches = load('mufc_matches')
matches['year'] = matches.match_date.astype(str).str[:4].astype(int)  # some early dates are year-only
print(f"{len(matches):,} matches, {matches.counts_as_competitive.sum():,} official")
matches[['match_id', 'match_date', 'competition_code', 'opponent_name', 'venue_type', 'mufc_goals', 'opponent_goals', 'result']].sort_values('match_date').tail()"""),
md("""## Values and missing data

Blank never means zero. Most columns have a `_status` partner (`known`, `unknown`, `not_tracked`, `not_applicable`, `calculated`, `disputed` and so on), and lower bounds have `_precision` = `at_least`. Filter on `counts_as_competitive` for official matches: friendlies and pre-season games are also in the register."""),
code("""official = matches[matches.counts_as_competitive].copy()
official['decade'] = official.year // 10 * 10
by_decade = official.groupby('decade').result.value_counts(normalize=True).unstack().fillna(0)[['win', 'draw', 'loss']]
ax = by_decade.plot(kind='bar', stacked=True, figsize=(11, 4), color=['#2e7d32', '#9e9e9e', '#c62828'])
ax.set_title('Official match results by decade'); ax.set_ylabel('share of matches'); ax.set_xlabel('')
plt.tight_layout(); plt.show()"""),
md("## Managers: join matches to the staff in charge"),
code("""match_staff = load('mufc_match_staff')
staff = load('mufc_staff')
in_charge = match_staff[match_staff.in_charge_of_team.astype(str).str.lower() == 'true']
m = official.merge(in_charge[['match_id', 'staff_id']], on='match_id').merge(staff[['staff_id', 'full_name']], on='staff_id')
m['points'] = m.result.map({'win': 3, 'draw': 1, 'loss': 0})
managers = (m.groupby('full_name')
             .agg(matches=('match_id', 'size'), win_rate=('result', lambda r: (r == 'win').mean()), ppg=('points', 'mean'))
             .query('matches >= 50').sort_values('ppg', ascending=False))
managers.round(3)"""),
md("## Players: top scorers in official matches"),
code("""players = load('mufc_players')
stats = load('mufc_seasonal_stats')
name_col = 'display_name' if 'display_name' in players else players.columns[1]
career = (stats.groupby('canonical_player_id')[['appearances', 'goals']].sum()
               .join(players.set_index('canonical_player_id')[name_col]))
career.sort_values('goals', ascending=False).head(15)"""),
md("""## A simple pre-match outcome model

`match_model` holds only facts known before kick-off (form, head-to-head, rest days, the manager's record so far, starting XI experience), plus outcome columns prefixed `target_`. Never use `target_` columns as features. Here a gradient-boosted classifier predicts win, draw or loss for official matches, trained on matches before 2000 and tested on matches since. Draws are hard to predict, and this untuned model does not beat always predicting a win: improving on that baseline is a good place to start."""),
code("""from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import accuracy_score, classification_report

mm = load('match_model')
mm = mm[mm.counts_as_competitive & mm.target_result.notna()]
features = [c for c in mm.columns if not c.startswith('target_') and pd.api.types.is_numeric_dtype(mm[c])
            and not pd.api.types.is_bool_dtype(mm[c]) and c != 'year']
cats = ['venue_type', 'competition_category', 'opponent_team_level', 'h2h_last_result']
X = pd.get_dummies(mm[features + cats], columns=cats, dtype=float)
y = mm.target_result
train, test = mm.match_date.astype(str) < '2000', mm.match_date.astype(str) >= '2000'
model = HistGradientBoostingClassifier(max_iter=300, learning_rate=0.05, random_state=0).fit(X[train], y[train])
pred = model.predict(X[test])
print(f"Test accuracy since 2000: {accuracy_score(y[test], pred):.3f}  (always predicting 'win': {(y[test] == 'win').mean():.3f})")
print(classification_report(y[test], pred, zero_division=0))"""),
md("""## Player co-appearance network

`player_coappearance_edges` links two players who appeared in the same match, weighted by matches together. Below: the network of players with at least 100 official matches together, and the most central players by weighted degree."""),
code("""import networkx as nx

edges = load('player_coappearance_edges')
nodes = load('player_nodes').set_index('canonical_player_id')
strong = edges[edges.official_matches_together >= 100]
G = nx.from_pandas_edgelist(strong, 'player_id_a', 'player_id_b', edge_attr='official_matches_together')
strength = pd.Series(dict(G.degree(weight='official_matches_together')), name='matches_with_teammates')
top = strength.sort_values(ascending=False).head(15).to_frame().join(nodes[['display_name', 'position_group', 'mufc_first_season', 'mufc_last_season']])
print(f"{G.number_of_nodes()} players, {G.number_of_edges()} pairs with 100+ official matches together")
top"""),
code("""core = G.subgraph(strength.sort_values(ascending=False).head(60).index)
pos = nx.spring_layout(core, seed=7, weight='official_matches_together')
plt.figure(figsize=(12, 9))
nx.draw_networkx_edges(core, pos, alpha=0.15)
nx.draw_networkx_nodes(core, pos, node_size=[strength[n] / 40 for n in core], node_color='#c62828', alpha=0.8)
nx.draw_networkx_labels(core, pos, labels={n: nodes.display_name.get(n, n).split()[-1] for n in core}, font_size=8)
plt.title('Most connected players (100+ official matches together)'); plt.axis('off'); plt.show()"""),
md("""## Next steps

- `release/README.md` and `DATASHEET.md` list every table, the shared keys and known gaps.
- Goal assists (`mufc_goal_assists`) are partial. The maintainer is adding more by watching match videos, and the dataset is updated periodically with more historical assists and current-season data.
- Share your work: open an issue or discussion on the [GitHub repository](https://github.com/jgib645/MUFC-Historical-Dataset)."""),
]

nb = nbf.v4.new_notebook(cells=cells, metadata={"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"},
                                                "language_info": {"name": "python"}})
if __name__ == "__main__":
    user = sys.argv[1] if len(sys.argv) > 1 else "USERNAME"
    nbf.write(nb, HERE / "mufc-starter.ipynb")
    meta = {"id": f"{user}/manchester-united-dataset-starter", "title": "Manchester United Dataset Starter",
            "code_file": "mufc-starter.ipynb", "language": "python", "kernel_type": "notebook",
            "is_private": False, "enable_gpu": False, "enable_internet": False,
            "dataset_sources": [f"{user}/mufc-historical-dataset"], "competition_sources": [], "kernel_sources": []}
    (HERE / "kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print("wrote", HERE / "mufc-starter.ipynb", "and kernel-metadata.json for", meta["id"])
