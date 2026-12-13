"""Reconcile full populations, nested windows and frozen model choices."""
import csv
from pathlib import Path

def records(name):
    with Path('docs', name+'.csv').open() as f:
        return list(csv.DictReader(f))

metrics = records('metrics')
curve = records('validation')
counts = {'validation': (482773,539), 'full': (863900,1611),
          'sep9_10': (862792,956), 'sep11_18': (1108,655),
          'sep9': (654467,514), 'sep10': (208325,442)}
assert len(metrics)==48 and len(curve)==56
assert len({(r['degree'],r['louvain'],r['iso']) for r in metrics})==8
for i in range(1,9):
    v = [r for r in curve if int(r['config'])==i]
    assert sorted(int(r['epoch']) for r in v)==[1,4,12,32,32,64,128]
    best = max(v,key=lambda r:(float(r['average_precision']),-int(r['epoch'])))
    rows = {r['window']:r for r in metrics if int(r['config'])==i}
    for window, (n,p) in counts.items():
        r = rows[window]
        assert all(r[k]==best[k] for k in ('epoch','threshold','lr','degree','louvain','iso'))
        assert int(r['tp'])+int(r['fn'])==p
        assert int(r['tn'])+int(r['fp'])==n-p
    for k in ('tp','tn','fp','fn'):
        assert int(rows['full'][k])==int(rows['sep9_10'][k])+int(rows['sep11_18'][k])
