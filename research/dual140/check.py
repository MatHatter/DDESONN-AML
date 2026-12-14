from pathlib import Path
import csv
import numpy as np
root=Path('artifacts/combo140/dual140')
here=Path(__file__).parent
with (root/'results.csv').open() as f:
    records=list(csv.DictReader(f))
cuts={}
rows=[]
for tag,n in [('valid',482773),('test',863900)]:
    with (here.parent/'combo140'/f'{tag}.csv').open() as f:
        rows.extend(r for r in csv.DictReader(f) if r['feature'] in {'None','forest','logistic'})
    y=np.fromfile(root/f'{tag}.meta','<f8').reshape(3,n)[2]
    for row in records:
        if row['tag']!=tag:
            continue
        method=row['method']
        p=np.mean([np.fromfile(root/f'h24-r0.125-e128-{s}-{method}-{tag}.bin','<f8')
                   for s in range(42,45)],axis=0,dtype=np.longdouble).astype(float)
        assert len(p)==n and np.isfinite(p).all()
        if tag=='valid':
            i=np.argsort(-p)
            ends=np.flatnonzero(np.r_[np.diff(p[i])!=0,True])
            hits=y[i].cumsum()[ends]
            ok=np.flatnonzero(10*hits>=7*(ends+1))
            cuts[method]=p[i[ends[ok[np.argmax(hits[ok])]]]]
        assert abs(cuts[method]-float(row['cutoff']))<1e-14
        alerts=p>=cuts[method]
        for k,mask in [('tp',alerts&(y==1)),('fp',alerts&(y==0)),('fn',~alerts&(y==1)),('tn',~alerts&(y==0))]:
            assert mask.sum()==int(row[k])
        rows.append(dict(feature='logistic + forest',**row))
assert len(rows)==16
with (here/'comparison.csv').open('x') as f:
    w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
