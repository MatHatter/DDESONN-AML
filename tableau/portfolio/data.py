import csv,duckdb,numpy as np
from pathlib import Path
from collections import Counter,defaultdict
from decimal import Decimal
from zipfile import ZipFile
import io
def read(f):
    with open(f) as stream:return list(csv.DictReader(stream))
root=Path('artifacts')
base=root/'keras140'
ids,days,y=np.fromfile(base/'test.meta','<f8').reshape(3,-1).astype(int)
assert len(set(ids))==863900 and y.sum()==1611
cols=(base/'columns.txt').read_text().splitlines()
def iso(tag):
    return np.memmap(base/f'{tag}.x','<f8','r').reshape(97,-1)[cols.index('iso')]
anomaly=iso('test')>=np.quantile(iso('train'),.99)
db=duckdb.connect('data/processed/hi.duckdb',read_only=True)
usd={i:round(Decimal(str(p))*100) for i,p in db.execute("select id,paid from tx where ts>='2022-09-09' and currency='US Dollar' and y=1").fetchall()}
assert usd.keys()<=set(ids[y==1])
amount=np.array([usd.get(i,0) for i in ids],dtype='int64')
features={'logistic':'Logistic','forest':'RF','logistic + forest':'Logistic + RF','XGBoost':'XGBoost','lightgbm':'LightGBM','catboost':'CatBoost','autoencoder':'Autoencoder*','None':'standalone'}
def rows(tag):
    r=read('research/combo140/'+tag+'.csv')+[x for x in read('research/dual140/comparison.csv') if x['feature']=='logistic + forest' and x['tag']==tag]
    return sorted([x for x in r if (x['method'],x['feature'])!=('DDESONN','None')],key=lambda x:-float(x['f1']))
valid={(r['method'],r['feature']):r for r in rows('valid')}
models=rows('test')
def score(path,m):
    assert (path/'test.meta').read_bytes()==(base/'test.meta').read_bytes()
    return np.mean([np.fromfile(path/f'h24-r0.125-e128-{s}-{m}-test.bin','<f8') for s in (42,43,44)],axis=0,dtype=np.longdouble).astype(float)
daily=[]
for num,r in enumerate(models,1):
    m,f=r['method'],r['feature']
    path={'None':base,'XGBoost':root/'xgb140','logistic + forest':root/'combo140/dual140'}.get(f,root/'combo140'/f)
    p=(score(base,'DDESONN')+score(base,'Keras'))/2 if f=='50/50' else score(path,m)
    assert len(p)==len(y) and np.isfinite(p).all()
    a=p>=float(r['cutoff'])
    hit=a&(y==1)
    assert hit.sum()==int(r['tp']) and a.sum()-hit.sum()==int(r['fp'])
    if num==1: lead=a.copy(); prob=p.copy()
    r['name']=f'{num:02d}  '+(m if f=='50/50' else m+' + '+features[f] if f!='None' else 'Keras standalone')
    r['usd']=int(amount[a].sum())/100
    r['val']=float(valid[m,f]['f1'])
    for d in range(9,19):
        b=days==d
        total=amount[b].sum()
        caught=amount[a&b].sum()
        daily.append(dict(model=r['name'],date=f'2022-09-{d:02d}',transactions=b.sum(),labeled=y[b].sum(),caught=hit[b].sum(),alerts=a[b].sum(),false_alerts=(a&b&~hit).sum(),anomaly_count=anomaly[b].sum(),usd_labeled=total/100,usd_caught=caught/100,usd_missed=(total-caught)/100,usd_ddesonn=amount[b&lead].sum()/100,model_id=num,day=d))
assert len(daily)==160
lookup={int(ids[i]):i for i in np.where(lead|(y==1))[0]}
tx=db.execute("select id,ts,src,dst,paid,currency,fmt,y from tx where id in ("+','.join(map(str,lookup))+") order by ts,id").fetchall()
assert len(tx)==len(lookup)
network=defaultdict(list)
cases=[]
for j,(i,t,s,d,paid,cur,fmt,label) in enumerate(tx,1):
    k=lookup[i]
    assert y[k]==label and days[k]==t.day
    if lead[k]:network[s].append((d,label,i,j))
    cases.append(dict(case_id=j,identity=f'Transaction {i}   /   {t:%d %b %Y   %H:%M}',route=f'{s}   →   {d}',payment=f'{fmt}   /   {paid:,.2f} {cur}',history='Laundering label' if label else 'No laundering label',decision=('Review alert' if lead[k] else 'No alert')+f'   /   score {prob[k]:.5f}',unusual='Flagged by Isolation Forest' if anomaly[k] else 'Below anomaly threshold',result='Detected' if label and lead[k] else 'Missed' if label else 'False alert'))
print(models[0],models[1],len(cases),sum(usd.values())/100,len(network))
