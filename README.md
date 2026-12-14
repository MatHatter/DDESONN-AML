# DDESONN-AML

## Connected Tableau portfolio

[Download the packaged workbook](tableau/AML-Portfolio-Connected.twbx) or [inspect its six CSVs](tableau/portfolio/data).
The [data guide](tableau/portfolio/README.md) explains each field and the checks you can run without retraining.

| Study | Code and results |
|---|---|
| Matched 97-feature tuning and XGBoost | [Tuning](research/tune97) · [Stacking](research/stack) |
| Training volume and retuning | [Sample sizes](research/sample97/comparison.csv) · [Validation](research/tune140/validation.csv) · [Test](research/tune140/test.csv) |
| Additional model scores | [Single scores](research/combo140/test.csv) · [Logistic and forest together](research/dual140/comparison.csv) |
| Further experiments | [Graph pilots](research/graph_benchmark) · [Score combinations](research/blend) · [Run records](research/run-records) |

The highest observed September 9–18 F1 was 72.58% for DDESONN with a logistic regression input.
The 72.55% Keras result used logistic regression and random forest inputs.
These exploratory results share a repeatedly examined test window. September 9–10 accounts for 99.87% of its payments.
Flagged USD is the value of labeled payments sent to review. Actual savings are unknown.

## Model benchmark

Run `scripts/benchmark.sh` to replay the original validation winner. See the [frozen benchmark and paired feature comparison](benchmark/README.md) for changes across seeds.

Can prior payment behavior and account relationships improve DDESONN detection of synthetic laundering labels on later transactions?

This independent research project uses [DDESONN](https://github.com/MatHatter/DDESONN) through its installed R API. Keep all application work here. The production package checkout is outside the project.

## Run Phase 1

From this repository on the prepared cloud machine, run

```bash
./scripts/check.sh
```

The script activates the cloud R environment when present, creates a local Python virtual environment and runs the tests. No dataset download or API credentials are needed. Python uses only the standard library.

For another machine, use Bash, Python 3.12 with venv and R 4.5.0. In a dedicated R library with the remotes package available, install the tested source revision once.

```r
remotes::install_github("MatHatter/DDESONN@57af71cf7b8be5448baa202949447b258b57b53c",
                        dependencies = NA, upgrade = "never")
```

The test enforces DDESONN 7.5.21 via [DDESONN.version](DDESONN.version). Transitive R packages are supplied by the environment and may vary across machines.

## What the check proves

[Python](python/synthetic.py) generates 100 hourly events using seed 42. A toy rule assigns labels so we can verify the data exchange. [R](R/toy_model.R) fits a small binary network on the first 80 events and scores the final 20 using only amount and interbank status. The [tests](tests/) check ordering, class coverage, probability bounds, variation and repeatability.

A passing run ends with `20 reproducible holdout scores`. This verifies the software integration. The artificial labels provide no evidence of AML detection quality.

See the [research roadmap](docs/roadmap.md) and [data handling guide](data/README.md).

## Historical overview

Open [AML-Overview.twb](tableau/AML-Overview.twb) in Tableau Desktop with its adjacent Data directory intact. Blue marks show historical observations. Orange and red are reserved for future review alerts and high-risk predictions. The included daily counts are aggregated from [IBM AML-World HI-Small](https://www.kaggle.com/datasets/ealtman2019/ibm-transactions-for-anti-money-laundering-aml). The connected portfolio also includes synthetic account identifiers for case review.

See the [chronological experiment](docs/experiment.md) for eight DDESONN configurations, full validation and test metrics, and reproduction steps. The [recovery notes](docs/roadmap.md) describe the earlier session.

## Published protocol comparison

The [separate Multi-GNN protocol study](research/ibm/README.md) reports both dense frameworks across five seeds and two matched recipes.
