#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
if [[ -f /workspace/.ddesonn/activate ]]; then
    source /workspace/.ddesonn/activate
fi
export OPENBLAS_NUM_THREADS=1
work=research/ibm
py=.venv/bin/python
keras=artifacts/keras-env/bin/python
$py "$work/prepare.py"
$py "$work/check.py"
for phase in wide narrow final; do
    bash "$work/stage.sh" "$phase"
done
$py "$work/cross.py"
Rscript "$work/train.R" DDESONN-cross
$keras "$work/fit_keras.py" Keras-cross
Rscript "$work/predict.R"
$keras "$work/fit_keras.py" predict
$py "$work/report.py"
Rscript "$work/verify.R"
