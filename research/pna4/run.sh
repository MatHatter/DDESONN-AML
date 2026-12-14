#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
if [[ -f /workspace/.ddesonn/activate ]]; then source /workspace/.ddesonn/activate; fi
export MATCH_DIR=artifacts/pna4 OPENBLAS_NUM_THREADS=1
d=$MATCH_DIR
if [[ ${1:-} != prepared ]]; then
    mkdir "$d"
    .venv/bin/python research/pna4/features.py
fi
.venv/bin/python -m research.pna4.check_inputs
# Isolate all outputs and include both original winners for matched comparisons.
for f in R/payment_*.R; do
    sed -e 's|R/payment_|artifacts/pna4/payment_|g' -e 's|artifacts/payment"|artifacts/pna4"|g' \
        -e 's|benchmark/payment_|research/pna4/|g' \
        -e 's/grid$key\[1\],v$key/grid$key[1],"h24-r0.125-e64","h24-r0.060-e64",v$key/' \
        "$f" > "$d/${f##*/}"
done
sed -e 's|artifacts/payment|artifacts/pna4|g' -e 's|benchmark/payment_|research/pna4/|g' \
    -e 's/(80,n)/(99,n)/' tests/payment_metrics.py > "$d/check.py"
keras=artifacts/keras-env/bin/python
Rscript "$d/payment_train.R" > "$d/train.log" 2>&1 &
worker=$!
until [[ -s $d/grid.csv ]]; do kill -0 "$worker"; sleep 1; done
GRID_PHASE=valid "$keras" python/keras_match.py > "$d/keras.log" 2>&1
wait "$worker"
Rscript "$d/payment_select.R"
Rscript "$d/payment_predict.R"
GRID_PHASE=test "$keras" python/keras_match.py
Rscript "$d/payment_report.R"
.venv/bin/python "$d/check.py"
.venv/bin/python research/pna4/compare.py
