# Graph model comparison on the AML test rows

This first CPU pilot uses IBM's GINE and PNA modules from commit `252b0252afca109d1d216c411c59ff70753b25fc` and the repository's GIN and PNA starting settings. The PNA variants use distinct forward and reverse convolution weights. The EU variant also updates both context-edge and target-edge representations with IBM's edge MLP. GIN omits reverse passing and edge updates.

The pilot adapts the graph training to the local comparison. It uses two hops with up to three recent earlier-day edges per direction at each hop, a constant account feature, and time, log amount and one-hot payment fields. It scores targets separately from message edges. It omits ports and ego IDs. The paper uses different sampling, input features and training search. This is a three-epoch, single-seed architecture pilot on our data and cannot establish the graph models' ceiling.

## Data and evaluation

The supervised rows match the existing 97-feature study by transaction ID and label. Earlier transactions provide unlabeled graph context. Training-period transactions determine feature scaling and degree histograms. Neighborhoods use strictly earlier days, including earlier observed test days during test inference. Full validation average precision chooses the checkpoint. The original operational rule maximizes validation recall with at least 70% precision. If nothing qualifies, the policy emits zero alerts. The cutoff stays fixed for the 863,900 test rows. DDESONN and the other existing models retain their own training recipes.

The scoring script saves every test transaction ID and score. The comparison independently checks saved confusion counts and joins USD payment amounts by ID. USD value flagged sums the original paid amounts of labeled laundering transactions that cross the frozen threshold. The dataset does not measure recoveries or avoided losses.

Run `bash research/graph_benchmark/run.sh 3 42` after preparing the local HI-Small DuckDB and 97-feature split artifacts. Use a new seed or epoch count for additional runs. Predictions and checkpoints save under `artifacts/graph_benchmark`.

## Paper protocol reproduction

`bash research/graph_benchmark/run_paper.sh` uses IBM's formatter, loaders, model factory, and reverse-relation conversion. It enables port numbering, ego IDs, reverse message passing, and edge updates, with 100 neighbors per hop, batch size 8,192, 100 epochs, and the released PNA settings. The first run uses seed 1. The paper reports a mean across five seeds and does not publish the precise run artifacts for our data release. Four further seeds can be run with `--seed`. Epochs are checkpointed for restart. The public repository's chronological snapshots and per-snapshot normalization are used for this reproduction.

The runner selects the checkpoint by validation argmax F1 and records the coverage of the upstream seed-edge evaluation. It sets inference mode during evaluation and defers test scoring until validation selection is complete. It also saves full ID-aligned scores, adding any target edges omitted by the sampler during that separate pass. Use `.venv/bin/python research/graph_benchmark/paper_metrics.py artifacts/graph_benchmark/paper/seed-1-batch-8192` to compare argmax and the 70% validation precision rule on our exact dashboard test rows. The operational rule is calibrated on our September 8 validation subset. The graph protocol permits unlabeled test-window graph context, which should be disclosed in any operational comparison.

The wrapper uses a PyTorch/PyG annotation compatibility fix and speeds up port enumeration by converting tensors to lists before looping. The port outputs were checked against the upstream implementation with tied timestamps. Model forward, backward, and full-row inference were tested on a small sample before the full run.
