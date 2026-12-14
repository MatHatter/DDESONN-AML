from pathlib import Path
import numpy as np
import shutil

base = Path('artifacts/keras140')
root = Path('artifacts/combo140')
out = root/'dual140'
out.mkdir()
names = (base/'columns.txt').read_text().splitlines()
assert len(names)==97
for tag,n in [('train',140117),('valid',482773),('test',863900)]:
    meta = (base/f'{tag}.meta').read_bytes()
    ids,days,y = np.frombuffer(meta,'<f8').reshape(3,n)
    assert np.unique(ids).size==n
    x = np.memmap(base/f'{tag}.x','<f8','r').reshape(97,n)
    with (out/f'{tag}.x').open('xb') as f:
        with (base/f'{tag}.x').open('rb') as src:
            shutil.copyfileobj(src,f)
        for name in ['logistic','forest']:
            folder = root/name
            assert (folder/'columns.txt').read_text().splitlines()==names+['past_'+name]
            assert (folder/f'{tag}.meta').read_bytes()==meta
            a = np.memmap(folder/f'{tag}.x','<f8','r').reshape(98,n)
            assert np.array_equal(a[:97],x) and np.isfinite(a[97]).all()
            if tag=='train':
                assert np.all(a[97,days==3]==0)
            a[97].tofile(f)
    (out/f'{tag}.meta').write_bytes(meta)
    print(tag,n,int(y.sum()),flush=True)
(out/'columns.txt').write_text('\n'.join(names+['past_logistic','past_forest'])+'\n')
