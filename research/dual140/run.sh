#!/bin/bash
set -eo pipefail
cd "$(dirname "$0")/../.."
.venv/bin/python research/dual140/assemble.py
sed 's/(140117,98)/(140117,99)/' research/combo140/run.sh > artifacts/combo140/dual-run.sh
bash artifacts/combo140/dual-run.sh dual140
.venv/bin/python research/dual140/check.py
