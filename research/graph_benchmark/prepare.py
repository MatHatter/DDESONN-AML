"""Build graph inputs and align the three frozen transaction splits."""
from pathlib import Path

import duckdb
import numpy as np

root = Path("artifacts/graph_benchmark")
with duckdb.connect("data/processed/hi.duckdb", read_only=True) as db:
    db.execute("SET threads=2")
    data = db.sql("""
        SELECT id, day(ts) AS day, y,
               src, dst,
               epoch(ts) AS time, paid, currency, fmt
        FROM tx ORDER BY ts,id
    """).fetchnumpy()
accounts, encoded = np.unique(np.concatenate([data["src"],data["dst"]]).astype(str),
                               return_inverse=True)
edges = encoded.reshape(2,-1).T.astype(np.int32)
train_period = data["day"] <= 7
columns = [data["time"]-data["time"].min(), np.log1p(data["paid"])]
for name in ("currency","fmt"):
    for value in np.unique(data[name][train_period]):
        columns.append(data[name]==value)
x = np.column_stack(columns).astype(np.float32)
mean = x[train_period].mean(axis=0,dtype=np.float64)
std = x[train_period].std(axis=0,dtype=np.float64)
x = ((x-mean)/np.where(std>0,std,1)).astype(np.float32)
np.savez(root/"graph.npz",x=x,edges=edges,days=data["day"])
by_id = np.empty(len(x)+1,dtype=np.int32)
by_id[data["id"]] = np.arange(len(x),dtype=np.int32)
for split,lo,hi in [("train",3,7),("valid",8,8),("test",9,18)]:
    ids, days, labels = np.fromfile(f"artifacts/tune97/{split}.meta","<f8").reshape(3,-1)
    indices = by_id[ids.astype(np.int64)]
    assert np.array_equal(data["id"][indices],ids)
    assert np.array_equal(data["y"][indices],labels)
    assert np.array_equal(data["day"][indices],days)
    assert ((lo<=days)&(days<=hi)).all()
    np.savez(root/f"{split}.npz",index=indices,y=labels.astype(np.int64),id=ids.astype(np.int64))
