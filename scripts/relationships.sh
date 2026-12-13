#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ -f /workspace/.ddesonn/activate ]]; then
    source /workspace/.ddesonn/activate
fi
export OPENBLAS_NUM_THREADS=1 MATCH_DIR=artifacts/relationships
mkdir -p "$MATCH_DIR"
.venv/bin/python -m tests.relationships
.venv/bin/python python/relationships.py
Rscript R/keras_reference.R
artifacts/keras-env/bin/python python/keras_match.py
Rscript R/relationships.R
.venv/bin/python tests/relationships_metrics.py
