#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ -f /workspace/.ddesonn/activate ]]; then
    source /workspace/.ddesonn/activate
fi
export MATCH_DIR=artifacts/payment OPENBLAS_NUM_THREADS=1
.venv/bin/python -m tests.payment
.venv/bin/python python/payment.py
Rscript tests/payment_threshold.R
Rscript R/payment_train.R
GRID_PHASE=valid artifacts/keras-env/bin/python python/keras_match.py
Rscript R/payment_select.R
Rscript R/payment_predict.R
GRID_PHASE=test artifacts/keras-env/bin/python python/keras_match.py
Rscript R/payment_report.R
.venv/bin/python tests/payment_metrics.py
