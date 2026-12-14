"""Swap the validation-selected recipes without changing seeds or starting weights."""
import csv
from pathlib import Path
root=Path('artifacts/ibm')
with (root/'final.csv').open() as f:
    rows=list(csv.DictReader(f))
for method in ('DDESONN','Keras'):
    with (root/(method+'-cross.csv')).open('w') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(row for row in rows if not row['id'].startswith(method))
