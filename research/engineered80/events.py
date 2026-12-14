from itertools import groupby
from collections import defaultdict
from pathlib import Path
import numpy as np
import duckdb
from python import payment, relationships

out=Path('artifacts/engineered80')
n=5078346

def paths(rows,values):
    incoming,outgoing,routes=defaultdict(dict),defaultdict(set),defaultdict(dict)
    for time,batch in groupby(rows,key=lambda r:r[1]):
        pending=[]
        for i,_,a,b,ach in batch:
            if time<2880:
                values[i,:4]=(len(incoming.get(a,())),len(outgoing.get(a,())),
                              len(incoming.get(b,())),len(outgoing.get(b,())))
            prior=routes.get(a,{})
            values[i,4:]=(len(prior),sum(t>=time-1440 for t in prior.values()),
                           sum(t>=time-60 for t in prior.values()))
            if ach and a!=b:
                ancestors=[k for k,t in incoming.get(a,{}).items() if k!=b and t>=time-1440]
                pending.append((a,b,ancestors))
        for a,b,ancestors in pending:
            incoming[b][a]=time
            outgoing[a].add(b)
            for k in ancestors:
                routes[b][k]=time

if __name__=='__main__':
    db=duckdb.connect('data/processed/hi.duckdb',read_only=True)
    db.execute('set threads=2')
    def rows(fields,where='',offset=0):
        cursor=db.execute(f"""SELECT id,date_diff('minute',timestamp '2022-09-01',ts)+{offset},
            src,dst,{fields} FROM tx {where} ORDER BY ts,id""")
        return (r for batch in iter(lambda:cursor.fetchmany(50000),[]) for r in batch)
    a=np.zeros((n,7),dtype='float32')
    paths(rows("fmt='ACH'"),a)
    np.save(out/'paths.npy',np.log1p(a))
    del a
    for module,names,extra in [(relationships,relationships.columns,''),
                                (payment,payment.names,' AND currency=received')]:
        a=np.zeros((n,len(names)),dtype='float32')
        # Constant shift disables the old warmup guard without altering elapsed times.
        module.generate(rows('paid,currency',"WHERE fmt='ACH'"+extra,2880),a)
        np.save(out/(module.__name__.split('.')[-1]+'.npy'),np.log1p(a))
        del a
