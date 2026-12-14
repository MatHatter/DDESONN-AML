"""IBM Multi-GNN edge inputs with training-only normalization."""
import hashlib
import itertools
from pathlib import Path
import duckdb
import numpy as np

def split(days):
    totals = np.bincount(days)
    target = np.array([.6,.2,.2])
    def error(pair):
        i,j = pair
        counts = np.array([totals[:i].sum(),totals[i:j].sum(),totals[j:].sum()])
        return max(abs(counts / totals.sum() - target)/target)
    return min(itertools.combinations(range(len(totals)),2),key=error)

def ports(nodes, peers):
    # Rows arrive chronologically. Assign first-contact numbers within node.
    # Original file order breaks ties deterministically.
    result = np.empty(len(nodes),dtype=np.float32)
    order = np.argsort(nodes,kind='stable')
    previous = None
    for i in order:
        if nodes[i]!=previous:
            previous=nodes[i]
            mapping={}
        result[i]=mapping.setdefault(peers[i],len(mapping))
    return result

def main():
    raw=Path('data/raw/HI-Small_Trans.csv')
    with raw.open('rb') as f:
        assert hashlib.file_digest(f,'sha256').hexdigest()=='b19d39f515523373f991b689c07e11e7b0b95c17a2c27a87d91584ae16c5b040'
    out=Path('artifacts/ibm')
    out.mkdir(exist_ok=True,parents=True)
    db=duckdb.connect()
    db.execute("SET threads=4; SET memory_limit='5GB'")
    db.execute("""
    CREATE TABLE raw AS SELECT row_number() over() id,
      strptime("Timestamp",'%Y/%m/%d %H:%M') ts,
      "From Bank"||Account src,"To Bank"||Account_1 dst,
      round("Amount Received"::double,6)::float amount,
      "Receiving Currency" cur,"Payment Currency" paid,
      "Payment Format" fmt,"Is Laundering"::int y
    FROM read_csv('data/raw/HI-Small_Trans.csv',all_varchar=true);
    """)
    lo,hi=db.sql("select min(ts),max(ts) from raw").fetchall()[0]
    days=db.sql("select date_diff('second',min(ts) over(),ts)//86400 d from raw").fetchnumpy()['d']
    i,j=split(days)
    print(lo,hi,'split days',i,j,flush=True)
    db.execute(f"""
    CREATE TEMP TABLE train AS FROM raw WHERE ts<'{lo}'::timestamp + INTERVAL {i} DAY;
    CREATE TEMP TABLE currencies AS SELECT cur,row_number() over(order by min(idx))-1 code
      FROM (SELECT cur,id*2 idx FROM train UNION ALL SELECT paid,id*2+1 FROM train) GROUP BY cur;
    CREATE TEMP TABLE formats AS SELECT fmt,row_number() over(order by min(id))-1 code FROM train GROUP BY fmt;
    CREATE TEMP TABLE accounts AS SELECT a,row_number() over(order by min(idx))-1 node
      FROM (SELECT src a,id*2 idx FROM raw UNION ALL SELECT dst,id*2+1 FROM raw) GROUP BY a;
    """)
    data=db.sql("""SELECT id,date_diff('second',min(ts) over(),ts) stamp,
        amount,c.code currency,f.code fmt_code,s.node src,t.node dst,y
        FROM raw JOIN accounts s ON src=s.a JOIN accounts t ON dst=t.a
        JOIN currencies c USING(cur) JOIN formats f USING(fmt)
        ORDER BY ts,id""").fetchnumpy()
    assert len(data['id'])==5078345 and data['y'].sum()==5177
    db.close()
    a,b=data['src'],data['dst']
    x=np.column_stack([data[k] for k in ('stamp','amount','currency','fmt_code')]+
                      [ports(b,a),ports(a,b)]).astype(np.float32)
    left,right=np.searchsorted(data['stamp'],[86400*i,86400*j])
    mean=x[:left].mean(0,dtype=np.float64)
    std=x[:left].std(0,ddof=1,dtype=np.float64)
    std[std==0]=1
    np.savez(out/'scaler.npz',mean=mean,std=std)
    x=((x-mean)/std).astype('<f4')
    assert np.isfinite(x).all()
    for tag,l,r in [('train',0,left),('valid',left,right),('test',right,len(x))]:
        print(tag,l,r,r-l,data['y'][l:r].sum(),flush=True)
        x[l:r].T.tofile(out/(tag+'.x'))
        data['y'][l:r].astype('<i4').tofile(out/(tag+'.y'))
        data['id'][l:r].astype('<i4').tofile(out/(tag+'.id'))

if __name__=='__main__':
    main()
