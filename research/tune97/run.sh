#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
if [[ -f /workspace/.ddesonn/activate ]]; then source /workspace/.ddesonn/activate; fi
export OPENBLAS_NUM_THREADS=1 MATCH_DIR=artifacts/tune97
d=$MATCH_DIR
mkdir "$d"
cmp artifacts/subsets/7/columns.txt <(head -97 artifacts/pna4/columns.txt)
cp artifacts/subsets/7/columns.txt "$d"
for tag in train valid test; do
  cmp artifacts/subsets/7/$tag.meta artifacts/pna4/$tag.meta
  cp artifacts/subsets/7/$tag.meta "$d"
  head -c $(( $(stat -c%s "$d/$tag.meta") / 3 * 97 )) artifacts/pna4/$tag.x > "$d/$tag.x"
done
cp artifacts/subsets/7/*.bin "$d"
sed -e "s|artifacts/payment|$d|" -e '/^grid <- expand/,/^grid <- rbind/c\grid <- expand.grid(seed=42:44,hidden=c(12L,24L),rate=c(.06,.125),epochs=c(64L,128L))\ngrid <- subset(grid,!(hidden==24L \& rate==.125 \& epochs==64L))\ngrid <- rbind(grid,data.frame(seed=42:44,hidden=32L,rate=.09,epochs=64L))' R/payment_grid.R > "$d/grid.R"
for step in train predict metrics; do
  sed "s|R/payment_grid.R|$d/grid.R|" R/payment_$step.R > "$d/$step.R"
done
Rscript "$d/train.R" > "$d/train.log" 2>&1 &
pid=$!
until [[ -s $d/grid.csv ]]; do kill -0 "$pid"; sleep 1; done
GRID_PHASE=valid artifacts/keras-env/bin/python python/keras_match.py > "$d/keras.log" 2>&1
wait "$pid"
Rscript research/tune97/report.R valid
if [[ -s $d/test_keys.txt ]]; then
Rscript "$d/predict.R"
GRID_PHASE=test artifacts/keras-env/bin/python python/keras_match.py
fi
Rscript research/tune97/report.R test
.venv/bin/python research/tune97/check.py
