"""Check graph predictions and summarize matched test results and USD exposure."""
import csv
from decimal import Decimal
from pathlib import Path
import sys

import duckdb
import numpy as np
from sklearn.metrics import average_precision_score, precision_recall_curve

root = Path("artifacts/graph_benchmark")
test = dict(np.load(root/"test.npz"))
valid = dict(np.load(root/"valid.npz"))
with duckdb.connect("data/processed/hi.duckdb",read_only=True) as db:
    usd = {i:Decimal(str(amount)) for i,amount in db.execute("""
        SELECT id, paid FROM tx
        WHERE y=1 AND ts >= '2022-09-09' AND currency='US Dollar'
    """).fetchall()}
test_ids = set(test["id"])
assert usd.keys() <= test_ids
rows = []
for name in sys.argv[1:]:
    folder = root/name
    with (folder/"metrics.csv").open() as f:
        v,t = list(csv.DictReader(f))
    for tag,split,ref in [("valid",valid,v),("test",test,t)]:
        p = dict(np.load(folder/f"{tag}-predictions.npz"))
        assert np.array_equal(p["label"],split["y"]) and np.array_equal(p["id"],split["id"])
        assert len(p["score"])==len(split["id"]) and np.isfinite(p["score"]).all()
        assert v["threshold"]==t["threshold"]
        assert np.isclose(average_precision_score(split["y"],p["score"]),float(ref["average_precision"]))
        if tag=="valid":
            precision, recall, candidates = precision_recall_curve(split["y"],p["score"])
            qualifying = np.flatnonzero(precision[:-1]>=0.7)
            if len(qualifying):
                best = qualifying[recall[qualifying]==recall[qualifying].max()][-1]
                assert candidates[best]==float(v["threshold"])
            else:
                assert np.isposinf(float(v["threshold"]))
        hit = p["score"]>=float(v["threshold"])
        tp = int(split["y"][hit].sum())
        assert tp==int(ref["tp"]) and hit.sum()-tp==int(ref["fp"])
    flagged = sum((usd[int(i)] for i in test["id"][hit] if i in usd),Decimal(0))
    rows.append(dict(run=name,**t,usd_labeled_flagged=flagged,
                     usd_labeled_missed=sum(usd.values())-flagged))
    print(name,"F1",t["f1"],"AP",t["average_precision"],"USD flagged",flagged)
with Path("research/graph_benchmark/pilot.csv").open("w") as f:
    writer = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
