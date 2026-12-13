#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
if [[ -f /workspace/.ddesonn/activate ]]; then source /workspace/.ddesonn/activate; fi
export OPENBLAS_NUM_THREADS=1
root=artifacts/subsets
mkdir -p "$root"
for i in {1..14}; do
  export MATCH_DIR="$root/$i"
  d=$MATCH_DIR
  if [[ -f $d/done ]]; then continue; fi
  echo "Starting $i"
  .venv/bin/python research/subsets/prepare.py "$i"
  sed -e "s|artifacts/payment|$d|g" -e '/^grid$key <-/a grid <- subset(grid,key=="h24-r0.125-e64")' R/payment_grid.R > "$d/grid.R"
  for step in train predict; do
    sed "s|R/payment_grid.R|$d/grid.R|" R/payment_$step.R > "$d/$step.R"
  done
  echo h24-r0.125-e64 > "$d/test_keys.txt"
  Rscript "$d/train.R" > "$d/train.log" 2>&1 &
  pid=$!
  until [[ -s $d/grid.csv ]]; do kill -0 "$pid"; sleep 1; done
  for phase in valid test; do
    GRID_PHASE=$phase artifacts/keras-env/bin/python python/keras_match.py >> "$d/keras.log" 2>&1
  done
  wait "$pid"
  Rscript "$d/predict.R"
  touch "$d/done"
  .venv/bin/python -c 'import os,pathlib; [p.unlink() for p in pathlib.Path(os.environ["MATCH_DIR"]).glob("*.x")]'
done
Rscript research/subsets/report.R
.venv/bin/python research/subsets/check.py
