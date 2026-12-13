# Historical network comparison

The control is the frozen 53-feature enhanced model in [the matched benchmark](keras_metrics.csv). Each candidate appends one group or all four. The original graph, behavior, transaction and anomaly inputs stay unchanged. The script verifies their input hashes first.

| Group | Additional inputs |
|---|---|
| Leiden | Sizes of both account communities and whether they match. Fit once using igraph modularity on the first two days of undirected, distinct, non-self ACH links. Unknown accounts have size zero and never match. |
| Multi-hop | Count distinct origins reaching the sender through two earlier ACH transfers at most 24 hours apart. Report cumulative origins and those whose second transfer occurred within 24 hours or one hour. |
| Cycle | Does this payment close an earlier two-hop route back to its origin within one or seven days of the second transfer? All three accounts must differ. |
| Dynamic | Distinct recent ACH senders to the payer and recipients from the payee, how many of those relationships are new, and time since the latest inbound ACH. Flag similar amounts using 80–105% of a recent inbound transfer's paid amount in the same payment currency. |

Each minute is scored before the graph accepts that minute's non-self ACH transfers. Dynamic features use the latest payment per counterparty in six hours. The amount flag is a proxy and cannot establish that the same funds moved. New continuous inputs use log(1+x) and training-sample standardization. Indicators stay binary. These inputs summarize history for a dense network. They do not implement a graph neural network's learned edge updates.

## Design

Screen five DDESONN candidates using seed 42 validation average precision. Compare the leading graph candidate with the existing control, and run it with seeds 43 and 44 as well. Keras receives the selected feature matrix and exact initial parameters for each seed. No framework-specific retuning. Use 128 epochs, the existing 12-unit architecture and identical sampling and learning settings. Each fit gets its own validation F1 threshold. The frameworks can differ in dropout draws and numerical implementation. The recipe and feature selection used DDESONN, so this is a matched replication with that recipe. The test period has been inspected in previous studies.

Run `scripts/network.sh` after installing requirements.txt and completing [the Keras setup and baseline](README.md). The pipeline uses the prepared DuckDB database and frozen input files. Run artifacts stay under artifacts/network. [Validation screen](network_validation.csv) and [all scores and confusion counts](network_metrics.csv) contain the measurements.

## Results

Seed 42 validation average precision was 38.41% for the control, 38.91% for Leiden, 40.19% for multi-hop, 39.16% for cycles, 37.36% for dynamic features and 36.77% for all four together. Multi-hop won the screen. Single-seed differences can reflect changes in initialization when input width changes.

| Three-seed full test mean | Precision | Recall | F1 | Average precision |
|---|---:|---:|---:|---:|
| DDESONN control | 46.49% | 43.95% | 45.16% | 45.47% |
| DDESONN with multi-hop | 47.51% | 45.91% | 46.54% | 46.98% |
| Keras control | 43.21% | 40.80% | 41.87% | 39.61% |
| Keras with multi-hop | 53.44% | 38.24% | 44.08% | 41.57% |

On the same 56 inputs, DDESONN detected about 124 more positives per run and generated 262 more false alerts than Keras. DDESONN led on recall and F1 in every seed. Keras led on precision in every seed. Across 863,900 test rows, DDESONN gained 1.38 percentage points of F1 over its own control. On September 9–10 alone the gain was only 0.31 points. The unusual ACH-only tail matters. The difference does not establish a future performance guarantee.

[Paired changes](network_delta.csv) subtract each framework's own 53-input result for the same seed and window. Values are raw changes, with rates expressed as fractions. The [seed 42 checkpoint](network_hop.rds) stores the new input scales and fitted DDESONN parameters. The first 53 columns use the unchanged enhanced preprocessing.
