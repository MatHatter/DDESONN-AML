"""Reuse the original historical SQL, including the two former warmup days."""
from pathlib import Path
import duckdb

out=Path('artifacts/engineered80')
db=duckdb.connect('data/processed/hi.duckdb',read_only=True)
db.execute("SET threads=3; SET memory_limit='5GB'; SET temp_directory='artifacts/engineered80/spill'")
db.execute("CREATE TEMP TABLE graph AS FROM read_csv_auto('data/processed/graph.csv')")
history=Path('python/history.sql').read_text()
# Existing behavior counts cover every row. Recompute the rest of the base inputs.
history='CREATE TEMP TABLE base80 AS'+history.split('CREATE OR REPLACE TABLE features AS')[1]
db.execute(history.replace("WHERE ts>='2022-09-03' ORDER BY ts,id",""))
print('base ready',flush=True)
flow=Path('python/flow.sql').read_text()
db.execute(flow.replace("WHERE h.ts >= '2022-09-03'",''))
print('flow ready',flush=True)
names=Path('research/engineered80/columns.txt').read_text().splitlines()
cols=['b.id','b.y']
for name in names[:53]:
    if name.startswith(('fmt_','currency_')):
        key,value=name.split('_',1)
        value=value.replace('_',' ')
        assert value.replace(' ','').isalnum()
        cols.append(f"""(b.{key}='{value}')::int AS "{name}" """)
    elif name!='iso':
        cols.append(('b.' if name in names[:35] else 'f.')+name)
db.execute(f"""COPY (SELECT {','.join(cols)} FROM base80 b JOIN flow f USING(id)
   ORDER BY b.id) TO '{out}/base.parquet' (FORMAT PARQUET)""")
