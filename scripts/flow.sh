#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ -f /workspace/.ddesonn/activate ]]; then
    source /workspace/.ddesonn/activate
fi
export OPENBLAS_NUM_THREADS=1
scripts/benchmark.sh
.venv/bin/python tests/flow.py
.venv/bin/python python/flow.py
Rscript R/flow_train.R
Rscript R/flow_report.R
.venv/bin/python tests/flow_metrics.py
