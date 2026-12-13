"""Freeze an ACH graph after two warmup days. All behavior excludes timestamp peers."""
from pathlib import Path
import duckdb
import networkx as nx
import numpy as np
from sklearn.ensemble import IsolationForest

db = duckdb.connect('data/processed/hi.duckdb')
db.execute("SET threads=4; SET memory_limit='6GB'")
graph = nx.DiGraph()
graph.add_edges_from(db.sql("""
SELECT DISTINCT src,dst FROM tx WHERE ts < '2022-09-03' AND src<>dst AND fmt='ACH'
ORDER BY src,dst""").fetchall())
print('graph', graph, flush=True)
groups = nx.community.louvain_communities(graph.to_undirected(), seed=42)
with open('data/processed/graph.csv', 'w') as f:
    print('account,indeg,outdeg,community,size', file=f)
    for i, group in enumerate(groups):
        for a in sorted(group):
            print(a, graph.in_degree(a), graph.out_degree(a), i, len(group), sep=',', file=f)
del graph, groups
print('rolling history', flush=True)
db.execute("""
CREATE OR REPLACE TEMP TABLE graph AS FROM read_csv_auto('data/processed/graph.csv');
""")
db.execute(Path("python/history.sql").read_text())
print('anomaly', flush=True)
cols = ['amount','interbank','self_transfer','fx','sent24','got24','dst24','flow','volume7','repeats']
def matrix(where):
    data = db.sql('SELECT '+','.join(cols)+' FROM features '+where+' ORDER BY id').fetchnumpy()
    return np.column_stack(list(data.values())).astype('float32')

model = IsolationForest(n_estimators=64, random_state=42, n_jobs=3)
model.fit(matrix('WHERE d<=7'))
scores = -model.score_samples(matrix(''))
db.execute('CREATE OR REPLACE TEMP TABLE scored AS SELECT id, column0 AS iso FROM (SELECT id FROM features ORDER BY id) POSITIONAL JOIN scores')
for k in ('fmt','currency'):
    for (v,) in db.sql(f'SELECT DISTINCT {k} FROM features WHERE d<=7 ORDER BY 1').fetchall():
        assert v.replace(' ', '').isalnum()
        cols.append(f"""({k}='{v}')::int AS "{k}_{v.replace(' ', '_')}" """)
db.execute(f"""COPY (SELECT id,d,y,{','.join(cols)},columns('^(deg_|lou_)'),iso
FROM features JOIN scored USING(id) ORDER BY d,id) TO 'data/processed/model.csv' (HEADER)""")
