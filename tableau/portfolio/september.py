import calendar,csv,io,zipfile
from decimal import Decimal as D
from pathlib import Path
import xml.etree.ElementTree as E
from collections import Counter
import duckdb,numpy as np
folder=Path('artifacts/tableau')
with zipfile.ZipFile(folder/'AML-Portfolio.twbx') as z: files={k:z.read(k) for k in z.namelist()}
r=E.fromstring(files['AML-Overview.twb'])
def read(file):return list(csv.DictReader(io.StringIO(files['Data/'+file+'.csv'].decode())))
daily=read('AML-model-daily')
counts,labels=Counter(),Counter()
for row in read('HI-Small_daily'):
    d=int(row['Day'][-2:])
    counts[d]+=int(row['Transactions'])
    labels[d]+=int(row['Labeled Laundering'])
db=duckdb.connect('data/processed/hi.duckdb',read_only=True)
for d,n,l in db.sql('select day(ts),count(*),sum(y) from tx group by 1').fetchall():
    assert (counts[d],labels[d])==(n,l)
for num,(method,path) in enumerate([('DDESONN','logistic'),('Keras','dual140')],1):
    root=Path('artifacts/combo140')/path
    ids,day,y=np.fromfile(root/'test.meta').reshape(3,-1)
    cut=float(next(t['cutoff'] for t in csv.DictReader((root/'results.csv').open()) if t['tag']=='test' and t['method']==method))
    p=np.mean([np.fromfile(root/f'h24-r0.125-e128-{s}-{method}-test.bin') for s in range(42,45)],axis=0)
    for d in (9,10):
        a=(p>=cut)&(day==d)
        hit=ids[a&(y==1)].astype(int)
        value=db.execute("select sum(paid::decimal(20,2)) from tx where currency='US Dollar' and y=1 and id in ("+','.join(map(str,hit))+")").fetchone()[0]
        t=next(t for t in daily if int(t['model_id'])==num and int(t['day'])==d)
        assert (len(hit),a.sum(),value)==(int(t['caught']),int(t['alerts']),D(t['usd_caught']))
def metrics(num,days):
    rows=[a for a in daily if int(a['model_id'])==num and int(a['day']) in days]
    def total(k):return sum(D(a[k]) for a in rows)
    c,a,l=map(total,['caught','alerts','labeled'])
    return [2*c/(a+l),c/a,c/l,c,a-c,l-c,total('usd_caught'),total('usd_missed')]
a,b=[metrics(i,[9,10]) for i in (1,2)]
print(a,b)
navy,blue,teal,orange,red,gray,purple='#103558','#1765A9','#006D68','#AB4807','#AE213C','#425E77','#7041A0'
dash,windows=r.find('dashboards'),r.find('windows')
for node in windows:node.attrib.pop('maximized',None)
def tab(name,index):
    global zones
    d=E.Element('dashboard',name=name)
    dash.insert(index,d)
    E.SubElement(d,'style')
    E.SubElement(d,'size',minwidth='1510',maxwidth='1510',minheight='930',maxheight='930')
    zones=E.SubElement(d,'zones')
    w=E.Element('window',{'class':'dashboard','name':name})
    if index==0:w.set('maximized','true')
    windows.insert(len(r.find('worksheets'))+index,w)
    E.SubElement(w,'viewpoints')
    E.SubElement(w,'active',id='-1')
    E.SubElement(w,'device-preview')
def text(x,y,w,h,msg,color=navy,size=13,bold=False):
    assert x+w<=100000 and y+h<=100000
    z=E.SubElement(zones,'zone',{'type-v2':'text','id':str(len(zones)+1),'x':str(x),'y':str(y),'w':str(w),'h':str(h)})
    E.SubElement(E.SubElement(z,'formatted-text'),'run',fontcolor=color,fontsize=str(size),bold=str(bold).lower()).text=msg
def row(y,values,widths,colors,size=13,h=5200,bold=False):
    x=2400
    for val,width,c in zip(values,widths,colors):
        text(x,y,width-200,h,val,c,size,bold)
        x+=width
def usd(v):return f'${v:,.2f}'
tab('Sep 09–10 comparison',0)
text(2400,1700,95000,4500,'AML    /    HI–SMALL       •       09–10 SEPTEMBER 2022       /       FIXED TWO-DAY VIEW',teal,12,True)
text(2400,6600,96000,7600,'Keras led on F1. DDESONN flagged $17.54M more in labeled USD payments.',navy,22,True)
text(2400,15000,94000,5200,'862,792 transactions     /     956 historical laundering labels     /     $109,453,479.38 in labeled USD payments     /     Original validation cutoffs',blue,13,True)
widths=[20700,24800,31600,18100]
row(22000,['MEASURE','DDESONN + Logistic','Keras + Logistic + Random Forest','DDESONN minus Keras'],widths,[gray,navy,navy,gray],12,5500,True)
for i,label in enumerate(['F1','Precision','Recall','Detected','False alerts','Missed','USD flagged','USD missed']):
    diff=a[i]-b[i]
    vals=[f'{v:.2%}' if i<3 else f'{v:,}' if i<6 else usd(v) for v in (a[i],b[i])]
    delta=f'{100*diff:+.2f} pp' if i<3 else f'{diff:+,}' if i<6 else ('+' if diff>0 else '−')+usd(abs(diff))
    color=[teal,navy,navy,red,orange,blue,red,blue][i]
    row(27800+5100*i,[label,*vals,delta],widths,[color,navy,navy,color],14,5000,i in [0,6])
text(2400,69600,94000,5200,'Which day accounts for the difference in flagged USD?',teal,15,True)
for d in (9,10):
    u,v=[metrics(i,[d])[6] for i in (1,2)]
    row(75400+(d-9)*5300,[f'September {d}',usd(u),usd(v),'+'+usd(u-v)],widths,[gray,navy,navy,red],13,5100)
text(2400,86500,94900,6400,'DDESONN detected 4 more labeled transactions and generated 20 more false alerts. The September calendar explains why these two days differ from the full test period.',navy,13,True)
text(2400,94000,95000,5200,'pp = percentage points. Metrics pool both days across all currencies. Dollar values cover labeled USD payments only. Actual losses prevented are unknown.',gray,11)
tab('September calendar',1)
text(2400,1700,95000,4300,'AML    /    HI–SMALL      •      DATA CALENDAR      /      SEPTEMBER 2022',teal,12,True)
text(2400,6500,95500,7200,'September 9–10 accounted for 99.87% of test transactions',navy,23,True)
text(2400,14300,95100,5300,'Each date shows total historical transactions and laundering labels. Training dates show the full source volume before sampling 140,117 rows.',gray,13)
row(20700,['History','Training','Validation','Test focus','Later test','Outside file'],[15400]*6,[purple,blue,teal,orange,red,gray],13,4900,True)
row(26900,'SUN MON TUE WED THU FRI SAT'.split(),[13600]*7,[gray]*7,12,4700,True)
for i,week in enumerate(calendar.Calendar(6).monthdayscalendar(2022,9)):
    for j,d in enumerate(week):
        if not d:continue
        x,y=2400+j*13600,32100+i*10200
        phase,c=next((name,c) for end,name,c in [(2,'History',purple),(7,'Training',blue),(8,'Validation',teal),(10,'Test focus',orange),(18,'Later test',red),(30,'',gray)] if d<=end)
        text(x,y,13400,4000,f'{d:02d}   {phase}',c,13,True)
        if phase:text(x,y+4050,13500,5300,f'{counts[d]:,} txns\n{labels[d]:,} labeled',navy,11)
text(2400,84300,95400,8500,'September 11–18 contained just 1,108 transactions, yet 655 had laundering labels. Those eight days contributed 40.66% of all test labels and raised both models’ full-period F1.',navy,14,True)
text(2400,93900,95000,5500,'See Sep 09–10 comparison for the fixed two-day results. For other intervals, adjust Start day and End day on tabs 04–06. The full test window is September 9–18.',gray,11)
E.indent(r)
files['AML-Overview.twb']=E.tostring(r,encoding='utf-8',xml_declaration=True)
dest=folder/'AML-Portfolio-September.twbx'
with zipfile.ZipFile(dest,'w',8) as z:
    for k,v in files.items():z.writestr(k,v)
with zipfile.ZipFile(dest) as z:
    assert z.testzip() is None
    root=E.fromstring(z.read('AML-Overview.twb'))
    assert [d.get('name') for d in root.find('dashboards')]==[w.get('name') for w in root.find('windows') if w.get('class')=='dashboard']
    print(len(root.find('dashboards')),dest)
