#!/bin/bash
set -eo pipefail
cd "$(dirname "$0")/../.."
if [[ -f /workspace/.ddesonn/activate ]]; then source /workspace/.ddesonn/activate; fi
export OPENBLAS_NUM_THREADS=1
d=artifacts/sample120
mkdir "$d"
sed -e 's|artifacts/sample97|artifacts/sample120|g;s|artifacts/tune97/train.meta|artifacts/sample97/train.meta|;s/48237/140117/g;s/40\*2297/60*2297/' research/sample97/base.R > "$d/base.R"
sed -e 's|artifacts/sample97|artifacts/sample120|g;s/140117/277937/g;s/48237/140117/g;s/old = x.*140117./old = x[:48237]/;s|artifacts/tune97/train.x|artifacts/sample97/train.x|' research/sample97/features.py > "$d/features.py"
sed -e 's|artifacts/sample97|artifacts/sample120|g;s/140117/277937/g;s|c(ref,"artifacts/sample120")|c(ref,"artifacts/sample97","artifacts/sample120")|;s|/results.csv|/comparison.csv|' research/sample97/run.R > "$d/run.R"
Rscript "$d/base.R"
PYTHONPATH=. .venv/bin/python "$d/features.py"
Rscript "$d/run.R"
