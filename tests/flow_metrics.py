"""Independently recompute paired scores and changes using full test predictions."""
import csv
from pathlib import Path
import numpy as np
from sklearn.metrics import average_precision_score, confusion_matrix, roc_auc_score

def read(path):
    with Path('benchmark',path+'.csv').open() as f:
        return list(csv.DictReader(f))

rows = read('flow_metrics')
baseline = [r for r in read('original') if r['config']=='6']
assert len(rows) in (24,28)
for ref in baseline:
    if ref['window'] in ('sep9','sep10'):
        continue
    row, = [r for r in rows if r['window']==ref['window'] and
            r['flow']=='FALSE' and r['seed']=='42']
    for k in list(row)[3:]:
        np.testing.assert_allclose(float(row[k]),float(ref[k]),rtol=1e-12)
y = np.memmap('data/processed/test.bin',dtype='<f8',mode='r',offset=2*863900*8,shape=863900)
for r in rows:
    if r['window']!='full':
        continue
    scores = np.fromfile('artifacts/flow/scores-{seed}-{flow}-{epoch}.bin'.format(**r),dtype='<f8')
    np.testing.assert_allclose([average_precision_score(y,scores),roc_auc_score(y,scores)],
                               [float(r['average_precision']),float(r['roc_auc'])],rtol=1e-10)
    np.testing.assert_array_equal(confusion_matrix(y,scores>=float(r['threshold'])).ravel(),
                                  [int(r[k]) for k in ('tn','fp','fn','tp')])
for d in read('flow_delta'):
    pair = [r for r in rows if r['window']==d['window'] and r['seed']==d['seed']]
    old, = [r for r in pair if r['flow']=='FALSE']
    new, = [r for r in pair if r['flow']=='TRUE' and r['epoch']==d['epoch']]
    for k in list(d)[3:]:
        np.testing.assert_allclose(float(new[k])-float(old[k]),float(d[k]),atol=1e-12)
