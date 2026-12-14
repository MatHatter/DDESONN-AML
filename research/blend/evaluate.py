"""Select a blend on validation, then compare frozen policies on test."""
from pathlib import Path
import csv
import numpy as np
from sklearn.metrics import average_precision_score

paths = [Path("artifacts/tune97"), Path("artifacts/stack")]
models = ["DDESONN","Keras"]
key = "h24-r0.125-e128"

def load(split):
    meta = (paths[0]/f"{split}.meta").read_bytes()
    assert meta == (paths[1]/f"{split}.meta").read_bytes()
    _, _, y = np.frombuffer(meta,"<f8").reshape(3,-1)
    scores = [np.mean([np.fromfile(folder/f"{key}-{seed}-{model}-{split}.bin","<f8")
                       for seed in (42,43,44)],axis=0)
              for folder,model in zip(paths,models)]
    assert all(p.shape==y.shape and np.isfinite(p).all() for p in scores)
    return y,scores

def validate(y,scores):
    order = np.argsort(-scores)
    p = scores[order]
    ends = np.r_[np.flatnonzero(p[:-1]!=p[1:]),len(y)-1]
    hits = np.cumsum(y[order])[ends]
    eligible = np.flatnonzero(10*hits>=7*(ends+1))
    best = eligible[np.argmax(hits[eligible])]
    tp, alerts = int(hits[best]),int(ends[best]+1)
    return dict(cutoff=float(p[ends[best]]),caught=tp,alerts=alerts,
                precision=tp/alerts,average_precision=average_precision_score(y,scores))

y,(a,b)=load("valid")
assert len(y)==482773 and y.sum()==539
validation=[]
for weight in (0.,.25,.50,.75,1.):
    validation.append(dict(weight_ddesonn=weight,**validate(y,weight*a+(1-weight)*b)))
best=max(validation[1:-1],key=lambda r:(r["caught"],r["precision"],r["average_precision"]))
y,(a,b)=load("test")
assert len(y)==863900 and y.sum()==1611
results=[]
alerts_by_weight={}
for r in (validation[-1],validation[0],best):
    w=r["weight_ddesonn"]
    p=w*a+(1-w)*b
    alert=p>=r["cutoff"]
    alerts_by_weight[w]=alert
    tp=int(y[alert].sum())
    alerts=int(alert.sum())
    results.append(dict(weight_ddesonn=w,cutoff=r["cutoff"],caught=tp,false_alerts=alerts-tp,
                        precision=tp/alerts,recall=tp/y.sum(),f1=2*tp/(alerts+y.sum())))
d,k=alerts_by_weight[1.],alerts_by_weight[0.]
print("Overlap among labeled positives",*[int(y[mask].sum()) for mask in (d&k,d&~k,~d&k,~d&~k)])
for name,rows in [("validation",validation),("test",results)]:
    with Path(f"research/blend/{name}.csv").open("w") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(name,rows)
