# Tuning the 97-feature AML models

The validation-selected DDESONN ensemble reached 70.20% F1 on 863,900 test transactions. Relative to the frozen 97-feature DDESONN control, it detected 23 more laundering transactions and added 28 false alerts. The gain was 0.36 percentage points using unrounded scores. Validation recall increased by just one detection out of 539 positives. The feature set was previously identified by examining this test period, so confirmation requires fresh data.

| Hidden units | Learning rate | Epochs | DDESONN F1 | Keras F1 |
|---:|---:|---:|---:|---:|
| 24 | 0.125 | 64 | 69.85% | 62.39% |
| 24 | 0.125 | 128 | 70.20% | 66.79% |
| 12 | 0.060 | 128 | 69.75% | 67.51% |

The first row reproduces the saved AED control from [the subset comparison](../subsets). The second and third rows use the settings selected by DDESONN and Keras respectively. Both frameworks evaluated the same 97 columns, sampled training rows, initial parameters per paired fit, seeds 42–44 and Adagrad grid. Dropout masks and numerical implementations can differ.

The nine settings cross 12 or 24 units, rates 0.060 or 0.125, and 64 or 128 epochs, plus 32 units at 0.090 for 64 epochs. Each framework reuses its three original control scores and trains 24 new fits. The three seed scores are averaged before selecting a threshold on all 482,773 validation rows. Each framework maximizes recall at 70% or higher precision, breaking ties by precision then average precision. Both winning settings and the control are scored on the full test split with frozen thresholds.

Run `bash research/tune97/run.sh` from the repository root after the graph and subset studies with a fresh artifacts/tune97 path. The script reads existing inputs and saved control predictions, generates isolated training scripts and checks the results independently in Python. See [validation](validation.csv) and [test](test.csv) for metrics, confusion counts and selected settings.
