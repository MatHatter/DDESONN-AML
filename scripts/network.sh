#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ -f /workspace/.ddesonn/activate ]]; then
    source /workspace/.ddesonn/activate
fi
export OPENBLAS_NUM_THREADS=1
mkdir -p artifacts/network
sha256sum -c benchmark/keras_inputs.sha256
.venv/bin/python -m tests.network
.venv/bin/python python/network.py
Rscript R/network.R
Rscript R/network_score.R
MATCH_DIR=artifacts/network artifacts/keras-env/bin/python python/keras_match.py
Rscript R/keras_compare.R network
.venv/bin/python tests/keras_metrics.py network
Rscript R/network_delta.R
