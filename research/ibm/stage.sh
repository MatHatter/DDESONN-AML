#!/usr/bin/env bash
set -euo pipefail
stage=$1
dir=artifacts/ibm
.venv/bin/python research/ibm/search.py "$stage"
Rscript research/ibm/train.R "$stage" > "$dir/$stage.log" 2>&1
artifacts/keras-env/bin/python research/ibm/fit_keras.py "$stage" > "$dir/k-$stage.log" 2>&1
