#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
root="$PWD/artifacts/graph_benchmark"
work="$root/paper"
upstream="$root/upstream"
python="$PWD/.venv/bin/python"
mkdir -p "$work/Small_HI"
if [[ ! -d $upstream/.git ]]; then
    git clone https://github.com/IBM/Multi-GNN.git "$upstream"
fi
git -C "$upstream" checkout --detach 252b0252afca109d1d216c411c59ff70753b25fc
if [[ ! -d $root/deps/torch ]]; then
    "$python" -m pip install --target "$root/deps" torch==2.7.1 --index-url https://download.pytorch.org/whl/cpu
fi
if [[ ! -d $root/deps/torch_geometric ]]; then
    "$python" -m pip install --target "$root/deps" torch-geometric==2.6.1
fi
if [[ ! -d $root/deps/pyg_lib ]]; then
    "$python" -m pip install --target "$root/deps" --no-deps --only-binary=:all: pyg-lib==0.5.0+pt27cpu -f https://data.pyg.org/whl/torch-2.7.0+cpu.html
fi
if [[ ! -d $root/official-deps/pandas || ! -d $root/official-deps/wandb ]]; then
    "$python" -m pip install --target "$root/official-deps" pandas wandb
fi
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4 TZ=UTC
if [[ ! -s $work/Small_HI/formatted_transactions.csv ]]; then
    "$python" -m pip install --target "$work/formatter" --no-deps datatable
    mkdir -p "$work/formatting"
    ln -sfn "$PWD/data/raw/HI-Small_Trans.csv" "$work/formatting/HI-Small_Trans.csv"
    PYTHONPATH="$work/formatter" "$python" "$upstream/format_kaggle_files.py" "$work/formatting/HI-Small_Trans.csv"
    mv "$work/formatting/formatted_transactions.csv" "$work/Small_HI/formatted_transactions.csv"
fi
export PYTHONPATH="$root/deps:$root/official-deps"
"$python" -u research/graph_benchmark/paper_run.py --work "$work" --upstream "$upstream" "$@"
# The runner logs the output directory. Use paper_metrics.py on that completed
# directory to export the full-test operational comparison.
