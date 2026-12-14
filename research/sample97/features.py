from pathlib import Path
import duckdb
import numpy as np
from python import network, relationships, payment
from research.pna4 import features as pna

out = Path('artifacts/sample97')
ids = np.fromfile(out/'train.meta').reshape(3,-1)[0].astype(int)
assert len(set(ids)) == len(ids) == 140117
blocks = [np.fromfile(out/'base.x').reshape(53,-1)]
db = duckdb.connect('data/processed/hi.duckdb',read_only=True)
db.execute('SET threads=3')
edges = db.sql("""SELECT DISTINCT least(src,dst),greatest(src,dst)
    FROM tx WHERE fmt='ACH' AND src<>dst AND ts<'2022-09-03' ORDER BY 1,2""").fetchall()
for name, module, width, condition in [
    ('network',network,14,''),
    ('relationships',relationships,14," AND fmt='ACH'"),
    ('payment',payment,10," AND fmt='ACH' AND currency=received"),
    ('pna4',pna,19," AND fmt='ACH' AND currency=received AND src<>dst")]:
    print(name,flush=True)
    flag = "fmt='ACH'," if module is network else ''
    cur = db.execute(f"""SELECT id,date_diff('minute',timestamp '2022-09-01',ts),
        src,dst,{flag}paid,currency FROM tx WHERE ts<'2022-09-08' {condition} ORDER BY ts,id""")
    rows = (r for batch in iter(lambda:cur.fetchmany(50000),[]) for r in batch)
    data = np.zeros((5078346,width))
    if module is network:
        network.generate(rows,network.partition(edges),data)
        x = np.log1p(data[ids,3:6])
        old = x[:48237]
        blocks.append(((x-old.mean(0))/old.std(0,ddof=1)).T)
    else:
        module.generate(rows,data)
        x = data[ids] if module is pna else np.log1p(data[ids])
        scale = np.load(f'artifacts/{name}/scale.npz')
        blocks.append(((x-scale['mean'])/scale['sd']).T[:17])
    del data
x = np.vstack(blocks)
assert np.isfinite(x).all()
old = np.fromfile('artifacts/tune97/train.x').reshape(97,-1)
np.testing.assert_allclose(x[:,:48237], old, atol=1e-10,rtol=1e-10)
x[:,:48237] = old
x.tofile(out/'train.x')
