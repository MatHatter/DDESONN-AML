#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ -f /workspace/.ddesonn/activate ]]; then
    source /workspace/.ddesonn/activate
fi
[[ -x .venv/bin/python ]] || python3 -m venv .venv
mkdir -p data/{raw,processed,synthetic} artifacts
.venv/bin/python -m unittest discover -s tests -v
fixture=$(mktemp)
trap 'rm -f "$fixture"' EXIT
.venv/bin/python python/synthetic.py > "$fixture"
Rscript --vanilla tests/smoke.R "$fixture"
Rscript --vanilla tests/evaluate.R
