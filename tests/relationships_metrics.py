"""Check the original inputs, thresholds and full test confusion counts."""
import csv
from pathlib import Path
import numpy as np
from sklearn.metrics import average_precision_score
base=Path('artifacts/network')
new=Path('artifacts/relationships')
for tag,n in [('train',48237),('valid',482773),('test',863900)]:
    assert (base/(tag+'.meta')).read_bytes()==(new/(tag+'.meta')).read_bytes()
    a=np.memmap(base/(tag+'.x'),dtype='<f8',mode='r',shape=(56,n))
    b=np.memmap(new/(tag+'.x'),dtype='<f8',mode='r',shape=(70,n))
    assert np.array_equal(a,b[:56]) and np.isfinite(b).all()
with open('benchmark/relationships.csv') as f:
    rows=list(csv.DictReader(f))
assert len(rows)==128
y=np.fromfile(base/'test.meta',dtype='<f8').reshape(3,-1)[2]
for folder in (base,new):
    for method in ('DDESONN','Keras'):
        prefix='hop' if folder==base and method=='DDESONN' else method
        scores=np.stack([np.fromfile(folder/f'{prefix}-{k}-test.bin',dtype='<f8') for k in (42,43,44)])
        for seed,s in zip(('42','43','44','ensemble'),[*scores,scores.mean(axis=0)]):
            pair=[r for r in rows if (r['study'],r['method'],r['seed'])==(folder.name,method,seed)]
            ap=average_precision_score(y,s)
            for rule in ('f1','recall42'):
                by={r['window']:r for r in pair if r['rule']==rule}
                assert len(set(r['threshold'] for r in by.values()))==1
                if rule=='recall42':
                    assert float(by['validation']['recall'])>=.42
                row=by['full']
                pred=s>=float(row['threshold'])
                assert int(row['tp'])==sum(y[pred])
                assert int(row['fp'])==pred.sum()-int(row['tp'])
                assert np.isclose(ap,float(row['average_precision']))
