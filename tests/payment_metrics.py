"""Reconcile the precision rule, input identity and all ensemble confusion counts."""
import csv
from pathlib import Path
import numpy as np
from sklearn.metrics import average_precision_score

folder=Path('artifacts/payment')
old=Path('artifacts/relationships')
for tag,n in [('train',48237),('valid',482773),('test',863900)]:
    assert (folder/(tag+'.meta')).read_bytes()==(old/(tag+'.meta')).read_bytes()
    x=np.memmap(folder/(tag+'.x'),dtype='<f8',mode='r',shape=(80,n))
    b=np.memmap(old/(tag+'.x'),dtype='<f8',mode='r',shape=(70,n))
    assert np.array_equal(x[:70],b) and np.isfinite(x).all()

def rows(name):
    with open(f'benchmark/payment_{name}.csv') as f:
        return list(csv.DictReader(f))

v=rows('validation')
t=rows('test')
assert len([r for r in v if r['chosen']=='TRUE'])==2
for method in ('DDESONN','Keras'):
    eligible=[r for r in v if r['method']==method and r['seed']=='ensemble' and r['rule']=='floor70']
    assert all(float(r['precision'])>=.7 for r in eligible)
    assert max(eligible,key=lambda r:tuple(float(r[k]) for k in ('recall','precision','average_precision')))['chosen']=='TRUE'
    for key in {r['key'] for r in t}:
        def load(tag,seed):
            f=old/f'{method}-{seed}-{tag}.bin' if key=='relationships' else folder/f'{key}-{seed}-{method}-{tag}.bin'
            return np.fromfile(f,dtype='<f8')
        for tag,source in [('valid',v),('test',t)]:
            _,days,y=np.fromfile(folder/(tag+'.meta'),dtype='<f8').reshape(3,-1)
            scores=np.mean([load(tag,i) for i in (42,43,44)],axis=0)
            ap=average_precision_score(y,scores)
            for r in source:
                if (r['method'],r['key'],r['seed'])!=(method,key,'ensemble'):
                    continue
                window=r.get('window','validation')
                mask={'sep9_10':days<=10,'sep11_18':days>10}.get(window,np.ones(len(y),bool))
                if mask.all():
                    assert np.isclose(float(r['average_precision']),ap)
                cutoff=float(r['threshold'])
                # R exports 15 significant digits, so recover exact validation boundary.
                if tag=='valid':
                    cutoff=scores[np.argmin(np.abs(scores-cutoff))]
                else:
                    assert any(all(a[k]==r[k] for k in ('method','key','seed','rule','threshold','chosen')) for a in v)
                pred=(scores>=cutoff)&mask
                assert int(r['tp'])==int(y[pred].sum())
                assert int(r['fp'])==int(pred.sum())-int(r['tp'])
                assert sum(int(r[k]) for k in ('tp','tn','fp','fn'))==mask.sum()
