import csv
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPRegressor
from sklearn.metrics import average_precision_score, roc_auc_score, precision_recall_curve, auc
from xgboost import XGBClassifier

source = Path("artifacts/tune97")
output = Path("artifacts/stack")
names = (source / "columns.txt").read_text().splitlines()
assert len(names) == 97
counts = {"train": 48237, "valid": 482773, "test": 863900}

def inputs(split):
    n = counts[split]
    x = np.memmap(source / f"{split}.x", "<f8", "r", shape=(97,n)).T
    _, days, y = np.fromfile(source / f"{split}.meta", "<f8").reshape(3,n)
    return x, days, y

def tree():
    return XGBClassifier(n_estimators=200, max_depth=5, learning_rate=.08,
                         tree_method="hist", n_jobs=3, random_state=42)

def cutoff(y, p):
    order = np.argsort(-p, kind="stable")
    scores = p[order]
    ends = np.r_[np.flatnonzero(scores[:-1] != scores[1:]),len(y)-1]
    hits = np.cumsum(y[order])[ends]
    eligible = np.flatnonzero(10*hits >= 7*(ends+1))
    return scores[ends[eligible[np.argmax(hits[eligible])]]] if len(eligible) else np.inf

def metrics(y,p,cut):
    positive = p >= cut
    tp = int(y[positive].sum())
    fp = int(positive.sum())-tp
    fn = int(y.sum())-tp
    tn = len(y)-tp-fp-fn
    precision,recall,_ = precision_recall_curve(y,p)
    return dict(tp=tp,fp=fp,fn=fn,tn=tn,precision=tp/(tp+fp) if tp+fp else None,
                recall=tp/(tp+fn),f1=2*tp/(2*tp+fp+fn),specificity=tn/(tn+fp),
                false_positive_rate=fp/(tn+fp),accuracy=(tp+tn)/len(y),
                average_precision=average_precision_score(y,p),pr_auc=auc(recall,precision),
                roc_auc=roc_auc_score(y,p))

def predict(model,x,reconstruct=False):
    chunks=[]
    for start in range(0,len(x),32768):
        a=np.asarray(x[start:start+32768],dtype=np.float32)
        chunks.append(np.mean((model.predict(a)-a)**2,axis=1) if reconstruct
                      else model.predict_proba(a)[:,1])
    return np.concatenate(chunks)

def main():
    train,days,y=inputs("train")
    x=np.asarray(train,dtype=np.float32)
    results=[]
    for name,model in [
        ("Logistic regression",LogisticRegression(max_iter=500)),
        ("XGBoost",tree()),
        ("Autoencoder",MLPRegressor(hidden_layer_sizes=(32,8,32),max_iter=60,
                                    random_state=42,early_stopping=False)),
    ]:
        ae=name=="Autoencoder"
        if ae:
            model.fit(x[y==0],x[y==0])
        else:
            model.fit(x,y,sample_weight=1+y)
        cut=None
        for split in ("valid","test"):
            a,_,labels=inputs(split)
            p=predict(model,a,ae)
            if cut is None:
                cut=cutoff(labels,p)
            results.append(dict(model=name,split=split,threshold=cut,**metrics(labels,p,cut)))
        print(results[-1],flush=True)
    with (Path("research/stack")/"baselines.csv").open("w") as f:
        w=csv.DictWriter(f,fieldnames=list(results[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(results)

    # The original Isolation Forest was fit across the training window.
    # Exclude it from the earlier-day tree fits. Tree splits use feature order.
    use=np.array(names)!="iso"
    assert use.sum()==96
    train_score=np.full(len(y),np.nan)
    for day in np.unique(days)[1:]:
        earlier=days<day
        assert np.unique(y[earlier]).size==2
        model=tree().fit(x[earlier][:,use],y[earlier],sample_weight=1+y[earlier])
        train_score[days==day]=model.predict_proba(x[days==day][:,use])[:,1]
    mu=np.nanmean(train_score)
    sd=np.nanstd(train_score,ddof=1)
    assert sd>0 and np.array_equal(np.isnan(train_score),days==days.min())
    model=tree().fit(x[:,use],y,sample_weight=1+y)
    import shutil
    for split in counts:
        shutil.copyfile(source/f"{split}.meta",output/f"{split}.meta")
        with (output/f"{split}.x").open("wb") as f:
            with (source/f"{split}.x").open("rb") as original:
                shutil.copyfileobj(original,f)
            a,_,_=inputs(split)
            p=train_score if split=="train" else model.predict_proba(np.asarray(a[:,use],dtype=np.float32))[:,1]
            np.nan_to_num((p-mu)/sd).astype("<f8").tofile(f)
    (output/"columns.txt").write_text("\n".join(names+["past_xgboost"])+"\n")

if __name__=="__main__":
    main()
