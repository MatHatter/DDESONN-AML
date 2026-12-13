"""Join by original row ID, refit all learned transformations through September 6."""
from pathlib import Path
import shutil
import duckdb
import numpy as np
from sklearn.ensemble import IsolationForest
from python import relationships,payment

out=Path('artifacts/engineered80')
base=Path('artifacts/ibm')
names=Path('research/engineered80/columns.txt').read_text().splitlines()
assert len(names)==len(set(names))==80 and names[56:]==relationships.columns+payment.names
db=duckdb.connect()
db.execute('set threads=3')
inputs=db.sql(f"FROM '{out}/base.parquet' ORDER BY id").fetchnumpy()
assert np.array_equal(inputs['id'],np.arange(1,5078346))
assert not any(np.ma.is_masked(x) for x in inputs.values())
db.close()
paths=np.load(out/'paths.npy',mmap_mode='r')
for i,k in enumerate(names[31:35]):
    # The first two days have no frozen snapshot yet.
    ids=np.fromfile(base/'train.id',dtype='<i4')[:1869370]
    inputs[k][ids-1]=paths[ids,i]
for i,k in enumerate(names[53:56]):
    inputs[k]=paths[1:,4+i]
for file,keys in [('relationships',relationships.columns),('payment',payment.names)]:
    a=np.load(out/(file+'.npy'),mmap_mode='r')
    for i,k in enumerate(keys):
        inputs[k]=a[1:,i]
for tag in ('train','valid','test'):
    for suffix in ('.id','.y'):
        shutil.copyfile(base/(tag+suffix),out/(tag+suffix))
    idx=np.fromfile(out/(tag+'.id'),dtype='<i4')-1
    assert np.array_equal(inputs['y'][idx],np.fromfile(out/(tag+'.y'),dtype='<i4'))
    raw=np.column_stack([inputs[k][idx] for k in names[:10]]).astype('float32')
    if tag=='train':
        forest=IsolationForest(n_estimators=64,random_state=42,n_jobs=3).fit(raw)
        scales=[]
    anomaly=-forest.score_samples(raw)
    with (out/(tag+'.x')).open('wb') as f:
        for i,k in enumerate(names):
            values=anomaly if k=='iso' else inputs[k][idx].astype(float)
            if tag=='train':
                scales.append((values.mean(),values.std(ddof=1) or 1))
            mean,std=scales[i]
            a=((values-mean)/std).astype('<f4')
            assert np.isfinite(a).all()
            a.tofile(f)
    print(tag,len(idx),flush=True)
np.savetxt(out/'scaler.txt',scales)
shutil.copyfile(base/'final.csv',out/'final.csv')
