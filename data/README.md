# Local data

The setup script creates three ignored directories.

- `raw/` holds immutable, licensed source files.
- `processed/` holds derived features and splits.
- `synthetic/` holds generated research samples.

Keep models, logs, exports and Tableau extracts in the ignored top-level artifacts directory. Keep credentials outside the repository. Review Git status before sharing changes. Use public synthetic datasets for this project and exclude private customer records.
