#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ -f /workspace/.ddesonn/activate ]]; then
    source /workspace/.ddesonn/activate
fi
export OPENBLAS_NUM_THREADS=1
mkdir -p artifacts/keras
Rscript R/keras_inputs.R
sha256sum -c benchmark/keras_inputs.sha256
Rscript R/keras_reference.R
artifacts/keras-env/bin/python python/keras_match.py
Rscript R/keras_compare.R
.venv/bin/python tests/keras_metrics.py
