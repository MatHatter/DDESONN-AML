"""Sum USD payment amounts for labeled transactions at frozen model cutoffs."""
import csv
from pathlib import Path
from collections import defaultdict
from decimal import Decimal

import duckdb
import numpy as np

folder = Path(__file__).resolve().parent
meta = Path("artifacts/tune97/test.meta").read_bytes()
ids, days, labels = np.frombuffer(meta, "<f8").reshape(3, -1)
assert len(ids) == 863900 and labels.sum() == 1611
index = {int(ids[i]): i for i in np.flatnonzero(labels)}
with duckdb.connect("data/processed/hi.duckdb", read_only=True) as db:
    payments = db.execute("""
        SELECT id, day(ts), currency, paid
        FROM tx WHERE y = 1 AND ts >= '2022-09-09'
    """).fetchall()
assert len(payments) == len(index)
assert set(index) == {r[0] for r in payments}
assert all(days[index[tx]] == day for tx,day,_,_ in payments)
usd = [(index[tx],day,Decimal(str(paid))) for tx,day,currency,paid in payments if currency=="US Dollar"]
assert usd and all(amount.is_finite() and amount >= 0 for _,_,amount in usd)

def saved_models():
    for artifact, file, stage in [
        ("payment","benchmark/payment_test.csv","80 features"),
        ("pna4","research/pna4/test.csv","99 features"),
        ("tune97","research/tune97/test.csv","97 tuned"),
        ("stack","research/stack/stack-test.csv","+ XGBoost score"),
    ]:
        base = Path("artifacts")/artifact
        assert (base/"test.meta").read_bytes() == meta
        with open(file) as f:
            for ref in csv.DictReader(f):
                if artifact=="stack":
                    if ref["key"]!="h24-r0.125-e128":
                        continue
                elif not (ref.get("selected",ref.get("chosen"))=="TRUE" and ref.get("window","full")=="full"):
                    continue
                method = ref["method"]
                scores = np.mean([np.fromfile(base/f'{ref["key"]}-{seed}-{method}-test.bin',"<f8")
                                  for seed in (42,43,44)],axis=0)
                yield f"{method} · {stage}",ref,scores

def replay_baselines():
    import sys
    from sklearn.linear_model import LogisticRegression
    sys.path.insert(0,str(Path("research/stack").resolve()))
    from baselines import inputs, predict, tree
    train,_,y = inputs("train")
    train = np.asarray(train,np.float32)
    test,_,_ = inputs("test")
    with open("research/stack/baselines.csv") as f:
        refs = {r["model"]:r for r in csv.DictReader(f) if r["split"]=="test"}
    for name,model in [("Logistic regression",LogisticRegression(max_iter=500)),("XGBoost",tree())]:
        model.fit(train,y,sample_weight=1+y)
        yield name,refs[name],predict(model,test)

from itertools import chain
rows = []
for model, ref, scores in chain(saved_models(),replay_baselines()):
    assert scores.shape == labels.shape and np.isfinite(scores).all()
    alert = scores >= float(ref["threshold"])
    assert labels[alert].sum() == int(ref["tp"])
    assert alert.sum() - labels[alert].sum() == int(ref["fp"])
    total, caught = defaultdict(Decimal), defaultdict(Decimal)
    for i,day,amount in usd:
        total[day] += amount
        if alert[i]:
            caught[day] += amount
    for day in sorted(set(days.astype(int))):
        rows.append(dict(model=model,date=f"2022-09-{day:02d}",
                         usd_labeled=total[day],usd_caught=caught[day],
                         usd_missed=total[day]-caught[day]))
    print(model, sum(caught.values()), "flagged USD")
print(len(usd), "USD labeled payments of", len(payments))
with (folder/"usd-daily.csv").open("w") as f:
    writer = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
