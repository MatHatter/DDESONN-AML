"""Score each minute before adding its ACH edges to the history."""
from collections import defaultdict
from itertools import groupby
from pathlib import Path
import random
import duckdb
import igraph as ig
import numpy as np

names = ['leiden_src','leiden_dst','leiden_same',
         'hop_sources','hop_routes','hop_fast','cycle_close','cycle_recent',
         'dynamic_in','dynamic_out','dynamic_new_in','dynamic_new_out',
         'dynamic_pass','dynamic_age']

def partition(edges):
    ig.set_random_number_generator(random.Random(42))
    graph = ig.Graph.TupleList(edges, directed=False)
    groups = graph.community_leiden(objective_function='modularity', n_iterations=2)
    sizes = groups.sizes()
    return {a:(g,sizes[g]) for a,g in zip(graph.vs['name'],groups.membership)}

def generate(rows, communities, values):
    incoming, outgoing = defaultdict(dict), defaultdict(dict)
    paths = defaultdict(dict)
    for time, batch in groupby(rows, key=lambda row: row[1]):
        pending = []
        for i,_,a,b,ach,amount,currency in batch:
            inc = incoming.get(a,{})
            out = outgoing.get(b,{})
            if time >= 2880:
                u,us = communities.get(a,(-1,0))
                v,vs = communities.get(b,(-2,0))
                routes = paths.get(a,{})
                recent = [t for t in routes.values() if t>=time-1440]
                back = routes.get(b,-100000)
                ins = [entry for entry in inc.values() if entry[0]>=time-360]
                outs = [entry for entry in out.values() if entry[0]>=time-360]
                values[i] = (us,vs,u==v,len(routes),len(recent),
                    sum(t>=time-60 for t in recent),a!=b and back>=time-10080,
                    a!=b and back>=time-1440,len(ins),len(outs),
                    sum(x[1]>=time-360 for x in ins),sum(x[1]>=time-360 for x in outs),
                    any(c==currency and p>0 and .8*p<=amount<=1.05*p for _,_,p,c in ins),
                    time-max((x[0] for x in ins),default=time-361))
            if ach and a!=b:
                pending.append((a,b,amount,currency,
                                [c for c,x in inc.items() if c!=b and x[0]>=time-1440]))
        for a,b,amount,currency,origins in pending:
            first = incoming[b].get(a,(time,time))[1]
            incoming[b][a] = outgoing[a][b] = (time,first,amount,currency)
            for c in origins:
                paths[b][c] = time

def main():
    db = duckdb.connect('data/processed/hi.duckdb',read_only=True)
    db.execute("SET threads=3; SET memory_limit='4GB'")
    edges = db.sql("""SELECT DISTINCT least(src,dst),greatest(src,dst)
        FROM tx WHERE fmt='ACH' AND src<>dst AND ts<'2022-09-03' ORDER BY 1,2""").fetchall()
    communities = partition(edges)
    print('Leiden accounts',len(communities),flush=True)
    data = np.full((5078346,len(names)),np.nan)
    cursor = db.execute("""SELECT id,date_diff('minute',timestamp '2022-09-01',ts),
        src,dst,fmt='ACH',paid,currency FROM tx ORDER BY ts,id""")
    rows = (r for batch in iter(lambda:cursor.fetchmany(50000),[]) for r in batch)
    generate(rows,communities,data)
    folder = Path('artifacts/network')
    (folder/'names.txt').write_text('\n'.join(names)+'\n')
    for tag in ('train','valid','test'):
        ids = np.fromfile(f'artifacts/keras/{tag}.meta',dtype='<f8').reshape(3,-1)[0].astype(int)
        x = data[ids]
        assert np.isfinite(x).all()
        for j,name in enumerate(names):
            if name not in ('leiden_same','cycle_close','cycle_recent','dynamic_pass'):
                x[:,j] = np.log1p(x[:,j])
        x.T.astype('<f8').tofile(folder/(tag+'.extra'))
        print(tag,len(ids),x.sum(axis=0),flush=True)

if __name__=='__main__':
    main()
