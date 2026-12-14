"""Score saved full-coverage paper-run predictions under both operating rules."""
import argparse
import csv
from decimal import Decimal
from pathlib import Path

import duckdb
import numpy as np
from sklearn.metrics import average_precision_score, precision_recall_curve

parser = argparse.ArgumentParser()
parser.add_argument("run",type=Path)
args = parser.parse_args()

def aligned(split):
    predictions = dict(np.load(args.run/f"{split}-predictions.npz"))
    idx = np.argsort(predictions["id"])
    meta = np.fromfile(f"artifacts/tune97/{split}.meta","<f8").reshape(3,-1)
    positions = np.searchsorted(predictions["id"][idx],meta[0])
    selection = idx[positions]
    assert np.array_equal(predictions["id"][selection],meta[0])
    assert np.array_equal(predictions["label"][selection],meta[2])
    assert np.isfinite(predictions["score"][selection]).all()
    return meta[0].astype(int),meta[2],predictions["score"][selection]

_, validation_y, validation_p = aligned("valid")
precision, recall, thresholds = precision_recall_curve(validation_y,validation_p)
eligible = np.flatnonzero(precision[:-1]>=0.70)
cutoff = thresholds[eligible[recall[eligible]==recall[eligible].max()][-1]] if len(eligible) else np.inf
ids,y,p = aligned("test")
with duckdb.connect("data/processed/hi.duckdb",read_only=True) as db:
    usd = {i:Decimal(str(amount)) for i,amount in db.execute("""
        SELECT id, paid FROM tx
        WHERE y=1 AND ts >= '2022-09-09' AND currency='US Dollar'
    """).fetchall()}
assert usd.keys() <= set(ids[y==1])
rows = []
for rule,alert in [("argmax",p>0.5),("matched_70pct_precision",p>=cutoff)]:
    tp = int(y[alert].sum())
    fp = int(alert.sum())-tp
    fn = int(y.sum())-tp
    rows.append(dict(rule=rule,threshold=0.5 if rule=="argmax" else cutoff,
                     test_n=len(y),tp=tp,fp=fp,fn=fn,tn=len(y)-tp-fp-fn,
                     precision=tp/(tp+fp) if tp+fp else None,recall=tp/(tp+fn),
                     f1=2*tp/(2*tp+fp+fn),average_precision=average_precision_score(y,p),
                     usd_labeled_flagged=sum((usd[int(i)] for i in ids[alert] if i in usd),Decimal(0))))
with (args.run/"full-test-metrics.csv").open("w") as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
for row in rows:
    print(row)
