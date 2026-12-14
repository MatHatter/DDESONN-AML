"""Run from the AML repository root with the saved experiment artifacts."""
import csv
import json
import sys
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPRegressor

sys.path.insert(0, str(Path("research/stack").resolve()))
from baselines import inputs, predict, tree

out = Path("tableau/comparison")
x,days,y = inputs("test")
rows = []

def add(name, scores, threshold, ref):
    assert len(scores) == len(y) and np.isfinite(scores).all()
    alert = scores >= threshold
    assert int(y[alert].sum()) == int(ref["tp"])
    assert int(alert.sum()-y[alert].sum()) == int(ref["fp"])
    for day in sorted(set(days)):
        mask = days == day
        hits = int(y[mask & alert].sum())
        reviews = int((mask & alert).sum())
        rows.append(dict(model=name,date=f"2022-09-{int(day):02d}",
                         transactions=int(mask.sum()),labeled=int(y[mask].sum()),
                         caught=hits,alerts=reviews,false_alerts=reviews-hits))

def read(path):
    with open(path) as f:
        return list(csv.DictReader(f))

for folder,path,stage in [
    ("payment","benchmark/payment_test.csv","80 features"),
    ("pna4","research/pna4/test.csv","99 features"),
    ("tune97","research/tune97/test.csv","97 tuned"),
    ("stack","research/stack/stack-test.csv","+ XGBoost score"),
]:
    assert Path(f"artifacts/{folder}/test.meta").read_bytes() == Path("artifacts/tune97/test.meta").read_bytes()
    for r in read(path):
        if stage == "+ XGBoost score":
            if r["key"] != "h24-r0.125-e128":
                continue
        elif not (r.get("selected",r.get("chosen"))=="TRUE" and r.get("window","full")=="full"):
            continue
        path = lambda seed: f'artifacts/{folder}/{r["key"]}-{seed}-{r["method"]}-test.bin'
        scores = np.mean([np.fromfile(path(s),"<f8") for s in (42,43,44)],axis=0)
        add(f'{r["method"]} · {stage}',scores,float(r["threshold"]),r)

train,_,labels = inputs("train")
train = np.asarray(train,np.float32)
for name,model in [
    ("Logistic regression",LogisticRegression(max_iter=500)),
    ("XGBoost",tree()),
    ("Autoencoder",MLPRegressor(hidden_layer_sizes=(32,8,32),max_iter=60,random_state=42)),
]:
    ref = next(r for r in read("research/stack/baselines.csv") if r["model"]==name and r["split"]=="test")
    if name=="Autoencoder":
        # The frozen policy abstains. No score can meet an infinite threshold.
        scores = np.zeros(len(y))
    else:
        model.fit(train,labels,sample_weight=1+labels)
        scores = predict(model,x)
    add(name,scores,float(ref["threshold"]),ref)

with (out/"model-daily.csv").open("w") as f:
    writer = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
(out/"data.js").write_text("const records = "+json.dumps(rows,separators=(",",":"))+";\n")
