# AML model comparison

Open `index.html` locally with `data.js` alongside it. The comparison uses the same 863,900 test transactions for all 11 model configurations. It complements the existing AML Overview Tableau workbook. `model-daily.csv` is the Tableau-ready source at one row per date and model configuration.

Use the model slider to update the historical labels, alerts and caught transactions. Use the two date sliders to select an inclusive period. Edit expected benefit and review cost to compare modeled net value per calendar day against each reference. The assumed benefit includes any probability that review would lead to successful intervention. Default values of $500 and $25 are illustrative. The average comparison weights each displayed alternative configuration equally.

For Tableau, connect the daily CSV and add a continuous date range filter. Use a model parameter for the focused metrics so the comparison table can still show all configurations. Define Net Value as `SUM([caught])*[Expected Benefit]-SUM([alerts])*[Review Cost]` and Net per Day as `[Net Value]/COUNTD([date])`. Precision is `SUM([caught])/SUM([alerts])` for nonzero alert counts. Recall is `SUM([caught])/SUM([labeled])` for nonzero labeled counts.

Regenerate from the repository root with `OPENBLAS_NUM_THREADS=1 PYTHONPATH=artifacts/stack/deps .venv/bin/python tableau/comparison/export.py`. The export reconciles detections and false alerts against the saved experiment results. Logistic regression and XGBoost scores are replayed using the original settings. The autoencoder emits zero alerts under its frozen validation policy. Published model scores are excluded because individual predictions on these rows are unavailable.
