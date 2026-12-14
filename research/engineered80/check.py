"""Confirm input alignment and historical features before model comparison."""
from pathlib import Path
import numpy as np
from research.engineered80.events import paths

out=Path('artifacts/engineered80')
original=Path('artifacts/payment')
assert Path('research/engineered80/columns.txt').read_bytes()==(original/'columns.txt').read_bytes()
seen=np.zeros(5078346,dtype=bool)
for tag,n,pos in [('train',3248921,2530),('valid',965524,1036),('test',863900,1611)]:
    ids=np.fromfile(out/(tag+'.id'),'<i4')
    y=np.fromfile(out/(tag+'.y'),'<i4')
    assert ids.size==y.size==n and y.sum()==pos
    assert ids.min()>0 and ids.max()<len(seen)
    seen[ids]=True
    for suffix in ['.id','.y']:
        assert (out/(tag+suffix)).read_bytes()==(Path('artifacts/ibm')/(tag+suffix)).read_bytes()
    x=np.memmap(out/(tag+'.x'),dtype='<f4',mode='r').reshape(80,n)
    for col in x:
        assert np.isfinite(col).all()
        if tag=='train':
            assert abs(col.mean(dtype=float))<1e-5
            assert not col.any() or abs(col.std(ddof=1,dtype=float)-1)<1e-5
assert seen[1:].all()

# Compare all test relationships and payment values after reversing both scalings.
old_ids=np.fromfile(original/'test.meta','<f8').reshape(3,-1)[0].astype(int)
old=np.memmap(original/'test.x',dtype='<f8',mode='r').reshape(80,-1)
order=np.argsort(old_ids)
new_order=np.argsort(ids)
assert np.array_equal(old_ids[order],ids[new_order])
scales=np.loadtxt(out/'scaler.txt')
start=56
for group in ['relationships','payment']:
    scale=np.load('artifacts/'+group+'/scale.npz')
    for j,(mean,sd) in enumerate(zip(scale['mean'],scale['sd'])):
        k=start+j
        m,s=scales[k]
        np.testing.assert_allclose(old[k,order]*sd+mean,x[k,new_order]*s+m,atol=2e-5)
    start+=len(scale['mean'])
assert start==80

# Within-minute edges cannot contribute to one another.
a=np.zeros((6,7))
paths([(1,0,1,2,True),(2,0,2,3,True),(3,1,2,3,True),
       (4,1,3,4,True),(5,2,3,4,True)],a)
assert a[2,0]==0 and a[4,4]==0 and a[5,4]==1
print('Verified splits, scaling, timestamp ties and all 24 final inputs against prior test rows.')
