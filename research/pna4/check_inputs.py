from pathlib import Path
import numpy as np
from research.pna4.features import generate,names

# The first two edges share a minute. The third sees both, never the fourth.
x=np.zeros((6,len(names)))
generate([(1,0,1,2,10,'USD'),(2,0,2,1,20,'USD'),(3,1,1,2,20,'USD'),
          (4,1,1,2,30,'USD'),(5,2,1,2,40,'EUR')],x)
assert not x[:3].any()
np.testing.assert_allclose(x[3,:4],[np.log(2)]*3+[0])
np.testing.assert_allclose(x[3,4:6],[np.log(2)**2,1])
np.testing.assert_allclose(x[3,12:17],[np.log(2),np.log(2),np.log(21/11),np.log(2),np.log(2)])
assert x[4,12]==x[3,12] and not x[5,12:17].any()
old=Path('artifacts/payment')
new=Path('artifacts/pna4')
assert (new/'columns.txt').read_text().splitlines()==(old/'columns.txt').read_text().splitlines()+names
for tag,n in [('train',48237),('valid',482773),('test',863900)]:
    assert (new/(tag+'.meta')).read_bytes()==(old/(tag+'.meta')).read_bytes()
    a=np.memmap(old/(tag+'.x'),'<f8','r').reshape(80,n)
    b=np.memmap(new/(tag+'.x'),'<f8','r').reshape(99,n)
    assert np.array_equal(a,b[:80]) and np.isfinite(b).all()
    if tag=='train':
        np.testing.assert_allclose(b[80:].mean(1),0,atol=1e-10)
        np.testing.assert_allclose(b[80:].std(1,ddof=1),1)
print('Verified all original inputs, scaling and edge history.')
