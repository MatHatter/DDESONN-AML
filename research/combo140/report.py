import csv
from pathlib import Path
import numpy as np
here=Path(__file__).parent
root=Path("artifacts/combo140")
base=Path("artifacts/keras140")
key="h24-r0.125-e128"
def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))
def scores(d,m,t):
    return np.mean([np.fromfile(d/f"{key}-{seed}-{m}-{t}.bin",'<f8') for seed in (42,43,44)],axis=0,dtype=np.longdouble).astype(float)
rows=[]
def verify(row,feature,p):
    tag=row['tag']
    y=np.fromfile(base/f'{tag}.meta','<f8').reshape(3,-1)[2]
    assert p.shape==y.shape and np.isfinite(p).all()
    if tag=="valid":
        i=np.argsort(-p)
        k=np.flatnonzero(np.r_[p[i][1:]!=p[i][:-1],True])
        hits=y[i].cumsum()[k]
        ok=np.flatnonzero(10*hits>=7*(k+1))
        cut=p[i[k[ok[np.argmax(hits[ok])]]]]
        assert abs(cut-float(row["cutoff"]))<1e-14
        row=dict(row,cutoff=repr(float(cut)))
    if tag=="test":
        cut=next(q["cutoff"] for q in rows if q["feature"]==feature and q["method"]==row["method"])
        assert abs(float(cut)-float(row["cutoff"]))<1e-14
        row=dict(row,cutoff=cut)
    alert=p>=float(row["cutoff"])
    for k,mask in [('tp',alert&(y==1)),('fp',alert&(y==0)),('fn',~alert&(y==1)),('tn',~alert&(y==0))]:
        assert mask.sum()==int(row[k]),(k,row,mask.sum())
    rows.append(dict(feature=feature,**row))
for name,d,path in [('None',base,Path('research/sample97/keras140.csv')),
                    ('XGBoost',Path('artifacts/xgb140'),Path('artifacts/xgb140/results.csv'))]+[
                    (s,root/s,root/s/'results.csv') for s in ('logistic','catboost','lightgbm','forest','autoencoder')]:
    if d!=base:
        for t,n in [('train',140117),('valid',482773),('test',863900)]:
            assert (base/f'{t}.meta').read_bytes()==(d/f'{t}.meta').read_bytes()
            x=np.memmap(d/f'{t}.x','<f8','r').reshape(98,n)
            assert np.array_equal(x[:97],np.memmap(base/f'{t}.x','<f8','r').reshape(97,n))
            assert np.isfinite(x[97]).all()
    records=read(path)
    for r in records:
        assert len({q['cutoff'] for q in records if q['method']==r['method']})==1
        verify(r,name,scores(d,r['method'],r['tag']))
for tag in ('valid','test'):
    r=read(here/f'pair-{tag}.csv')[0]
    w=float(r.pop('weight'))
    assert w==.5
    verify(r,'50/50',w*scores(base,'DDESONN',tag)+(1-w)*scores(base,'Keras',tag))
assert len(rows)==30
for tag in ('valid','test'):
    part=sorted([r for r in rows if r['tag']==tag],key=lambda r:-float(r['f1']))
    with (here/f'{tag}.csv').open('w') as f:
        writer=csv.DictWriter(f,fieldnames=part[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(part)
    for r in part:
        print(tag,r['feature'],r['method'],*(round(100*float(r[k]),2) for k in ('precision','recall','f1')),r['tp'],r['fp'])
