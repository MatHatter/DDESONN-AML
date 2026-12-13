#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
if [[ -f /workspace/.ddesonn/activate ]]; then
    source /workspace/.ddesonn/activate
fi
export OPENBLAS_NUM_THREADS=1
d=artifacts/engineered80
mkdir "$d"
py=.venv/bin/python
keras=artifacts/keras-env/bin/python
for step in sql_inputs events assemble check drivers; do
    "$py" -m "research.engineered80.$step"
done
Rscript "$d/train.R" final
cp "$d/final.csv" "$d/both.csv"
"$keras" "$d/fit_keras.py" both
Rscript "$d/predict.R"
"$keras" "$d/fit_keras.py" predict
"$py" "$d/report.py"
Rscript "$d/verify.R"
"$py" -m research.engineered80.compare
