"""Reconcile every ensemble and threshold against the original score files."""
from pathlib import Path
import csv
import numpy as np
from sklearn.metrics import average_precision_score,roc_auc_score,auc,precision_recall_curve

root=Path('research/subsets')
cuts={}
for split,tag,n in [('validation','valid',482773),('test','test',863900)]:
    y=np.fromfile('artifacts/payment/'+tag+'.meta','<f8').reshape(3,n)[2]
    with (root/(split+'.csv')).open() as f:
        rows=list(csv.DictReader(f))
    assert len(rows)==32 and len({(r['mask'],r['method']) for r in rows})==32
    for r in rows:
        m=int(r['mask'])
        method=r['method']
        folder=Path('artifacts')/{0:'payment',15:'pna4'}.get(m,'subsets/'+str(m))
        scores=np.mean([np.fromfile(folder/f'h24-r0.125-e64-{i}-{method}-{tag}.bin','<f8')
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
