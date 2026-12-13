# Precision at comparable recall

Keras generated fewer alerts in the previous multi-hop comparison. Each fit was allowed to maximize its own validation F1, so the resulting alert volumes and recalls differed. To check precision at similar recall, we also use the highest score cutoff capturing at least 42% of validation positives, close to the prior DDESONN mean validation recall of 41.06%. This targets 227 of 539 validation positives, including score ties. We freeze both rules before scoring the test window. Test recall can drift.

## Experiment

Run `scripts/relationships.sh` after [the network experiment](network.md). It retains the original 56 inputs and appends 14 ACH relationship features. They measure how many counterparties are new or returning over 48 hours, two-hour activity, first contacts between active accounts, reverse ACH links and similarly sized prior payments across peers. For the amount comparison we use the latest prior payment per peer, the same paid currency and a 10% tolerance. These are proxies for payment patterns. Non-ACH and self transfers receive zero raw values. We log-transform and scale only the new inputs using sampled training rows. Same-minute records stay invisible until the entire minute has been scored.

The same training rows, input values, initialization, network size, optimizer settings and 128 epochs apply to both frameworks. Dropout draws and numerical implementations differ. We also evaluate the arithmetic mean of all three seeds' scores for each framework, with thresholds fitted to those averaged validation scores. The ensemble costs three fits per framework. No test scores enter threshold selection.

[Complete results](relationships.csv) include both threshold rules, all 482,773 validation and 863,900 test transactions, the two test subperiods and every confusion count. The test window was examined in earlier studies, so changes are retrospective and need fresh confirmation.

## Findings

On the earlier multi-hop inputs Keras issued about 386 fewer alerts per run and caught 124 fewer positives. With both models capturing 227 of 539 validation positives, mean validation precision was 40.48% for DDESONN and 32.29% for Keras. Freezing these thresholds gave test precision of 46.09% versus 39.89% at 47.28% versus 48.04% recall. The earlier Keras precision lead depended on where the alert cutoffs fell.

The primary comparison retains the prior validation F1 rule. Results are means over seeds 42–44 on 863,900 transactions.

| Inputs and framework | Precision | Recall | F1 | Average precision |
|---|---:|---:|---:|---:|
| Multi-hop DDESONN | 47.51% | 45.91% | 46.54% | 46.98% |
| Multi-hop Keras | 53.44% | 38.24% | 44.08% | 41.57% |
| Relationships DDESONN | 70.51% | 58.78% | 64.03% | 64.46% |
| Relationships Keras | 68.55% | 53.69% | 60.18% | 60.85% |

DDESONN caught 207 more positives and generated 427 fewer false alerts per run on average relative to its own control. Precision and recall increased for all three seeds. On September 9–10 alone, mean precision rose from 31.28% to 55.27% and recall from 37.76% to 45.12%. The later ACH-only period raises pooled scores.

For the three-model DDESONN ensemble, validation F1 selection gave 980 true and 410 false alerts (70.50% precision, 60.83% recall). The 42% validation recall rule gave 893 true and 223 false alerts (80.02% precision, 55.43% recall). That extra precision cost 87 detections. The latter rule produced 68.77% precision and 42.15% recall on September 9–10 alone. Treat it as a tradeoff, not a free gain.
