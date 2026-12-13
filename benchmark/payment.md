# Increasing recall at a 70% precision target

## Protocol

Run `scripts/payment.sh` after [the relationship study](relationships.md). Its 70-input models remain the frozen control. New models append ten same-currency ACH history features to those exact rows. They compare payment amounts with receipts and onward payments, count peers over 48 hours and activity over 12 hours, and identify new collection and distribution relationships. They use the paid amount as a proxy for flow. Only strictly earlier minutes enter the history. Same-account and currency-conversion transactions are excluded from this additional history. The extra columns use log(1+x) and training-sample scaling.

Each framework gets five new settings on 80 inputs, each repeated with seeds 42–44. At 64 epochs, cross hidden widths 12 and 24 with learning rates 0.06 and 0.125. Also repeat the prior 12-unit, 0.06, 128-epoch recipe. Identical sampled rows, starting weights and biases, and nominal optimizer, dropout and weighting settings are shared. Random dropout masks and numeric implementations can differ. No settings were added based on test results.

Average the three seed scores per framework and recipe. Select thresholds on all 482,773 validation transactions, grouping exact score ties. The primary rule maximizes recall with at least 70% observed precision and favors fewer alerts for equal recall. If no nonempty set qualifies, omit that rule for that fit. Each framework independently selects its highest qualifying ensemble recall, breaking ties by precision then average precision. Candidates include the control. The original validation F1 rule is shown for context. Individual fits are recorded separately from the ensemble.

Both frameworks score the full 863,900 test transactions for the control, the unchanged recipe with new features and each framework's winning recipe. Validation determines all thresholds and winners. Compare identical keys for a matched recipe. Compare the chosen rows for an equal search budget. The validation target cannot guarantee precision on future days. Earlier studies examined the test period, so the results are retrospective.

[Validation grid](payment_validation.csv) and [test metrics](payment_test.csv) include confusion counts, precision, recall, specificity, false-positive rate, accuracy, F1, average precision, trapezoidal PR-AUC and ROC-AUC.

## Results

Both winners used 24 hidden units and 64 epochs. DDESONN selected a learning rate of 0.125 (72.01% validation precision and 49.17% recall). Keras selected 0.06 (70.79% and 46.75%). The table uses the validation precision rule and three-seed ensembles throughout.

| Inputs, units, rate, epochs | DDESONN test precision | DDESONN test recall | Keras test precision | Keras test recall |
|---|---:|---:|---:|---:|
| 70, 12, 0.06, 128 | 76.96% | 57.42% | 71.60% | 54.62% |
| 80, 12, 0.06, 128 | 76.83% | 60.52% | 73.18% | 55.56% |
| 80, 24, 0.125, 64 | 77.89% | 59.90% | 72.24% | 52.02% |
| 80, 24, 0.06, 64 | 76.02% | 59.03% | 71.75% | 56.61% |

Under the same rule the DDESONN winner caught 965 cases with 274 false alerts, versus 925 and 277 for the control. The untuned 80-input recipe caught ten more than the winner but was not selected on validation. The earlier 70-input F1 ensemble caught 980 at 70.50% precision. The new winner gave up 15 detections and avoided 136 false alerts relative to that alternative. The earlier 70.51% precision and 58.78% recall were averages of separate fits with F1 cutoffs.

On September 9–10 alone the winners reached 66.42% precision and 47.18% recall for DDESONN, 56.89% and 44.04% for Keras. Neither reached 70% precision in this period. The unusual final days lift pooled metrics. Assess stability on new forward windows before treating 70% as operationally reliable.
