#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ -f /workspace/.ddesonn/activate ]]; then
    source /workspace/.ddesonn/activate
fi
export OPENBLAS_NUM_THREADS=1
mkdir -p data/processed artifacts
.venv/bin/python tests/history.py
.venv/bin/python python/audit.py
.venv/bin/python python/features.py
.venv/bin/python python/prepare.py
Rscript R/experiment.R
Rscript R/experiment.R extend
Rscript R/sensitivity.R
Rscript R/experiment.R rate
Rscript R/report.R
.venv/bin/python tests/report.py
Rscript R/verify.R
.venv/bin/python tests/verify_metrics.py
