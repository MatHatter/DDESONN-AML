"""Cross-check R test metrics against scikit-learn on every prediction."""
import csv
import numpy as np
from sklearn.metrics import (average_precision_score, roc_auc_score, auc,
                             precision_recall_curve, confusion_matrix)

with open('docs/metrics.csv') as f:
    for r in csv.DictReader(f):
        if r['window'] != 'full':
            continue
        data = np.fromfile('artifacts/grid/check'+r['config']+'.bin', dtype='<f8')
        y, score = data.reshape(2,863900)
        precision, recall, _ = precision_recall_curve(y,score)
        np.testing.assert_allclose(
            [average_precision_score(y,score), roc_auc_score(y,score),auc(recall,precision)],
            [float(r[k]) for k in ('average_precision','roc_auc','pr_auc')], atol=1e-10)
        np.testing.assert_array_equal(confusion_matrix(y,score>=float(r['threshold'])).ravel(),
                                      [int(r[k]) for k in ('tn','fp','fn','tp')])
