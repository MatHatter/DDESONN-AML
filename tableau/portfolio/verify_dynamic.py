from pathlib import Path
import csv, io, zipfile, sqlite3, re
import xml.etree.ElementTree as ET
from itertools import combinations_with_replacement
from math import isclose
from collections import Counter
folder=Path(__file__).resolve().parent
with zipfile.ZipFile(folder.parent/'AML-Portfolio-Connected.twbx') as z:
    assert z.testzip() is None
    r=ET.fromstring(z.read('AML-Portfolio-Connected.twb'))
    assert len(r.find('dashboards'))==13
    assert r.find("dashboards/dashboard[@name='Presenter script']") is not None
    extracts=[k for k in z.namelist() if k.endswith('.csv')]
    assert len(extracts)==6
    for key in extracts:
        assert z.read(key)==(folder/'data'/Path(key).name).read_bytes(),key

def load(name):
    with (folder/'data'/name).open(encoding='utf-8',newline='') as f:
        return list(csv.DictReader(f))

daily=load('AML-model-daily.csv')
rates=load('rates.csv')
assert len(daily)==160 and len(rates)==1120
expected=Counter((t['model'],t['day'],t['caught'],t['alerts'],t['labeled'],t['usd_caught']) for t in daily)
assert len({t['Measure'] for t in rates})==7
for measure in {t['Measure'] for t in rates}:
    assert Counter((t['Model'],t['day'],t['caught'],t['alerts'],t['labeled'],t['dollars']) for t in rates if t['Measure']==measure)==expected
for t in daily:
    assert int(t['alerts'])==int(t['caught'])+int(t['false_alerts'])
    assert isclose(float(t['usd_labeled']),float(t['usd_caught'])+float(t['usd_missed']),abs_tol=.001)
for model in {t['model'] for t in daily}:
    rows=[t for t in daily if t['model']==model]
    assert sum(int(t['transactions']) for t in rows)==863900
    assert sum(int(t['labeled']) for t in rows)==1611
assert Counter(t['result'].split(' ')[0] for t in load('Cases.csv'))=={'Detected':1108,'Missed':503,'False':334}
assert len({t['caseid'] for t in load('paths.csv')})==1442
db=sqlite3.connect(':memory:')
db.execute('create table t ('+','.join(k+(' text' if k in ['model','date'] else ' real') for k in daily[0])+')')
db.executemany('insert into t values ('+','.join(['?']*len(daily[0]))+')',[tuple(row.values()) for row in daily])
names=sorted(set(d['model'] for d in daily))
formulas={}
for col in r.find("datasources/datasource[@name='comparison']"):
    if not re.match(r'^\[Pair .+ (A|B|difference)\]$',col.get('name','')) or 'Name ' in col.get('name',''):continue
    f=col.find('calculation').get('formula')
    for key,token in zip(['Model A','Model B','Start day','End day'],[':a',':b',':s',':e']):
        f=f.replace('[Parameters].['+key+']',token)
    f=f.replace('[Parameters].[Test period]',':period').replace('"',"'")
    formulas[col.get('name')]=f.replace('IF ','CASE WHEN ')
# Tableau Desktop may reorder the columns when saving a packaged workbook.
measures=['F1','Precision','Recall','Review alerts','Detected','False alerts','Missed',
          'USD flagged','USD missed','USD flagged per day']
expr=[formulas[f'[Pair {metric} {suffix}]'] for metric in measures for suffix in ('A','B','difference')]
assert len(formulas)==len(expr)==30
query='select '+','.join(expr)+' from t where model in (:a,:b)'
db.execute('create index models on t(model)')
def values(m,s,e):
    part=[d for d in daily if d['model']==m and s<=int(d['day'])<=e]
    c,a,l,u,v=[sum(float(d[k]) for d in part) for k in ['caught','alerts','labeled','usd_caught','usd_missed']]
    return [2*c/(a+l), c/a if a else None,c/l,a,c,a-c,l-c,u,v,u/(e-s+1)]
count=0
cases=[(s,e,s,e,'Custom · use sliders') for s,e in combinations_with_replacement(range(9,19),2)]
cases.extend([(9,10,12,14,'Regular activity · Sep 9–10'),(9,18,11,12,'Full test · Sep 9–18'),(9,10,10,9,'Custom · use sliders')])
for s,e,start,end,period in cases:
    vals={m:values(m,s,e) for m in names}
    for a in names:
        for b in names:
            got=db.execute(query,dict(a=a,b=b,s=start,e=end,period=period)).fetchone()
            expect=[]
            for i,(x,y) in enumerate(zip(vals[a],vals[b])):
                expect.extend([x,y,None if None in (x,y) else (x-y)*(100 if i<3 else 1)])
            assert all(x==y or (None not in (x,y) and isclose(x,y,abs_tol=1e-6)) for x,y in zip(got,expect)),(got,expect)
            count+=1
            if a==names[0] and b==names[1] and s==9 and e in [10,18]:print(s,e,got[:3],got[21:24])
print(count,'checks')
