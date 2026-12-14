# Four graph feature groups added to the payment benchmark

We preserved the [80-input benchmark](../../benchmark/payment.md) and tested all four groups together. These are hand-engineered analogues of graph operations. They do not implement learned message passing or isolate the effect of each group.

For same-currency, non-self ACH transactions, only earlier minutes contribute. Other rows receive zero raw additions. For each sender's incoming peers and receiver's outgoing peers we summarize the opposite degree of those peers after log1p transformation. We use minimum, maximum, mean and population standard deviation. We multiply and divide the mean by log1p of peer count, returning zeros for empty neighborhoods. Reverse-direction summaries also measure the mean log degree of sender outgoing and receiver incoming peers. Directed pair histories track count, time since last transfer and change in log amount within currency, plus reverse count and elapsed time. Ties for last amount use original row order. Scaling uses the sampled training rows only.

Run `bash research/pna4/run.sh` from the repository root with the original payment and relationship artifacts, HI-Small database and environments available. The script expects a fresh artifacts/pna4 directory path. It reuses the original grid, seed initializations shared across frameworks, 48,237 training rows, three-seed averaging, 482,773 validation rows and 70% validation precision rule. Each framework has the same five settings and the same frozen relationship control. The saved 80-input winners are external comparisons. All test thresholds come from validation.

## Full test results

| Model | Original F1 | New F1 | Precision | Recall | Change in F1 |
|---|---:|---:|---:|---:|---:|
| DDESONN | 67.72% | 68.87% | 77.44% | 62.01% | +1.15 points |
| Keras | 63.29% | 65.46% | 78.54% | 56.11% | +2.17 points |

DDESONN kept 24 units, rate 0.125 and 64 epochs. Keras changed from 24 units and 64 epochs to 12 units and 128 epochs at rate 0.06. With its original settings held fixed, Keras F1 fell 0.10 points. At the same 24 units, rate 0.125 and 64 epochs, DDESONN scored 68.87% and Keras scored 62.75%.

Both new winners had lower validation recall than the original winners (DDESONN 49.17% to 48.05%, Keras 46.75% to 43.60%). The 863,900 test rows have been examined before. Treat these gains as retrospective and retain the original benchmark pending a fresh time window.

See [paired differences](comparison.csv), [validation](validation.csv) and [test metrics](test.csv). The primary rows use ensemble, floor70, chosen TRUE and full for test. Independent checks reconciled original columns and labels, ensemble confusion counts and full-split average precision.
