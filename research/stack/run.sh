#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
if [[ -f /workspace/.ddesonn/activate ]]; then source /workspace/.ddesonn/activate; fi
export OPENBLAS_NUM_THREADS=1 MATCH_DIR=artifacts/stack
folder=$MATCH_DIR
mkdir -p "$folder"
if [[ ${1:-} != prepared ]]; then
    .venv/bin/python -m pip install --target "$folder/deps" --no-deps xgboost-cpu==3.4.1
    PYTHONPATH="$folder/deps" .venv/bin/python research/stack/baselines.py
fi
sed -e "s|artifacts/payment|$folder|" \
    -e '/^grid <- expand/,/^grid <- rbind/c\grid <- rbind(data.frame(seed=42:44,hidden=24L,rate=.125,epochs=128L),data.frame(seed=42:44,hidden=12L,rate=.06,epochs=128L))' \
    R/payment_grid.R > "$folder/grid.R"
for step in train predict metrics; do
    sed "s|R/payment_grid.R|$folder/grid.R|" "R/payment_$step.R" > "$folder/$step.R"
done
printf '%s\n' h24-r0.125-e128 h12-r0.060-e128 > "$folder/test_keys.txt"
Rscript "$folder/train.R" > "$folder/train.log" 2>&1 &
pid=$!
until [[ -s $folder/grid.csv ]]; do kill -0 "$pid"; sleep 1; done
GRID_PHASE=valid artifacts/keras-env/bin/python python/keras_match.py > "$folder/keras.log" 2>&1
wait "$pid"
Rscript research/stack/report.R valid
Rscript "$folder/predict.R"
GRID_PHASE=test artifacts/keras-env/bin/python python/keras_match.py >> "$folder/keras.log" 2>&1
Rscript research/stack/report.R test
.venv/bin/python research/stack/compare.py
PYTHONPATH="$folder/deps" .venv/bin/python research/stack/check.py
