"""Reconcile HI-Small against Tableau and profile candidate time windows."""
from pathlib import Path
import hashlib
import duckdb

raw = Path('data/raw/HI-Small_Trans.csv')
if raw.with_suffix(".csv.kaggle-partial").exists():
    raise RuntimeError("Kaggle download incomplete")
with raw.open('rb') as f:
    digest = hashlib.file_digest(f, 'sha256').hexdigest()
    if digest != 'b19d39f515523373f991b689c07e11e7b0b95c17a2c27a87d91584ae16c5b040':
        raise ValueError(f'Unexpected HI-Small SHA256 {digest}')
db = duckdb.connect('data/processed/hi.duckdb')
db.execute("SET threads=4; SET memory_limit='6GB'")
db.execute("""
CREATE OR REPLACE TABLE tx AS
SELECT row_number() over () id, strptime("Timestamp", '%Y/%m/%d %H:%M') ts,
       "From Bank" || ':' || Account src, "To Bank" || ':' || Account_1 dst,
       "From Bank" <> "To Bank" interbank, "Amount Paid"::double paid,
       "Payment Currency" currency, "Receiving Currency" received,
       "Payment Format" fmt, "Is Laundering"::int y
FROM read_csv('data/raw/HI-Small_Trans.csv', all_varchar=true);
CREATE OR REPLACE TEMP TABLE daily AS
SELECT ts::date d, fmt, currency, count(*) n, sum(y) positives FROM tx GROUP BY ALL;
""")
diff = db.sql("""
WITH workbook AS (FROM read_csv_auto('tableau/Data/HI-Small_daily.csv'))
(SELECT * FROM daily EXCEPT ALL FROM workbook)
UNION ALL (FROM workbook EXCEPT ALL FROM daily)
""").fetchall()
if diff:
    raise ValueError(diff[:5])
print('All daily groups match')
print(db.sql("""
WITH first_seen AS (
 SELECT *, min(ts) over(partition by src) first_src,
 min(ts) over(partition by dst) first_dst FROM tx
)
SELECT day(ts) d, count(*) n, sum(y) labels,
 round(100*avg((src=dst)::int),2) self_pct,
 round(100*avg((fmt='ACH')::int),2) ach_pct,
 sum(y) filter(fmt='ACH') ach_labels,
 round(100*avg((first_src>=date_trunc('day',ts))::int),2) new_src_pct,
 round(100*avg((first_dst>=date_trunc('day',ts))::int),2) new_dst_pct,
 median(paid) filter(currency='US Dollar') usd_median
FROM first_seen GROUP BY d ORDER BY d
""").fetchall())
