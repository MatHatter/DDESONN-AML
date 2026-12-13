# Recovery findings and experiment design

The recovered code fits a toy network only. The transaction file, engineered features, 380-epoch checkpoints and prediction files were absent. The reported validation average precision of 10–18% and test average precision of 0.87% remain unverified.

## Historical checks

The uploaded daily CSV matched the packaged workbook data byte for byte. Counts by September 2022 window follow.

| Dates | Transactions | Labeled | Rate |
| --- | ---: | ---: | ---: |
| 1–18 | 5,078,345 | 5,177 | 0.102% |
| 8 | 482,773 | 539 | 0.112% |
| 9–10 | 862,792 | 956 | 0.111% |
| 11–18 | 1,108 | 655 | 59.116% |

September 8 matches the reported validation size. September 9–10 matches the reported test positive count. These matches suggest possible boundaries but cannot confirm them. The late change warrants checking dataset generation and coverage. It cannot explain a drop on September 9–10 if those were the test dates. Include all later transactions in a new chronological holdout and report daily breakdowns alongside totals.

## Transfer from the heart failure benchmark

The [1,000-seed benchmark](https://github.com/MatHatter/DDESONN/blob/57af71cf7b8be5448baa202949447b258b57b53c/vignettes/heart-failure-standard-adagrad-1000-seeds.Rmd) used training means, sample SDs and a training maximum absolute divisor. Its binary network used 64 and 32 hidden units, ReLU then ReLU then sigmoid, He scale 1.04349, AdaGrad .125, L1 .00028, dropout .1 and class weights 2/1. It retained the first best validation accuracy at .5 over 360 epochs. Overlapping predictors across splits limit transfer of its accuracy. Check the installed 7.5.21 wrapper for extra scaling before copying the native 7.3.0 setup.

Predicting every transaction as legitimate yields 99.898% accuracy and zero recall here. Average precision measures how well positives rank across thresholds. Use [evaluate_binary](../R/evaluate.R) on every score in each split. It reports stepwise average precision separately from trapezoidal PR-AUC, plus ROC-AUC and threshold metrics including all four confusion counts.

## Next experiment

1. Record raw source version, license, hash, timestamps and split boundaries. Check duplicates and account overlap. Fit encoders and scaling on training only. Compare log amounts by currency and inspect outliers.
2. Keep transaction, payment, currency and strictly prior behavioral features in every run. Cross degree, Louvain and Isolation Forest on/off for eight DDESONN configurations. Use prior graph snapshots and training-only anomaly fits. Test that future events cannot change earlier features.
3. Compare full training with sampled negatives at fixed seeds 42 and 43. Record inclusion rates and class weights. Sampling can inflate risk scores. Check calibration on natural frequencies and compare payment mix, new accounts and feature ranges by day.
4. Compare smaller networks with the heart architecture and vary learning rate and regularization on validation only. Save weights and biases at the earliest maximum full-validation average precision per configuration. Inspect loss and validation curves before extending training.
5. Freeze the decision rule on validation before scoring the entire test window. Store seeds, transformations, thresholds, versions, timings and metrics in ignored artifacts. Keep historical labels distinct from predicted alerts.
