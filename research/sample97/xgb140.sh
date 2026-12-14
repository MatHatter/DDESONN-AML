#!/bin/bash
set -eo pipefail
cd "$(dirname "$0")/../.."
if [[ -f /workspace/.ddesonn/activate ]]; then source /workspace/.ddesonn/activate; fi
export OPENBLAS_NUM_THREADS=1 MATCH_DIR=artifacts/xgb140
d=$MATCH_DIR
mkdir "$d"
# Reuse the chronological tree feature without rerunning unrelated baselines.
sed -e 's|artifacts/tune97|artifacts/keras140|;s|artifacts/stack|artifacts/xgb140|;s/48237/140117/' \
    -e '/^    results=\[\]/,/^    # The original/d' research/stack/baselines.py > "$d/feature.py"
PYTHONPATH=artifacts/stack/deps .venv/bin/python "$d/feature.py"
sed -e "s|artifacts/payment|$d|" \
    -e '/^grid <- expand/,/^grid <- rbind/c\grid <- data.frame(seed=42:44,hidden=24L,rate=.125,epochs=128L)' R/payment_grid.R > "$d/grid.R"
for step in train predict; do
    sed "s|R/payment_grid.R|$d/grid.R|;s/48237/140117/g" "R/payment_$step.R" > "$d/$step.R"
done
echo h24-r0.125-e128 > "$d/test_keys.txt"
sed 's/(48237,width)/(140117,98)/' python/keras_match.py > "$d/match.py"
sed 's|artifacts/keras140|artifacts/xgb140|;s|research/sample97/keras140.csv|artifacts/xgb140/results.csv|' research/sample97/compare.R > "$d/compare.R"
Rscript "$d/train.R" &
pid=$!
until [[ -s $d/grid.csv ]]; do kill -0 "$pid"; sleep 1; done
GRID_PHASE=valid artifacts/keras-env/bin/python "$d/match.py"
wait "$pid"
Rscript "$d/compare.R" valid
Rscript "$d/predict.R"
GRID_PHASE=test artifacts/keras-env/bin/python "$d/match.py"
Rscript "$d/compare.R" test
.venv/bin/python research/sample97/check140.py
