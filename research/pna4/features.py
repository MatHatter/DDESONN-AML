from itertools import groupby
from math import log1p, sqrt
from pathlib import Path
import shutil
import duckdb
import numpy as np

names=[side+'_'+stat for side in ('sender_in','receiver_out')
       for stat in ('min','max','mean','sd','amplified','attenuated')]
names+=['edge_count','edge_age','edge_amount_change','reverse_count','reverse_age',
        'sender_out_peer_in','receiver_in_peer_out']

def summary(peers,adj):
    if not peers:
        return (0,)*6
    v=[log1p(len(adj.get(k,()))) for k in peers]
    m=sum(v)/len(v)
    scale=log1p(len(v))
    return min(v),max(v),m,sqrt(sum((x-m)**2 for x in v)/len(v)),m*scale,m/scale

def generate(rows,data):
    incoming,outgoing,edges={},{},{}
    for t,group in groupby(rows,key=lambda r:r[1]):
        batch=list(group)
        for i,_,a,b,amount,c in batch:
            n,last,paid=edges.get((a,b,c),(0,t,amount))
            rev,back,_=edges.get((b,a,c),(0,t,amount))
            data[i]=(*summary(incoming.get(a),outgoing),*summary(outgoing.get(b),incoming),
                     log1p(n),log1p(t-last),log1p(amount)-log1p(paid),log1p(rev),log1p(t-back),
                     summary(outgoing.get(a),incoming)[2],summary(incoming.get(b),outgoing)[2])
        for _,_,a,b,amount,c in batch:
            incoming.setdefault(b,set()).add(a)
            outgoing.setdefault(a,set()).add(b)
            k=(a,b,c)
            edges[k]=(edges.get(k,(0,))[0]+1,t,amount)

if __name__=='__main__':
    out=Path('artifacts/pna4')
    base=Path('artifacts/payment')
    db=duckdb.connect('data/processed/hi.duckdb',read_only=True)
    cur=db.execute("""SELECT id,date_diff('minute',timestamp '2022-09-01',ts),
        src,dst,paid,currency FROM tx WHERE fmt='ACH' AND currency=received AND src<>dst ORDER BY ts,id""")
    data=np.zeros((5078346,len(names)))
    generate((r for batch in iter(lambda:cur.fetchmany(50000),[]) for r in batch),data)
    (out/'columns.txt').write_text((base/'columns.txt').read_text()+'\n'.join(names)+'\n')
    for tag in ('train','valid','test'):
        shutil.copyfile(base/(tag+'.meta'),out/(tag+'.meta'))
        ids=np.fromfile(out/(tag+'.meta'),'<f8').reshape(3,-1)[0].astype(int)
        x=data[ids]
        if tag=='train':
            mean,sd=x.mean(0),x.std(0,ddof=1)
            print(sd,flush=True)
            assert (sd>0).all()
            np.savez(out/'scale.npz',mean=mean,sd=sd)
        with (out/(tag+'.x')).open('wb') as f:
            with (base/(tag+'.x')).open('rb') as src:
                shutil.copyfileobj(src,f)
            ((x-mean)/sd).T.astype('<f8').tofile(f)
