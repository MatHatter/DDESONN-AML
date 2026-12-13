"""Reconcile every ensemble and threshold against the original score files."""
from pathlib import Path
import csv
import numpy as np
from sklearn.metrics import average_precision_score,roc_auc_score,auc,precision_recall_curve

root=Path('research/tune97')
cuts={}
for split,tag,n in [('validation','valid',482773),('test','test',863900)]:
    y=np.fromfile('artifacts/payment/'+tag+'.meta','<f8').reshape(3,n)[2]
    with (root/(split+'.csv')).open() as f:
        rows=list(csv.DictReader(f))
    if tag=="valid":
        assert len(rows)==18
        winners={}
        for method in ("DDESONN","Keras"):
            best=max((r for r in rows if r["method"]==method),key=lambda r:tuple(float(r[k]) for k in ("recall","precision","average_precision")))
            winners[method]=best["key"]
        expected={"h24-r0.125-e64",*winners.values()}
    else:
        assert len(rows)==2*len(expected) and {r["key"] for r in rows}==expected
    assert len({(r["key"],r["method"]) for r in rows})==len(rows)
    assert all((r["selected"]=="TRUE")==(r["key"]==winners[r["method"]]) for r in rows)
    for r in rows:
        m=r['key']
        method=r['method']
        folder=Path('artifacts/tune97')
        scores=np.mean([np.fromfile(folder/f'{m}-{i}-{method}-{tag}.bin','<f8')
                        for i in (42,43,44)],axis=0)
        assert scores.shape==(n,) and np.isfinite(scores).all()
        p,rec,thresholds=precision_recall_curve(y,scores)
        if tag=='valid':
            choices=np.flatnonzero(p[:-1]>=.7)
            cuts[m,method]=thresholds[choices[rec[choices]==rec[choices].max()][-1]]
        cut=cuts[m,method]
        assert abs(cut-float(r['threshold']))<1e-12
        alert=scores>=cut
        tp=int(y[alert].sum())
        fp=int(alert.sum())-tp
        fn=int(y.sum())-tp
        tn=n-tp-fp-fn
        checks=dict(tp=tp,fp=fp,tn=tn,fn=fn,precision=tp/(tp+fp),recall=tp/(tp+fn),
                    f1=2*tp/(2*tp+fp+fn),accuracy=(tp+tn)/n,specificity=tn/(tn+fp),
                    false_positive_rate=fp/(fp+tn),pr_auc=auc(rec,p),
                    average_precision=average_precision_score(y,scores),roc_auc=roc_auc_score(y,scores))
        assert all(abs(float(r[k])-v)<1e-9 for k,v in checks.items()),r
    print(split,'verified',flush=True)
