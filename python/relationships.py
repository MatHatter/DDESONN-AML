"""Point-in-time ACH counterparty history for both ends of a payment."""
from collections import defaultdict
from itertools import groupby
from pathlib import Path
import duckdb
import numpy as np

columns = ['payer_new_peers','payee_new_peers','payer_repeat_peers','payee_repeat_peers',
           'payer_rapid','payee_rapid','payer_first_contact','payee_first_contact',
           'both_established','prior_reverse_ach','similar_split','similar_collection',
           'payer_inbound_new','payee_outbound_new']

def describe(peers, time, amount, currency):
    new = repeat = rapid = similar = 0
    for first,last,paid,cur in peers.values():
        if time-last <= 2880:
            new += first >= time-2880
            repeat += first < time-2880
            rapid += time-last <= 120
            similar += currency==cur and paid>0 and .9*paid<=amount<=1.1*paid
    return new,repeat,rapid,similar

def generate(rows, data):
    sent,received = defaultdict(dict),defaultdict(dict)
    for time,batch in groupby(rows,key=lambda r:r[1]):
        pending = []
        for i,_,a,b,p,c in batch:
            if a==b:
                continue
            if time>=2880:
                left,right = sent[a],received[b]
                u,r,h,s = describe(left,time,p,c)
                v,q,j,t = describe(right,time,p,c)
                fresh = b not in left
                data[i] = (u,v,r,q,h,j,fresh and bool(left),fresh and bool(right),
                           fresh and bool(left) and bool(right),a in sent[b],s,t,
                           sum(x[0]>=time-2880 for x in received[a].values()),
                           sum(x[0]>=time-2880 for x in sent[b].values()))
            pending.append((a,b,p,c))
        for a,b,p,c in pending:
            first = sent[a].get(b,(time,))[0]
            sent[a][b] = received[b][a] = (first,time,p,c)

if __name__=='__main__':
    db=duckdb.connect('data/processed/hi.duckdb',read_only=True)
    cursor=db.execute("""SELECT id,date_diff('minute',timestamp '2022-09-01',ts),
        src,dst,paid,currency FROM tx WHERE fmt='ACH' ORDER BY ts,id""")
    data=np.zeros((5078346,len(columns)))
    generate((r for batch in iter(lambda:cursor.fetchmany(50000),[]) for r in batch),data)
    base=Path('artifacts/network')
    out=Path('artifacts/relationships')
    (out/'columns.txt').write_text((base/'columns.txt').read_text()+'\n'.join(columns)+'\n')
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
            assert original.size==len(x)*56
            original.tofile(f)
            ((x-mean)/sd).T.astype('<f8').tofile(f)
