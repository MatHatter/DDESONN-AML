# Connected AML portfolio

Open [the packaged Tableau workbook](../AML-Portfolio-Connected.twbx) in Tableau Desktop. The workbook is the supplied Desktop version, including its embedded data. The six files in [data](data) are exact copies for review. Editing a copy in Git does not refresh a packaged workbook.

## Follow a payment into the dashboard

1. [audit.py](../../python/audit.py) checks the original HI-Small file and loads transaction IDs, dates, historical labels, paid amounts and currencies into DuckDB. [prepare.py](../../python/prepare.py) orders each split by day and ID.
2. [data.py](data.py) checks the test IDs, averages the three saved prediction runs per configuration, and applies the validation cutoff. A review alert is a score at or above that cutoff. A detected payment also has a historical laundering label.
3. [build.py](build.py) writes daily counts. [connected.py](connected.py) prepares the display tables. For September 9, DDESONN with logistic regression raised 403 alerts. Of those, 256 matched the 514 labeled payments. The other 147 alerts were false positives. Labeled USD payments detected totaled $61,356,173.19.

| Embedded CSV | Unit and use |
|---|---|
| [AML-model-daily](data/AML-model-daily.csv) | One row per model and day. Use this file for totals. Filter to one model before summing historical counts. |
| [rates](data/rates.csv) | Seven copies per model-day, one per display measure. Filter to one measure. Caught, alerts and labeled count detections, review alerts and historical labels. Dollars is usd_caught. |
| [HI-Small_daily](data/HI-Small_daily.csv) | Historical counts by date, payment format and currency. |
| [experiments](data/experiments.csv) | Input, network, validation or test period, day and counts. |
| [Cases](data/Cases.csv) | One row per alert or missed label for DDESONN with logistic regression. |
| [paths](data/paths.csv) | Sender review grid. Use distinct case IDs or a single measure. |

Pool counts before dividing. Precision is caught divided by alerts. Recall is caught divided by labeled. F1 is twice caught divided by the sum of alerts and labeled. USD detected excludes non-USD payments. It does not measure money saved.

## Verify the published file

From the repository root run `python3 tableau/portfolio/verify_dynamic.py`. The standard-library check compares packaged CSV bytes, counts and the 30 comparison formulas over 14,080 ordered model and date selections using SQLite. It cannot check Desktop layout.

## Rebuild the generated version

The following needs the project Python environment, processed DuckDB data and saved research runs. Follow the experiment READMEs for tune97, stack, sample97, combo140 and dual140. Run the sample97 Keras and XGBoost scripts after sample97. The full Multi-PNA reproduction was stopped and is not required.

```bash
mkdir -p artifacts/tableau
.venv/bin/python tableau/comparison/build_workbook.py --best-only
.venv/bin/python tableau/portfolio/build.py
.venv/bin/python tableau/portfolio/september.py
.venv/bin/python tableau/portfolio/dynamic.py
.venv/bin/python tableau/portfolio/connected.py
```

Intermediate workbooks stay under ignored artifacts/tableau. Desktop edits to the supplied file are preserved separately. The earlier comparison scripts and CSVs support the template build. Use the six portfolio CSVs for current reporting.

## Dollar recall and review capacity

Open **Compare two models**, then **Dollar recall** and **Review capacity**. All three share the model pair and test period. Only Custom reads the slider values. The historical calendar and full-period investigation examples keep their original scope.

Dollar recall is correctly alerted labeled USD divided by total labeled USD in the selection. Count recall includes all currencies. Neither estimates money recovered. Each heatmap cell uses the payment amount at the time of the transaction, with inclusive lower bounds and exclusive upper bounds. A blank means no labeled dollars in that cell.

The precision–recall curve groups tied scores at a common cutoff and displays a sample of the complete curve. The horizontal and vertical axes represent count recall and precision. The cumulative gains chart ranks all payments in the selected period by descending score, breaking ties by ascending transaction ID. A 5% workload rounds up to a whole payment. The ranking is retrospective, with no daily quota. Do not use the test curves to choose production cutoffs.

To refresh from the repository root with the original score files, database and Python dependencies available, run these commands in order.

```sh
python tableau/portfolio/risk_data.py
python tableau/portfolio/risk_views.py
python tableau/portfolio/verify_dynamic.py
```

The packaged risk.csv contains one set of results per model and contiguous test window. Period = 100 × first September day + last September day. Filter to one period, model and chart before aggregating. Never sum across overlapping periods. The original scores and raw payments are not required to open the workbook.
