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
    expected_tabs=['AML Overview','September Calendar','Financial Impact','Heat Map','Executive Summary','Model Comparison']
    assert [d.get('name') for d in r.find('dashboards')]==expected_tabs
    extracts=[k for k in z.namelist() if k.endswith('.csv')]
    assert len(extracts)==7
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

# Check every model and date range against the original posted daily figures.
from collections import defaultdict
from decimal import Decimal
risk=defaultdict(lambda:defaultdict(list))
for t in load('risk.csv'):
    risk[t['Model'],int(t['Period'])][t['Chart']].append(t)
assert len(risk)==880
for (model,period),plots in risk.items():
    start,end=divmod(period,100)
    assert 9<=start<=end<=18
    days=[x for x in daily if model==x['model'] and start<=int(x['day'])<=end]
    def total(k):
        return sum(Decimal(x[k]) for x in days)
    n=int(total('transactions'))
    target=total('usd_labeled')
    caught=total('usd_caught')
    def close(v,w):
        assert isclose(float(v),float(w),abs_tol=1e-8),(v,w)
    summary,=plots['Summary']
    close(summary['Value'],caught/target)
    close(summary['Share'],total('caught')/total('labeled'))
    close(summary['Reviews'],total('alerts'))
    close(summary['USD'],caught)
    assert len(plots['Mix'])==2
    for t in plots['Mix']:
        close(t['Value'],(caught if t['Status']=='Detected' else target-caught)/target)
    for x in days:
        day=int(x['day'])
        cells=[t for t in plots['Heat'] if int(t['Point'])==day]
        assert len(cells)==5
        close(sum(Decimal(t['USD']) for t in cells),x['usd_missed'])
        for cell in cells:
            if cell['Value']=='':assert Decimal(cell['USD'])==0
            else:assert 0<=float(cell['Value'])<=1
        trend,=[t for t in plots['Trend'] if int(t['Point'])==day]
        close(trend['Value'],Decimal(x['usd_caught'])/Decimal(x['usd_labeled']))
    five,=plots['Five']
    assert int(five['Reviews'])==(n+19)//20
    for kind in ('PR','Gain'):
        points=plots[kind]
        assert int(points[-1]['Reviews'])==n
        close(points[-1]['Share'],1)
        if kind=='PR':close(points[-1]['Value'],total('labeled')/n)
        else:
            close(points[-1]['Value'],1)
            close(next(t['Value'] for t in points if t['Reviews']==five['Reviews']),five['Value'])
        for i,t in enumerate(points):
            assert 0<=float(t['Value'])<=1
            if kind=='Gain':close(t['Value'],Decimal(t['USD'])/target)
            if i:
                prev=points[i-1]
                assert int(prev['Reviews'])<int(t['Reviews'])
                assert float(prev['Share'])<=float(t['Share'])
                if kind=='Gain':assert float(prev['Value'])<=float(t['Value'])
                else:assert float(prev['Cutoff'])>float(t['Cutoff'])
for tab in ('Financial Impact','Heat Map','Model Comparison'):
    d=r.find(f"./dashboards/dashboard[@name='{tab}']")
    assert {z.get('param') for z in d.iter('zone') if z.get('param')}=={'[Parameters].['+p+']' for p in ('Start day','End day','Test period')}
print('Verified risk views across',len(risk),'model periods')

tabs=[w for w in r.find('windows') if w.get('class')=='dashboard']
assert all(w.get('tab-color') for w in tabs)
assert [w.get('name') for w in tabs]==expected_tabs
for name in ('AML Overview','Financial Impact','Executive Summary'):
    zones=list(r.find(f"./dashboards/dashboard[@name='{name}']").iter('zone'))
    for i,z in enumerate(zones):
        for axis,span in [('x','w'),('y','h')]:
            assert 0<=int(z.get(axis))<int(z.get(axis))+int(z.get(span))<=100000
        for other in zones[:i]:
            assert any(max(int(q.get(axis)) for q in (z,other))>=min(int(q.get(axis))+int(q.get(span)) for q in (z,other)) for axis,span in [('x','w'),('y','h')]),(name,z.attrib,other.attrib)
for d in r.find('dashboards'):
    for z in d.iter('zone'):
        if z.get('name'):
            assert r.find("./worksheets/worksheet[@name='"+z.get('name')+"']") is not None
for side in 'AB':
    heat=r.find(f"./worksheets/worksheet[@name='{side} • Missed USD by payment size']")
    assert 'Laundering dollars detected' in heat.find('.//encodings/text').get('column')
    assert heat.find(".//column[@name='[Laundering dollars detected]']/calculation").get('formula')=='1 - [Value]'
support=r.findall("./windows/window[@class='worksheet']")
assert len(support)==len(r.find('worksheets'))
assert all(w.get('hidden')=='true' for w in support)
a,b=[values(m,9,18) for m in names[:2]]
for key,expected_value in zip(['USD detected','Dollar recall','Additional USD','Extra false alerts','F1 score'],
                              [a[7],a[7]/(a[7]+a[8]),a[7]-b[7],a[5]-b[5],a[0]]):
    name='Full test • '+key
    formula=r.find(f"./datasources/datasource[@name='comparison']/column[@name='[{name}]']/calculation").get('formula')
    assert formula==r.find(f"./worksheets/worksheet[@name='{name}']//column[@name='[{name}]']/calculation").get('formula')
    sql=formula.replace('IF ','CASE WHEN ').replace('"',"'")
    close(db.execute('select '+sql+' from t').fetchone()[0],expected_value)
print('Verified six dashboards and five full-test measures')
