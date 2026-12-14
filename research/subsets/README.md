# All 16 combinations of four graph feature groups

[Validation](validation.csv) and [test](test.csv) contain all 32 ensembles per split. The original 80 inputs are always present. Letters refer to the [19 engineered features](../pna4/features.py).

* A adds minimum, maximum, mean and standard deviation of neighboring account connectivity in two directions.
* E adds five payment relationship features including reverse transfers, time gaps and amount change.
* D adds four degree-scaled means. They can be calculated without including the unscaled means as model inputs.
* R adds two reverse neighborhood means. Removing R still leaves directional information in other groups.

Run `bash research/subsets/run.sh` after the payment and pna4 studies. The two endpoints reuse saved predictions. The other 14 combinations each train three seeds (42–44) in each framework using the original training code, shared starting parameters within each pair, 48,237 sampled rows, 24 hidden units, learning rate 0.125 and 64 epochs. Width changes can affect initialization across combinations. The fixed settings reproduce DDESONN's 68.87% run. The separately tuned Keras benchmark of 65.46% used different settings and remains unchanged.

We average three scores per transaction and maximize recall at 70% or greater precision on all 482,773 validation transactions. Equal recall favors higher precision then average precision across combinations. Both frameworks selected the original 80 features. The selected models reached 67.72% and 60.48% test F1 for DDESONN and Keras respectively. Thresholds stay fixed across all 863,900 test transactions. Independent Python checks reconcile every threshold and metric.

## Exploratory observations

| Highest observed test F1 | Groups | Precision | Recall | F1 |
|---|---|---:|---:|---:|
| DDESONN | AED | 79.54% | 62.26% | 69.85% |
| Keras | ED | 75.06% | 55.49% | 63.81% |

DDESONN with AED caught 1,003 laundering transactions with 258 false alerts. All four groups caught 999 with 291 false alerts. AED had 47.87% validation recall versus 49.17% for the original model. Choosing the largest test score after comparing combinations can overstate future performance. Keep the historical benchmarks and confirm on new transactions.

[Pairs](pairs.csv) show percentage-point changes from adding one group with all other groups fixed. [Effects](effects.csv) averages the eight changes per group and counts positive F1 changes. E was the only group with positive mean F1 changes for both models on both splits. D helped on test but declined on validation. The pairs share data and are descriptive.
