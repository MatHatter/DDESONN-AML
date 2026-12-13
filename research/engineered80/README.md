# HI-Small with 80 engineered inputs

[Matched test results](results.md) compare each model with its own [six-input baseline](../ibm/README.md). The two rows within each settings group are the direct DDESONN versus Keras comparison. F1 balances alert precision and the fraction of laundering found. The change is in percentage points. SD measures variation across five initializations on the same transactions.

## Design

Both models use every transaction. We kept the earlier Multi-GNN-inspired chronological windows and original row IDs. September 1–6 provides 3,248,921 training rows, September 7–8 provides 965,524 validation rows and September 9–18 provides 863,900 test rows including 1,611 positives.

The [80 inputs](columns.txt) replace the six baseline inputs. We rebuilt histories for September 1–2 because the original payment benchmark used these days only as history. Earlier minutes supply behavioral and path features. Directed ACH degrees use earlier activity during those two days and the frozen two-day graph thereafter. Isolation Forest fits the first ten variables on the training split only. Training means and sample standard deviations apply to every split.

We froze the two settings from the previous search to measure the feature change. Both use six ReLU units, sigmoid output, Adam, weighted binary cross-entropy, batches of 8,192 and no dropout. The DDESONN settings use learning rate 0.012 and laundering weight 150. The Keras settings use 0.0107310241 and 105. Each pair shares initial parameters, epoch permutations and normalized batch weights. R uses double precision and Keras uses float32. Each run retains its earliest highest validation F1, stopping after four epochs without improvement or 100 epochs. Scores above 0.5 trigger alerts.

[Epoch history](curves.csv), [per-run metrics and confusion counts](metrics.csv) and [means and sample standard deviations](summary.csv) cover both frameworks. Average precision summarizes ranking across thresholds. Accuracy measures the fraction of all rows correctly classified at the fixed cutoff. PR-AUC uses trapezoidal integration.

This is a retrospective comparison. The older payment benchmark used other dates, negative sampling, ensembles and validation-selected cutoffs. The [published study](https://arxiv.org/abs/2306.11586) used graph networks and reports a different laundering rate. Its exact data release is unconfirmed. We also kept training-only scaling and reused prior settings instead of repeating the paper's search.

## Reproduce

From the repository root run `bash research/engineered80/run.sh` with an unused `artifacts/engineered80` directory path. This requires the previously prepared HI-Small database with behavior counts, graph.csv, the payment benchmark inputs and scales, relationship scales, the IBM split files, epoch permutations and final settings, plus the same R and Python environments as the six-input run. The driver generates isolated copies of the earlier training and reporting scripts. The checks verify all IDs and labels, historical features, scaling, epoch selection and independent R metric calculations.
