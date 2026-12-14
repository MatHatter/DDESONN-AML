#!/bin/bash
set -eo pipefail
cd "$(dirname "$0")/../.."
if [[ -f /workspace/.ddesonn/activate ]]; then source /workspace/.ddesonn/activate; fi
export OPENBLAS_NUM_THREADS=1 MATCH_DIR=artifacts/keras140
d=$MATCH_DIR
mkdir "$d"
ln -s ../sample97/train.{meta,x} ../sample97/h24-r0.125-e128-{42,43,44}-DDESONN-{valid,test}.bin "$d/"
ln -s ../tune97/{valid,test}.{meta,x} ../tune97/columns.txt ../tune97/h24-r0.125-e128-{42,43,44}.init "$d/"
sed -n '1p;/h24-r0.125-e128/p' artifacts/tune97/grid.csv > "$d/grid.csv"
echo h24-r0.125-e128 > "$d/test_keys.txt"
sed 's/(48237,width)/(140117,97)/' python/keras_match.py > "$d/match.py"
for phase in valid test; do
  GRID_PHASE=$phase artifacts/keras-env/bin/python "$d/match.py"
  Rscript research/sample97/compare.R "$phase"
done
