#!/bin/bash
set -eo pipefail
cd "$(dirname "$0")/../.."
if [[ -f /workspace/.ddesonn/activate ]]; then source /workspace/.ddesonn/activate; fi
export OPENBLAS_NUM_THREADS=1
for name in "${@}"; do
  export MATCH_DIR=artifacts/combo140/$name
  d=$MATCH_DIR
  if [[ ! -f $d/columns.txt ]]; then
    mkdir -p "$d"
    PYTHONPATH=artifacts/combo140/deps .venv/bin/python research/combo140/features.py "$name"
  fi
  sed -e "s|artifacts/payment|$d|" \
    -e '/^grid <- expand/,/^grid <- rbind/c\grid <- data.frame(seed=42:44,hidden=24L,rate=.125,epochs=128L)' R/payment_grid.R > "$d/grid.R"
  for step in train predict; do
    sed "s|R/payment_grid.R|$d/grid.R|;s/48237/140117/g" "R/payment_$step.R" > "$d/$step.R"
  done
  echo h24-r0.125-e128 > "$d/test_keys.txt"
  sed 's/(48237,width)/(140117,98)/' python/keras_match.py > "$d/match.py"
  sed "s|artifacts/keras140|$d|;s|research/sample97/keras140.csv|$d/results.csv|" research/sample97/compare.R > "$d/compare.R"
  Rscript "$d/train.R" &
  pid=$!
  until [[ -s $d/grid.csv ]]; do kill -0 "$pid"; sleep 1; done
  GRID_PHASE=valid artifacts/keras-env/bin/python "$d/match.py"
  wait "$pid"
  Rscript "$d/compare.R" valid
  Rscript "$d/predict.R"
  GRID_PHASE=test artifacts/keras-env/bin/python "$d/match.py"
  Rscript "$d/compare.R" test
done
