# Local data

The setup script creates three ignored directories.

- `raw/` holds immutable, licensed source files.
- `processed/` holds derived features and splits.
- `synthetic/` holds generated research samples.

Keep models, logs, exports and Tableau extracts in the ignored top-level artifacts directory. Keep credentials outside the repository. Review Git status before sharing changes. Use public synthetic datasets for this project and exclude private customer records.

## Published synthetic data

IBM AML-World HI-Small comes from [the Kaggle release](https://www.kaggle.com/datasets/ealtman2019/ibm-transactions-for-anti-money-laundering-aml) under [CDLA-Sharing 1.0](CDLA-Sharing-1.0.txt). The distributed synthetic extracts and enhanced data are shared on those terms. Changes include feature engineering, account encoding, historical summaries, model scores and selected investigation records. These are simulated accounts.

The original download and full training caches stay local. The graph pilot's formatted input is compressed in research/graph_benchmark/inputs. Use gzip -dc to recover the CSV. The smoke sample is separate. The official run script can also recreate the formatted input from the Kaggle download.
