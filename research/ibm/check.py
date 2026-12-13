"""Independently check split integrity and strict input handling."""
from pathlib import Path
import csv
import numpy as np
from prepare import ports,split

root=Path('artifacts/ibm')
assert split(np.repeat(np.arange(5),10))==(3,4)
assert ports([2,2,2,1,1,2],[4,5,4,5,3,9]).tolist()==[0,1,0,0,1,2]
s=np.load(root/'scaler.npz')
all_ids=[]
for tag,n,positives,start,end in [('train',3248921,2530,0,6),('valid',965524,1036,6,8),('test',863900,1611,8,18)]:
    ids=np.fromfile(root/(tag+'.id'),dtype='<i4')
    y=np.fromfile(root/(tag+'.y'),dtype='<i4')
    x=np.fromfile(root/(tag+'.x'),dtype='<f4').reshape(6,n)
    assert len(ids)==len(y)==n and y.sum()==positives and np.isin(y,[0,1]).all()
    assert np.isfinite(x).all()
    seconds=(x[0]*s['std'][0]+s['mean'][0]).round()
    assert seconds.min()>=86400*start and seconds.max()<86400*end and np.all(np.diff(seconds)>=0)
    if tag=='train':
        np.testing.assert_allclose(x.mean(1,dtype=float),0,atol=1e-6)
        np.testing.assert_allclose(x.std(1,dtype=float,ddof=1),1,atol=1e-6)
    all_ids.append(ids)
ids=np.concatenate(all_ids)
np.testing.assert_array_equal(np.sort(ids),np.arange(1,5078346))
with Path('data/raw/HI-Small_Trans.csv').open() as f:
    raw=csv.reader(f)
    next(raw)
    truth=np.fromiter((int(r[-1]) for r in raw),dtype=np.int32)
expected=np.concatenate([np.fromfile(root/(tag+'.y'),dtype='<i4') for tag in ('train','valid','test')])
np.testing.assert_array_equal(truth[ids-1],expected)
print('All 5,078,345 unique row IDs and labels verified')
