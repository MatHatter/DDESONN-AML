# Chronological HI-Small experiment

## Results

The validation winner was **degree plus Isolation Forest** at 128 epochs and rate .06. The validation F1 threshold of 0.932483 yielded 522 true positives, 1,341 false positives, 860,948 true negatives and 1,089 misses on all test rows. Accuracy was 99.72%. A never-alert rule would reach 99.81% with zero detections. Average precision (AP) summarizes ranking across thresholds. The metrics file also reports trapezoidal PR-AUC separately.

| Added features | Epoch | Rate | Validation AP | Test AP | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| None | 128 | 0.06 | 15.50% | 20.40% | 20.15% | 45.56% | 27.95% |
| Degree | 64 | 0.06 | 23.57% | 24.04% | 31.65% | 33.09% | 32.35% |
| Louvain | 128 | 0.06 | 23.63% | 27.19% | 36.81% | 28.06% | 31.84% |
| Degree + Louvain | 32 | 0.125 | 27.41% | 28.59% | 35.52% | 31.91% | 33.62% |
| Isolation Forest | 32 | 0.125 | 16.39% | 23.30% | 25.86% | 42.64% | 32.19% |
| Degree + Isolation Forest | 128 | 0.06 | 28.11% | 23.35% | 28.02% | 32.40% | 30.05% |
| Louvain + Isolation Forest | 128 | 0.06 | 25.27% | 27.66% | 31.81% | 33.33% | 32.56% |
| Degree + Louvain + Isolation Forest | 128 | 0.06 | 24.52% | 24.17% | 26.79% | 37.80% | 31.36% |

The degree plus Louvain model had the highest observed test AP. Choosing it after inspecting test outcomes would bias the evaluation. Baseline recall was higher at its own threshold. None of the configurations approaches 80% precision and recall together.

### Why time matters

For the validation winner, September 9–10 AP was 15.66%, precision 18.11% and recall 30.75%. September 11–18 AP was 94.28% with only 34.81% recall. The unusual tail lifts pooled performance. It contains 40.66% of test positives in just 0.13% of test volume. September 9–10 alone generated 1,329 of 1,341 false alerts. Validation and September 9–10 had similar label rates, yet the share of positives with prior incoming activity in 24 hours rose from 290/539 to 626/956. This is evidence of changing behavior, without proving a cause for the earlier session's results.

Future selection should use multiple forward validation days, compare native class weighting against negative sampling, and test recent counterparty changes and fast onward payments. Use a fresh holdout for confirmation. Several winners were at the last tested epoch, so convergence is unresolved.

## Reproduction

Run `scripts/check.sh` to check the pinned DDESONN setup, then run the following from the project root with Kaggle credentials in the environment. The experiment regenerates derived files, checkpoints and reports. Archive an existing grid first.

```sh
.venv/bin/pip install -r requirements.txt
KAGGLE_CONFIG_DIR="$PWD/artifacts/kaggle" .venv/bin/kaggle datasets download -d ealtman2019/ibm-transactions-for-anti-money-laundering-aml -f HI-Small_Trans.csv -p data/raw
scripts/experiment.sh
```

The [Kaggle source](https://www.kaggle.com/datasets/ealtman2019/ibm-transactions-for-anti-money-laundering-aml) lists CDLA-Sharing 1.0. The audit verifies the SHA-256 in python/audit.py and reconciles every daily currency and format group with Tableau. Dates use the file's clock without time zone conversion. All 5,078,345 transactions are accounted for.

| September 2022 | Role | Rows | Labels |
|---|---|---:|---:|
| 1–2 | Graph and behavior history | 1,869,370 | 730 |
| 3–7 | Training population | 1,862,302 | 2,297 |
| 8 | Validation | 482,773 | 539 |
| 9–18 | Full test | 863,900 | 1,611 |

The prior session's code and predictions were unavailable. These dates define a new study. The previously discussed test counts match September 9–10. The following eight days contain only ACH transactions with 655 positives in 1,108 rows. Report both periods alongside the full test. Earlier aggregate inspection and prior experiments mean this is a retrospective holdout.

## AML design

[IBM's AML research implementation](https://github.com/IBM/Multi-GNN/blob/main/data_loading.py#L46-L75) targets chronological 60/20/20 windows by whole days. Its [training code](https://github.com/IBM/Multi-GNN/blob/main/training.py) uses weighted cross-entropy and validation F1. Its [directed graph adaptations](https://github.com/IBM/Multi-GNN#readme) motivate separate incoming and outgoing features. Different windows, graph availability and training methods prevent direct benchmark comparisons.

Here DDESONN is the sole classifier. A frozen NetworkX snapshot uses distinct non-self ACH edges in the warmup period. Degree features count distinct incoming and outgoing neighbors for both parties. Louvain uses undirected community sizes and a shared-community flag. Missing nodes have zero size and degree. A static graph avoids future edges but loses new relationships. The baseline includes log paid amount, currency and format indicators, bank, FX and self-transfer flags, prior 24-hour flow counts and log ratio, seven-day same-currency amount and prior pair count. Rolling histories exclude timestamp peers and include earlier unlabeled activity at scoring time. Isolation Forest fits only training baseline numeric inputs. No account IDs, dates or row positions enter the classifier.

Training-only means and sample deviations scale continuous features. Indicators stay binary. Extra input and batch normalization are disabled. Seed 42 samples 45,940 negatives plus all 2,297 training positives. The binary network uses 12 ReLU units, sigmoid output, He initialization, cross-entropy, L1 and AdaGrad. Each horizon is a fresh deterministic fit with latest weights and biases. Compare epochs 1, 4, 12, 32, 64 and 128 at .06 plus 32 at .125. Select maximum full-validation average precision per configuration with earliest epoch breaking ties. Choose maximum validation F1 across distinct scores and freeze that threshold. This estimates the best tested checkpoint only. Scores are uncalibrated.

[Validation grid](validation.csv) · [Sensitivity checks](sensitivity.csv) · [Full metrics and confusion counts](metrics.csv)

At epoch 32 with degree and Louvain, reducing negatives per positive from 20 to 5 to 1 lowered validation AP from 21.88% to 20.33% to 17.52%. The mean score rose from 2.37% to 10.55% against 0.112% observed prevalence. Seed 43 gave 19.55% AP at 20 negatives. A 24/12 network gave 25.10% and the heart failure rate of .125 gave 27.41% in separate probes. Only the rate was added to the common grid. One validation day and limited seeds leave uncertainty about generalization.
