"""Replay validation selection and report minority metrics for all rows."""
import csv
import itertools
from pathlib import Path
from statistics import mean,stdev
import numpy as np
from sklearn.metrics import average_precision_score,roc_auc_score,precision_recall_curve,auc

root=Path('artifacts/ibm')
out=Path('research/ibm')

def read(f):
    with f.open() as stream:
        return list(csv.DictReader(stream))

def write(name,rows):
    with (out/name).open('w') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)

def measure(y,s):
    assert len(y)==len(s) and np.isfinite(s).all() and s.min()>=0 and s.max()<=1
    p=s>.5
    tp=int(y[p].sum())
    fp=int(p.sum()-tp)
    fn=int(y.sum()-tp)
    tn=len(y)-tp-fp-fn
    precision,recall,_=precision_recall_curve(y,s)
    return dict(tp=tp,fp=fp,tn=tn,fn=fn,precision=tp/(tp+fp) if tp+fp else np.nan,
                recall=tp/(tp+fn),f1=2*tp/(2*tp+fp+fn),specificity=tn/(tn+fp),
                false_positive_rate=fp/(tn+fp),accuracy=(tp+tn)/len(y),
                average_precision=average_precision_score(y,s),pr_auc=auc(recall,precision),
                roc_auc=roc_auc_score(y,s))

curves=[]
metrics=[]
for stage in ('wide','narrow','final'):
    for row in read(root/(stage+'.csv')):
        for method in ('DDESONN','Keras'):
            stem=row['id']+'-'+method
            curve=read(root/(stem+'.curve'))
            best=max(curve,key=lambda z:float(z['f1']))
            for c in curve:
                curves.append(dict(stage=stage,method=method,**row,**c,selected_epoch=c==best))
            if stage!='final':
                continue
            for tag,n,positives in [('valid',965524,1036),('test',863900,1611)]:
                y=np.fromfile(root/(tag+'.y'),dtype='<i4')
                s=np.fromfile(root/(stem+'-'+tag+'.bin'),dtype='<f8')
                assert len(y)==n and y.sum()==positives
                result=measure(y,s)
                if tag=='valid':
                    assert np.isclose(result['f1'],float(best['f1']))
                    assert result['tp']==int(best['tp']) and result['tp']+result['fp']==int(best['alerts'])
                metrics.append(dict(recipe=row['id'][:-1],method=method,split=tag,seed=row['seed'],epoch=best['epoch'],**result))
summary=[]
for recipe,method in itertools.product(('DDESONN','Keras'),repeat=2):
    for tag in ('valid','test'):
        rows=[m for m in metrics if m['recipe']==recipe and m['method']==method and m['split']==tag]
        assert len(rows)==5
        for field in result:
            v=[float(r[field]) for r in rows]
            summary.append(dict(recipe=recipe,method=method,split=tag,metric=field,mean=mean(v),
                                sample_sd=stdev(v) if np.isfinite(v).all() else np.nan))
            if field in ('precision','recall','f1','average_precision'):
                print(recipe,method,tag,field,summary[-1]['mean'],summary[-1]['sample_sd'])
write('curves.csv',curves)
write('metrics.csv',metrics)
write('summary.csv',summary)
