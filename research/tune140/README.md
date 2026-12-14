# DDESONN tuning with 140,117 training transactions

From the repository root in the existing R environment run

```sh
mkdir artifacts/tune140
OPENBLAS_NUM_THREADS=1 Rscript research/tune140/train.R
OPENBLAS_NUM_THREADS=1 Rscript research/tune140/report.R
```

Use the original 97 scaled inputs from sample97 and tune97. September 3–7
training includes all 2,297 positives and 137,820 sampled negatives. Each
configuration uses the same three DDESONN starts (42–44) and averages their
scores as in the original benchmark. No predictions from other methods enter
training or scoring. Reuse the prior 24-unit, 0.125, 128-epoch control.
The training script resumes completed jobs in the same artifact directory.

For each configuration select the threshold maximizing recall at 70% or
higher precision on all September 8 rows, preferring fewer alerts for ties.
Rank by validation F1 with average precision then fewer false alerts as
tie breakers. Lock one configuration and cutoff before evaluating September
9–18. The search is limited to the listed grid. The test period has been
examined in earlier experiments, so the comparison is retrospective.
