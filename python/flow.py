from pathlib import Path
import duckdb
import numpy as np

db = duckdb.connect('data/processed/hi.duckdb', read_only=True)
db.execute("SET threads=4; SET memory_limit='7GB'")
db.execute(Path('python/flow.sql').read_text())
out = Path('artifacts/flow')
out.mkdir(exist_ok=True, parents=True)
for tag, predicate in [('train','d<=7'),('valid','d=8'),('test','d>=9')]:
    data = db.sql(f'SELECT * EXCLUDE(d) FROM flow WHERE {predicate} ORDER BY d,id').fetchnumpy()
    (out/'names.txt').write_text('\n'.join(data)+'\n')
    with (out/(tag+'.bin')).open('wb') as f:
        for v in data.values():
            assert not np.ma.is_masked(v) and np.isfinite(v).all()
            v.astype('<f8').tofile(f)
