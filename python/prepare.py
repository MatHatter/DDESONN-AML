"""Prepare full training statistics and compact column-major R inputs."""
import duckdb
import numpy as np
from pathlib import Path

out = Path('data/processed')
db = duckdb.connect()
db.execute("SET threads=4; SET memory_limit='5GB'")
db.execute("CREATE TABLE x AS FROM read_csv_auto('data/processed/model.csv')")
names = db.table('x').columns[3:]
assert len(names) == len(set(names)) and 'iso' in names
(out/'names.txt').write_text('\n'.join(names)+'\n')
for label, predicate in [('train','d<=7'),('valid','d=8'),('test','d>=9')]:
    data = db.sql('SELECT * FROM x WHERE '+predicate+' ORDER BY d,id').fetchnumpy()
    print(label, len(data['id']), sum(data['y']))
    with (out/(label+'.bin')).open('wb') as f:
        for k in ['id','d','y']+names:
            assert not np.ma.is_masked(data[k]) and np.isfinite(data[k]).all()
            data[k].astype('<f8').tofile(f)
