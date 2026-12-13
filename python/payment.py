"""Prior ACH payment history. Compare amounts only in the same currency."""
from collections import defaultdict, deque
from itertools import groupby
from pathlib import Path
import duckdb
import numpy as np

names = ['in_match','in_total_match','out_total_match','in_peers','out_peers',
         'recent_pair','recent_inbound','recent_outbound','first_collection','first_split']

def history(store, key, time):
    q = store.get(key)
    if q is None:
        return ()
    while q and q[0][0] < time-2880:
        q.popleft()
    return q

def generate(events, x):
    incoming, outgoing = defaultdict(deque), defaultdict(deque)
    for time,rows in groupby(events,key=lambda row:row[1]):
        batch = []
        for i,_,a,b,p,c in rows:
            if a==b:
                continue
            if time>=2880:
                inc = history(incoming,(a,c),time)
                out = history(outgoing,(a,c),time)
                col = history(incoming,(b,c),time)
                send = history(outgoing,(b,c),time)
                u = [q for _,peer,q in inc if peer!=b]
                v = [q for _,peer,q in send if peer!=a]
                x[i] = (any(.85*q<=p<=1.02*q for q in u),
                        bool(u) and .75*sum(u)<=p<=1.05*sum(u),
                        bool(v) and .75*p<=sum(v)<=1.05*p,
                        len(set(peer for _,peer,_ in inc)),len(set(peer for _,peer,_ in send)),
                        any(peer==b for _,peer,_ in out),
                        sum(t>=time-720 for t,_,_ in inc),sum(t>=time-720 for t,_,_ in send),
                        bool(col) and all(peer!=a for _,peer,_ in col) and not send,
                        bool(out) and all(peer!=b for _,peer,_ in out) and not inc)
            batch.append((a,b,p,c))
        for a,b,p,c in batch:
            outgoing[a,c].append((time,b,p))
            incoming[b,c].append((time,a,p))

if __name__=='__main__':
    db=duckdb.connect('data/processed/hi.duckdb',read_only=True)
    cursor=db.execute("""SELECT id,date_diff('minute',timestamp '2022-09-01',ts),
        src,dst,paid,currency FROM tx WHERE fmt='ACH' AND currency=received ORDER BY ts,id""")
    data=np.zeros((5078346,len(names)))
    generate((r for batch in iter(lambda:cursor.fetchmany(50000),[]) for r in batch),data)
    base=Path('artifacts/relationships')
    out=Path('artifacts/payment')
    out.mkdir(exist_ok=True)
    (out/'columns.txt').write_text((base/'columns.txt').read_text()+'\n'.join(names)+'\n')
    for tag in ('train','valid','test'):
        meta=np.fromfile(base/(tag+'.meta'),dtype='<f8').reshape(3,-1)
        meta.tofile(out/(tag+'.meta'))
        x=np.log1p(data[meta[0].astype(int)])
        if tag=='train':
            mean=x.mean(0)
            sd=x.std(0,ddof=1)
            assert (sd>0).all()
            np.savez(out/'scale.npz',mean=mean,sd=sd)
        with (out/(tag+'.x')).open('wb') as f:
            original=np.fromfile(base/(tag+'.x'),dtype='<f8')
            assert original.size==len(x)*70
            original.tofile(f)
            ((x-mean)/sd).T.astype('<f8').tofile(f)
