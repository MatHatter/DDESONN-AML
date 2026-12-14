# Matched additional features on HI-Small

From the repository root, use the sample97 and keras140 inputs and the
saved DDESONN, Keras and xgb140 benchmarks. Use the project Python and R
environments with CatBoost 1.2.10 and LightGBM 4.7.0 available in
artifacts/combo140/deps. Run in a fresh output directory.

```sh
mkdir -p artifacts/combo140
bash research/combo140/run.sh logistic catboost lightgbm forest autoencoder
source /workspace/.ddesonn/activate
OPENBLAS_NUM_THREADS=1 Rscript research/combo140/pair.R
.venv/bin/python research/combo140/report.py
```

Each network keeps all 97 original features and adds one score. A fresh
auxiliary model is trained on earlier training days for each day after
September 3, omitting the training-window Isolation Forest input. The
first day gets zero after standardizing the scores on the remaining
training days. Validation and test features come from the auxiliary model
fit on September 3–7. Supervised models weight positives twice. The
autoencoder learns from legitimate rows and supplies log-transformed
reconstruction error. Logistic regression and the autoencoder refit
their scaling for each fold.

All runs use the same 140,117 rows, 24 hidden units, Adagrad at 0.125,
128 epochs and three starts (42–44). Each pair shares initialization.
The 97- and 98-input networks have different initial weight dimensions.
The separate joint prediction uses the two saved 97-input networks.
Choose the DDESONN weight from 25%, 50%, 75% by validation F1, breaking
ties by average precision. No neural network settings were retuned.

Use the highest recall with at least 70% precision on September 8
(482,773 rows), preferring fewer alerts for ties, then freeze each
cutoff for September 9–18 (863,900 rows). The tables include all
configurations, with only the selected joint prediction included in
test.csv. These are retrospective comparisons on a repeatedly examined
period. Confirm any apparent advantage on new dates before deployment.
