# More legitimate transactions for DDESONN

Compare the saved tuned 97-feature run with a single fixed larger sample.
Keep all original rows and add a uniform sample without replacement of
91,880 previously unused negatives from September 3–7. This changes both
training volume and the class ratio (20 to 60 negatives per positive).
It cannot isolate their separate effects. The sample still omits some negatives.

Keep the original training transforms, 24 hidden units, Adagrad rate 0.125,
128 epochs and seeds 42–44. Average the three DDESONN scores as before.
For each run freeze the cutoff giving maximum recall at 70% or higher
precision on September 8, preferring fewer alerts for ties. Score every row
on September 9–18. This is a retrospective comparison on a previously
examined test period. The precision floor only applies on validation.

From the project root with the existing processed data, feature scalers,
benchmark and tune97 artifacts, in the project's R and Python environments:

```sh
mkdir artifacts/sample97
Rscript research/sample97/base.R
PYTHONPATH=. .venv/bin/python research/sample97/features.py
OPENBLAS_NUM_THREADS=1 Rscript research/sample97/run.R
```

The feature check compares every original training value with the saved
matrix before retaining those rows byte for byte. Results are proportions.

## 120 negatives per positive

After the run above, execute `bash research/sample97/expand.sh` once from the
project root. This adds 137,820 previously unused negatives to the 140,117
rows, preserving the original feature scaling and prior training examples.
The script stores the expanded run separately in artifacts/sample120 and
writes comparison.csv for all three sample sizes using the same cutoff rule.
The model settings stay fixed so this comparison does not retune epochs.

## Matched XGBoost feature comparison

After keras.sh, run `bash research/sample97/xgb140.sh` from the project root
with the existing artifacts/stack/deps environment. It creates a separate
artifacts/xgb140 directory. The two existing 97-input results are retained.
Both 98-input runs use the same starting weights within each seed, 24 hidden
units, 128 epochs and Adagrad at 0.125. The input dimension changes the
initialization between 97 and 98 inputs. No settings were retuned.

As in research/stack, train a fresh XGBoost model for each training day
using only earlier training days. Exclude the training-window Isolation
Forest score from the tree inputs. Standardize the tree score using available
training scores, filling day one with zero after scaling. Fit the tree on
all 140,117 training rows to score validation and test. Both neural networks
keep all original 97 columns and receive the same extra score.

The report four-models140.csv contains full validation and test results
with separate validation-selected thresholds. check140.py verifies the
unchanged inputs and counts alerts from the saved predictions for all four.
