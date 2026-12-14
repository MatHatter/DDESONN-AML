"""Check row alignment and recompute all four confusion matrices from raw scores."""
import csv
from pathlib import Path
import numpy as np

base, extra = Path('artifacts/keras140'), Path('artifacts/xgb140')
here = Path(__file__).parent
rows = []
for tag, n in [('train',140117), ('valid',482773), ('test',863900)]:
    assert (base/f'{tag}.meta').read_bytes() == (extra/f'{tag}.meta').read_bytes()
    ids, days, y = np.fromfile(base/f'{tag}.meta','<f8').reshape(3,n)
    assert len(np.unique(ids)) == n
    a = np.memmap(base/f'{tag}.x','<f8','r').reshape(97,n)
    b = np.memmap(extra/f'{tag}.x','<f8','r').reshape(98,n)
    assert np.array_equal(a,b[:-1]) and np.isfinite(b[-1]).all()
    if tag == 'train':
        assert y.sum()==2297 and np.all(b[-1,days==days.min()]==0)
        continue
    for folder, report in [(base,here/'keras140.csv'),(extra,extra/'results.csv')]:
        with report.open() as f:
            records = list(csv.DictReader(f))
        for row in records:
            if row['tag'] != tag:
                continue
            method = row['method']
            assert len({r['cutoff'] for r in records if r['method']==method})==1
            scores = np.mean([np.fromfile(folder/f'h24-r0.125-e128-{s}-{method}-{tag}.bin','<f8')
                              for s in range(42,45)],axis=0)
            assert scores.size==n and np.isfinite(scores).all()
            alerts = scores >= float(row['cutoff'])
            for key,mask in [('tp',alerts & (y==1)),('fp',alerts & (y==0)),
                             ('tn',~alerts & (y==0)),('fn',~alerts & (y==1))]:
                assert mask.sum()==int(row[key])
            rows.append(dict(training_rows=140117,features=98 if folder==extra else 97,
                             xgboost=folder==extra,**row))
assert len(rows)==8
with (here/'four-models140.csv').open('w') as f:
    writer = csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
