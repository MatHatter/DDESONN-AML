# DDESONN benchmark

The reference is the validation winner from commit 207e8b4, configuration 6 (degree and Isolation Forest). The transaction-only configuration 1 and the six other comparisons remain in [original.csv](original.csv). The unrecovered earlier session is outside this comparison.

- For an immediate lookup, filter original.csv to config 6 and window full.
- Run `scripts/benchmark.sh` from the project root to verify checksums and replay the frozen checkpoint against the prepared validation and test files. No retraining or branch changes are needed. The checkpoint includes weights, biases, input order, training scales and the exact threshold.
- On a new machine, follow [the original setup](../docs/experiment.md) through the Kaggle download. Run python/audit.py, python/features.py and python/prepare.py in order using .venv/bin/python before replay.
- Run `scripts/flow.sh` for a new comparison. This rebuilds artifacts/flow and the three flow reports. It leaves the original grid and benchmark unchanged.

## Paired design

Both arms use identical sampled training rows, a 12-unit ReLU layer, sigmoid output, AdaGrad at 0.06 and 128 epochs. Only the additional inputs vary. Seeds 42, 43 and 44 change network initialization and training randomness. For each fit the threshold maximizes validation F1 over all distinct scores. A separate seed 42 comparison selects among 32, 64 and 128 epochs by validation average precision. The selection grid is narrower than the original study.

The 17 additions cover distinct senders and recipients, directional ACH activity, time since recent transfers, format-specific history, deviations from typical log amounts within currency, repeated amounts, reverse payments and new relationships. All use strictly earlier events, excluding the same minute. Scaling uses all training rows before negative sampling. The original anomaly and frozen graph inputs stay fixed.

[Validation fits](flow_validation.csv) · [Absolute metrics](flow_metrics.csv) · [Paired differences](flow_delta.csv)

Differences are enhanced minus reference for the same seed and window. Multiply rate differences by 100 for percentage points. Confusion counts are transaction differences. Negative changes are desirable for false positives, misses and false-positive rate. The September 9–18 test set has already been examined. Treat results as retrospective, with seed variation measuring training instability only.

## Measured change

The frozen seed 42 model and enhanced.rds were scored on all 863,900 test transactions with separately frozen validation thresholds. Both checkpoints used 128 epochs. Enhanced.rds uses the same replay function with load_flow inputs. The original threshold was 0.932483 and the new one was 0.949956.

| Metric | Original | Enhanced | Change in percentage points |
|---|---:|---:|---:|
| Precision | 28.02% | 46.65% | +18.63 |
| Recall | 32.40% | 41.53% | +9.12 |
| F1 | 30.05% | 43.94% | +13.89 |
| Average precision | 23.35% | 45.04% | +21.68 |

True positives rose from 522 to 669 and false positives fell from 1,341 to 765. The enhanced model still missed 942 of 1,611 labeled transactions. September 9–10 alone saw F1 increase from 22.80% to 32.70% and average precision from 15.66% to 30.85%. The unusual ACH-only tail accounts for 108 of the 147 extra detections.

Across all three seeds, the mean paired F1 increase was 15.88 percentage points with a sample standard deviation of 1.76 points. Precision, recall, F1 and average precision increased in every full-test pair. See [means and standard deviations](flow_summary.csv). Three seeds on one historical split cannot establish future performance.

## Keras comparison on the enhanced inputs

[Per-seed results and confusion counts](keras_metrics.csv) use all 482,773 validation and 863,900 test transactions. Full test means across seeds 42, 43 and 44 follow.

| Framework | Precision | Recall | F1 | Average precision | Accuracy |
|---|---:|---:|---:|---:|---:|
| DDESONN 7.5.21 | 46.49% | 43.95% | 45.16% | 45.47% | 99.801% |
| Keras 3.16.0 with JAX | 43.21% | 40.80% | 41.87% | 39.61% | 99.788% |

DDESONN led on F1 and average precision for all three seeds. Keras had higher precision for seed 44. On September 9–10 alone, mean F1 was 33.74% versus 30.55%. These results describe one fixed recipe previously developed on DDESONN, with no independent tuning for Keras. This retrospective test cannot establish general superiority.

Both frameworks read the same R-exported double-precision matrices with 53 features in the same order, including the same 48,237 training rows. The three DDESONN refits reproduced the prior test score files byte for byte. The input manifest covers matrices, row identifiers, days, labels, feature order and initial parameters. Keras imports the same seeded initial kernels and biases. Both use 12 ReLU units, 10% dropout, sigmoid output, positive weight 2 and negative weight 1, summed binary cross-entropy, L1 coefficient 0.00028, full-batch AdaGrad at 0.06 and 128 epochs. Dropout streams, numerical operations and optimizer implementations can differ. Each fit independently maximizes F1 on validation with the same R function before applying the frozen threshold to test.

With the prepared flow files and R environment in place, run

```sh
python3 -m venv artifacts/keras-env
artifacts/keras-env/bin/pip install -r requirements-keras.txt
scripts/keras_match.sh
```

The script requires matching hashes before training. It checks the DDESONN results against the saved benchmark and independently verifies both frameworks' ranking metrics and full test confusion counts with scikit-learn.

[Network feature tests and matched Keras results](network.md)

[Counterparty features and matched recall comparison](relationships.md)

[Equal-budget tuning at a 70% validation precision target](payment.md)
