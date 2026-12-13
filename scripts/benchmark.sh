#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
sha256sum -c benchmark/SHA256SUMS
if [[ -f /workspace/.ddesonn/activate ]]; then
    source /workspace/.ddesonn/activate
fi
export OPENBLAS_NUM_THREADS=1
Rscript R/replay.R
