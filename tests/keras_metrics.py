"""Check reported ranking and classification metrics against independent calculations."""
import csv
import sys
from pathlib import Path
import numpy as np
from sklearn.metrics import average_precision_score, confusion_matrix, roc_auc_score

study = 'network' if sys.argv[1:]==['network'] else 'keras'
folder = Path('artifacts') / study
with open(f'benchmark/{study}_metrics.csv') as f:
    rows = list(csv.DictReader(f))
assert len(rows)==(40 if study=="network" else 24)
for tag,window,n in [('valid','validation',482773),('test','full',863900)]:
    ids,_,y = np.fromfile(folder/f'{tag}.meta',dtype='<f8').reshape(3,n)
    assert np.unique(ids).size==n
    for row in rows:
        if row['window']!=window:
            continue
        prefix = row.get('group','DDESONN') if row['method']=='DDESONN' else 'Keras'
        s = np.fromfile(folder/f"{prefix}-{row['seed']}-{tag}.bin",dtype='<f8')
        assert len(s)==n
        np.testing.assert_allclose([average_precision_score(y,s),roc_auc_score(y,s)],
                                   [float(row['average_precision']),float(row['roc_auc'])],rtol=1e-10)
        if tag=='test':
            np.testing.assert_array_equal(confusion_matrix(y,s>=float(row['threshold'])).ravel(),
                                          [int(row[k]) for k in ('tn','fp','fn','tp')])
