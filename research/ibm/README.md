# HI-Small under the Multi-GNN evaluation protocol

This is a separate dense-network comparison. It follows the [AAAI paper](https://arxiv.org/abs/2306.11586) and [IBM/Multi-GNN at 252b025](https://github.com/IBM/Multi-GNN/tree/252b0252afca109d1d216c411c59ff70753b25fc). It does not reproduce the GIN or PNA architectures. The paper's Table 4 gives 0.07% illicit for AML Small HI. The Kaggle file used here contains 5,177 of 5,078,345 (0.102%). We cannot confirm an identical data release. Published F1 scores are contextual references only.

## Results

Test percentages below are means of five separate runs per row. The F1 spread is one sample standard deviation in percentage points. All models used six hidden ReLU units and zero dropout in the final runs.

| Recipe selected by | Framework | Precision | Recall | F1 ± SD | Average precision |
|---|---|---:|---:|---:|---:|
| DDESONN | DDESONN | 3.08 | 54.41 | 5.81 ± 0.98 | 3.91 |
| DDESONN | Keras | 2.89 | 57.69 | 5.47 ± 1.12 | 4.08 |
| Keras | DDESONN | 3.58 | 53.38 | 6.71 ± 0.70 | 6.28 |
| Keras | Keras | 3.39 | 50.85 | 6.36 ± 0.33 | 4.93 |

DDESONN selected learning rate 0.012 and positive weight 150. Keras selected 0.0107310241 and 105. Keras had higher mean F1 under independent selection. DDESONN had slightly higher mean F1 within both matched recipes. The small differences and seed variability do not establish a consistent framework advantage. The selected DDESONN model averaged 29,011 false alerts and Keras averaged 23,394. Both had poor precision.

The previous 67.72% DDESONN F1 came from an 80-input ensemble with different sampling, preprocessing, validation dates and threshold selection. This study changes multiple factors together and cannot isolate the cause of the gap. Neither comparison establishes parity with the paper's Multi-PNA result.

## Data and features

The [IBM formatter](https://github.com/IBM/Multi-GNN/blob/252b0252afca109d1d216c411c59ff70753b25fc/format_kaggle_files.py) and [data loader](https://github.com/IBM/Multi-GNN/blob/252b0252afca109d1d216c411c59ff70753b25fc/data_loading.py) use elapsed seconds, received amount rounded to six decimals, received currency and payment format. Category codes follow raw order of first appearance, with receiving then paying currency sharing a dictionary. Training covers every category. The two additional [port numbers](https://github.com/IBM/Multi-GNN/blob/252b0252afca109d1d216c411c59ff70753b25fc/data_util.py) are zero-based positions of each partner in the receiver's incoming and sender's outgoing partner lists, ordered by first contact. Repeated partners retain their number. Bank and account strings identify endpoints only. No ID, target, engineered AML inputs or learned neighborhood embeddings enter the six dense inputs.

IBM uses approximate 60/20/20 chronological splits. We minimize the maximum relative share error over whole-day boundary pairs from the earliest timestamp. This reproduces the code's objective, rather than slicing the row count into exact percentages. Each split includes all transactions in its interval. We independently verified raw labels and unique IDs.

| September 2022 | Transactions | Positive |
|---|---:|---:|
| Training, 1–6 | 3,248,921 | 2,530 |
| Validation, 7–8 | 965,524 | 1,036 |
| Test, 9–18 | 863,900 | 1,611 |

Port numbering carries earlier interactions forward through each successive window. Equal timestamps use original row order for deterministic tie breaking. IBM uses NumPy sorting within nodes, which can order ties differently. The project requires training-only preprocessing. IBM normalizes each cumulative snapshot separately, whereas here the training means and sample standard deviations apply unchanged throughout. Inputs are float32. R promotes them to doubles and Keras uses float32.

## Selection and scoring

The paper uses two rounds of random search, five final seeds and minority F1. The [IBM training code](https://github.com/IBM/Multi-GNN/blob/252b0252afca109d1d216c411c59ff70753b25fc/training.py) uses Adam and weighted cross-entropy. The [evaluation code](https://github.com/IBM/Multi-GNN/blob/252b0252afca109d1d216c411c59ff70753b25fc/train_util.py) chooses the larger class output. Our equivalent binary rule flags scores strictly above 0.5, with no threshold optimization. No top-k limit or ensemble averaging is used.

Each framework receives six broad and four narrower candidates using search seed 71. We vary width, rate, dropout and positive class weight with a fixed single hidden ReLU layer. Both frameworks see every training row in the same shuffled batches of 8,192, including the final partial batch. Loss weights are divided by their sum per batch. DDESONN 7.5.21 supplies the native member forward/backward pass, prediction and Adam updates. The R driver handles batching and checkpointing. Keras uses JAX with the same initial parameters up to dtype conversion. Dropout and optimizer implementations can differ.

These are dense-model adaptations. The search uses three epochs per candidate and a broader range of positive weights than IBM's GNN settings. The first candidate uses the repository PNA weight ratio. The four refinements perturb the two frameworks' leading broad recipes. Each framework selects its highest validation F1. The final comparison runs each selected recipe in both frameworks with seeds 1–5, up to 100 epochs and a four-epoch patience limit. The earliest maximal validation F1 checkpoint determines each run's test predictions. We report arithmetic means and sample standard deviations across seeds. The published graph networks can aggregate neighboring edges in cumulative graphs, which the dense networks cannot. The previously examined holdout is retrospective.

## Reproduce

Start with the repository's R setup, Python requirements, [isolated Keras environment](../../benchmark/README.md) and the original HI-Small_Trans.csv in data/raw. From the repository root run `research/ibm/run.sh`. Intermediate matrices, shuffles and checkpoints stay under ignored artifacts/ibm. The runner writes only this study's reports and artifacts.

[Validation histories](curves.csv) · [Per-seed metrics and confusion counts](metrics.csv) · [Five-run means and sample standard deviations](summary.csv)

The recipe column names the framework that selected the hyperparameters. The method column names the framework performing the fit. The report checks each reloaded checkpoint against its recorded validation counts. A second implementation in R verifies every metric.
