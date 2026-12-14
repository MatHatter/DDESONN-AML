#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
export OPENBLAS_NUM_THREADS=1
work=artifacts/graph_benchmark
upstream="$work/upstream"
mkdir -p "$work"
if [[ ! -d $upstream/.git ]]; then
    git clone https://github.com/IBM/Multi-GNN.git "$upstream"
fi
git -C "$upstream" checkout --detach 252b0252afca109d1d216c411c59ff70753b25fc
if [[ ! -d $work/deps/torch_geometric ]]; then
    .venv/bin/python -m pip install --target "$work/deps" torch==2.7.1 --index-url https://download.pytorch.org/whl/cpu
    .venv/bin/python -m pip install --target "$work/deps" torch-geometric==2.6.1
fi
export PYTHONPATH="$work/deps"
if [[ ! -s $work/test.npz ]]; then
    .venv/bin/python research/graph_benchmark/prepare.py
fi
epochs=${1:-3}
seed=${2:-42}
completed=()
for variant in multi-pna-eu multi-pna gin; do
    run="$variant-s$seed-e$epochs"
    if [[ ! -s $work/$run/metrics.csv || ! -s $work/$run/model.pt ]]; then
        .venv/bin/python research/graph_benchmark/train.py "$variant" --upstream "$upstream" --epochs "$epochs" --seed "$seed"
    fi
    completed+=("$run")
done
.venv/bin/python research/graph_benchmark/compare.py "${completed[@]}"
