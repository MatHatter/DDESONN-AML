from data import *
import xml.etree.ElementTree as ET
from copy import deepcopy
shared=Path('artifacts/tableau')
with ZipFile(shared/'AML-Best-Models-XGBoost-Comparison.twbx') as z:
    files={p:z.read(p) for p in z.namelist()}
r=ET.fromstring(files['AML-Overview.twb'])
ds,ws,dashes,win=[r.find(x) for x in ('datasources','worksheets','dashboards','windows')]
def add(node,tag,**kw):
    return ET.SubElement(node,tag,{k.replace('_','-'):str(v) for k,v in kw.items()})
def pack(name,rows):
    buf=io.StringIO()
    w=csv.DictWriter(buf,fieldnames=rows[0])
    w.writeheader()
    w.writerows(rows)
    files['Data/'+name]=buf.getvalue().encode()
pack('AML-model-daily.csv',daily)
pack('Cases.csv',cases)
dashes.remove(dashes[1])
for w in list(win):
    if w.get('class')=='dashboard':
        w.attrib.pop('maximized',None)
        if w.get('name')!='AML overview':win.remove(w)
for c in r.findall(".//column[@name='[Model number]']"):
    c.find('range').set('max',str(len(models)))
navy,blue,orange,red,purple,gray,teal='#103558','#1765A9','#B64D04','#B21E3A','#713F9F','#47627A','#00746F'
def tab(title,kicker,headline,caption,height=840):
    global zones,views
    d=add(dashes,'dashboard',name=title)
    add(d,'style')
    add(d,'size',minwidth=1510,maxwidth=1510,minheight=height,maxheight=height)
    zones=add(d,'zones')
    w=add(win,'window',**{'class':'dashboard'},name=title)
    views=add(w,'viewpoints')
    add(w,'active',id='-1')
    add(w,'device-preview')
    text('AML    /    HI–SMALL      +      '+kicker,2500,1700,94000,4300,teal,11,True)
    text(headline,2500,6050,95600,7300,navy,23,True)
    text(caption,2500,13700,95000,6400,gray,12)
def zone(x,y,w,h,**kw):return add(zones,'zone',id=len(zones)+1,x=x,y=y,w=w,h=h,**kw)
def text(msg,x,y,w,h,c=navy,size=12,b=False):
    z=zone(x,y,w,h,type_v2='text')
    add(add(z,'formatted-text'),'run',fontcolor=c,fontsize=size,bold=str(b).lower()).text=str(msg)
def sheet(name,x,y,w,h,title=True):
    zone(x,y,w,h,name=name,show_title=str(title).lower())
    add(add(views,'viewpoint',name=name),'zoom',type='entire-view')
def control(name,x,y,w,h=10000):
    zone(x,y,w,h,type_v2='paramctrl',param=f'[Parameters].[{name}]')
def line(y,parts,widths,colors=None,size=12,b=False,h=4800):
    x=2500
    for i,(val,width) in enumerate(zip(parts,widths)):
        text(val,x,y,width-200,h,colors[i] if colors else navy,size,b)
        x+=width
def footer(msg):text(msg,2500,93800,95000,5900,gray,10)
def pct(r,k):return f'{float(r[k]):.2%}'
def money(v):return f'${v/1e6:.2f}M'
def rename(old,new):
    for el in [*ws,*win]:
        if el.get('name')==old:el.set('name',new)
rename('Tuned DDESONN minus model · USD flagged per day','Model 01 minus each model • USD per day')
rename('False alerts selected','False alerts in period')
tab('01 Executive overview','01    /    EXECUTIVE OVERVIEW                                      09–18 SEP 2022','DDESONN + Logistic flagged 1,108 of 1,611 labeled payments',
    'The two highest F1 scores were separated by 0.04 percentage points. The choice depends on how many alerts the team can review.')
widths=[24700,24300,23500,22500]
line(22500,['TEST F1','REVIEW ALERTS','FALSE ALERTS','FLAGGED USD'],widths,[navy,orange,orange,red],12,True)
line(28500,['72.58%','1,442','334','$193.99M'],widths,[navy,orange,orange,red],28,True,9000)
line(39400,['76.84% precision','68.78% recall','23.16% of alerts','Of $198.99M labeled'],widths,None,13)
text('What changes if we use the leading Keras configuration?',2500,50300,93000,6700,navy,18,True)
text('DDESONN + Logistic caught 14 more labeled payments than Keras + Logistic + RF. It generated 23 more false alerts and flagged $17.62M more in labeled USD payments.',2500,58500,92000,10300,gray,15)
text('Explore the evidence',2500,71100,95000,5800,teal,15,True)
text('02   Compare all 16 models     /     03   Review feature choices     /     04   Check detection     /     05   Compare USD exposure\n06   Monitor daily activity     /     07   Find connected accounts     /     08   Inspect cases     /     AML overview   Explore historical data',2500,78100,95000,12100,navy,13)
footer('IBM AML-World synthetic data   •   863,900 test transactions   •   Flagged value measures exposure. Actual losses prevented are unknown.')
dashes.insert(0,dashes[-1]); del dashes[-1]
win[-1].set('maximized','true')
tab('02 Model comparison','02    /    MODEL COMPARISON                                      FULL TEST PERIOD','Model rankings by test F1',
    'Use the number beside each model in the monitoring tab. RF means random forest. The combined DDESONN and Keras score weights both equally.',1030)
widths=[28900,10600,9700,9500,9800,9400,9100,8000]
line(20100,['MODEL','PRECISION','RECALL','F1','CAUGHT','FALSE +','MISSED','USD'],widths,None,11,True)
for i,m in enumerate(models):
    line(24700+i*4200,[m['name'],pct(m,'precision'),pct(m,'recall'),pct(m,'f1'),m['tp'],m['fp'],m['fn'],money(m['usd'])],widths,[navy,gray,gray,teal,red,orange,blue,navy],11,i<2,4100)
footer('USD counts labeled dollar payments flagged. * Autoencoder fitting reached its iteration limit. Small gaps on these repeatedly examined dates may change on fresh data.')
tab('03 Model optimization','03    /    MODEL OPTIMIZATION','Which extra scores helped each network?',
    'Each network used 140,117 training transactions, 97 shared inputs, 24 hidden units, 128 epochs and the same three starting seeds.')
widths=[28500,16800,16400,16800,16400]
line(22000,['EXTRA INPUT','DDESONN VAL','DDESONN TEST','KERAS VAL','KERAS TEST'],widths,None,12,True)
for i,f in enumerate(['logistic','logistic + forest','forest','XGBoost','lightgbm','catboost','autoencoder']):
    pair=[next(m for m in models if m['feature']==f and m['method']==method) for method in ('DDESONN','Keras')]
    line(28700+i*6600,[features[f]]+[s for m in pair for s in (pct(m,'val'),pct(m,'f1'))],widths,[navy,gray,teal,gray,teal],14,i==0,6000)
text('Validation favored LightGBM for DDESONN. Logistic regression led on the later test dates. A fresh period would help establish whether the gain holds.',2500,77300,93100,13000,navy,15,True)
footer('All scores are F1. Validation used September 8. Testing used September 9–18. * Autoencoder training stopped before convergence.')
tab('04 Detection effectiveness','04    /    DETECTION EFFECTIVENESS','How many labeled payments did each model catch?',
    'Adjust the September dates to compare models over the same period. Rows follow the full-period ranking in tab 02. A false alert is a flagged payment without a laundering label.',950)
for i,n in enumerate(['Start day','End day']):control(n,2500+33000*i,20300,29500)
for i,n in enumerate(['Caught by model','False alerts by model','F1 by model']):
    sheet(n,2000+32300*i,31500,31200,54500)
text('■  Labeled payments flagged',2500,87700,31000,5000,red,12,True)
text('■  False review alerts',34800,87700,31000,5000,orange,12,True)
text('■  Balance of precision and recall',67000,87700,31000,5000,blue,12,True)
footer('The date controls also update tabs 05 and 06. Precision measures alert quality. Recall measures the share of labeled transactions detected.')
tab('05 Financial exposure','05    /    FINANCIAL EXPOSURE','How much labeled USD activity was flagged?',
    'The right chart shows model 01 minus each alternative per calendar day. A positive amount means DDESONN + Logistic flagged more labeled USD value.',950)
for i,n in enumerate(['Start day','End day']):control(n,2500+i*33000,20500,29000)
for i,n in enumerate(['USD flagged by model','USD missed by model','Model 01 minus each model • USD per day']):
    sheet(n,1800+i*32400,32100,31600,57900)
footer('USD payments only. No foreign exchange conversions. The data cannot establish how much a bank could recover or save.')
tab('06 Transaction monitoring','06    /    TRANSACTION MONITORING','Daily activity by model',
    'Choose a model number from tab 02 and a September date range. The metrics below follow the selection. Days outside the range are blank.',960)
for i,n in enumerate(['Model number','Start day','End day']):control(n,2500+i*32500,20600,28600)
for i,n in enumerate(['Selected model','Precision','Recall','F1','False alerts in period']):
    sheet(n,[1800,37000,52000,66500,80000][i],31300,[34900,14700,14200,13000,18800][i],13300)
for i,(n,label,c) in enumerate([('Historical laundering','Historical labels',blue),('Isolation Forest anomalies','Anomaly flags',purple),('Review alerts','Review alerts',orange),('Laundering caught','Alerts with a label',red)]):
    x=1800+i*24400
    text('■  '+label,x,46500,23000,4800,c,14,True)
    sheet(n,x,51900,23000,37300,False)
footer('Purple marks Isolation Forest scores at or above the training 99th percentile. Orange shows all alerts. Red is the subset with a historical laundering label. Counts can overlap.')
tab('07 Network risk','07    /    NETWORK RISK                                      MODEL 01   •   FULL PERIOD','Which senders reached the most recipients?',
    'Model 01 flagged 1,442 payments from 938 senders. The table ranks senders by distinct recipients among alerts. Use the first case number in tab 08 to inspect a payment.')
widths=[23200,15300,12300,13800,14700,14700]
line(21900,['SENDER','RECIPIENTS','ALERTS','LABELED','FALSE +','FIRST CASE'],widths,None,12,True)
for i,(sender,edges) in enumerate(sorted(network.items(),key=lambda x:(-len(set(p[0] for p in x[1])),-len(x[1]),x[0]))[:10]):
    count=sum(e[1] for e in edges)
    line(28100+i*6050,[sender,len(set(e[0] for e in edges)),len(edges),count,len(edges)-count,edges[0][-1]],widths,[navy,teal,orange,blue,orange,navy],13,i==0,5600)
footer('Ten senders shown for investigation. All alerts enter the counts. A wide network alone cannot establish laundering.')
params=ds.find("datasource[@name='Parameters']")
param=deepcopy(params[0])
param.set('name','[Case number]');param.set('caption','Case number')
param.find('range').set('max',str(len(cases)))
params.append(param)
source=add(ds,'datasource',name='investigation',caption='Model 01 cases',inline='true',version='18.1')
conn=add(source,'connection',**{'class':'textscan'},directory='Data',filename='Cases.csv',separator=',',header='yes',charset='UTF-8',locale='en_US')
physical=add(add(conn,'relation',name='Cases.csv',table='[Cases.csv]',type='table'),'columns',header='yes',separator=',')
for i,k in enumerate(cases[0]):
    typ='string' if i else 'integer'
    add(physical,'column',name=k,datatype=typ,ordinal=i)
    add(source,'column',name=f'[{k}]',datatype=typ,role='dimension',type='nominal')
tab('08 Investigation','08    /    INVESTIGATION                                      MODEL 01   •   FULL PERIOD','Inspect a payment',
    'Select a case from 1 to 1,945 in chronological order. This queue includes every review alert plus every missed laundering label. Account IDs are synthetic.')
control('Case number',2400,21000,39500)
text('Alert threshold   0.963405     /     Scores are rounded for display.',45800,23500,53000,6800,gray,12)
template=ws.find("worksheet[@name='Selected model']")
for i,(k,title,c) in enumerate([('identity','TRANSACTION  /  DATE AND TIME',navy),('route','SENDER  →  RECIPIENT',navy),('payment','PAYMENT FORMAT  /  AMOUNT',navy),('history','HISTORICAL LABEL',blue),('decision','MODEL DECISION',orange),('unusual','ANOMALY CHECK',purple),('result','REVIEW OUTCOME',teal)]):
    name='Case '+k
    col=add(source,'column',name=f'[{name}]',datatype='string',role='dimension',type='nominal')
    add(col,'calculation',**{'class':'tableau'},formula=f'MIN(IF [case_id] = [Parameters].[Case number] THEN [{k}] END)')
    node=deepcopy(template);node.set('name',name)
    v=node.find('table/view')
    v.find('datasources/datasource').attrib.update(name='investigation',caption='Model 01 cases')
    for dep in v.findall('datasource-dependencies'):
        if dep.get('datasource')=='Parameters':
            dep[:]=[deepcopy(param)]
        else:
            dep.set('datasource','investigation')
            dep[:]=deepcopy(source.findall('column'))
            add(dep,'column-instance',column=f'[{name}]',derivation='User',name=f'[usr:{name}:nk]',pivot='key',type='nominal')
    node.find('.//encodings/text').set('column',f'[investigation].[usr:{name}:nk]')
    node.find(".//format[@attr='color']").set('value',c)
    node.find(".//format[@attr='font-size']").set('value','15')
    ws.append(node)
    w=deepcopy(win.find("window[@name='Selected model']"));w.set('name',name);win.append(w)
    y0=33700+i*8170
    text(title,2500,y0+1100,34000,5900,c,12,True)
    sheet(name,36500,y0,60500,7500,False)
footer('The queue excludes unflagged, unlabeled payments. The full test evaluation includes every transaction. An anomaly is a review signal, independent of the historical label.')
tab('09 Research notes','09    /    METHODS AND SOURCES','How to read the results',
    'IBM AML-World HI-Small   /   5,078,345 synthetic transactions   /   5,177 historical laundering labels')
for i,(heading,body) in enumerate([
('Training and validation','September 1–2 supplied history. September 3–7 supplied 2,297 labeled and 137,820 other training transactions. Each cutoff maximized recall at 70% or higher precision on September 8.'),
('The test window','September 9–18 contained 863,900 transactions. The first two days account for nearly all traffic. Later dates are sparse. Rankings on this repeatedly reviewed period need confirmation on fresh dates.'),
('External reference   /   Multi-PNA + Edge Updates   •   68.16% F1','We used the linked HI-Small file and made our best effort to locate the exact release. Its label rate differs from the paper. We attempted to request the original split and predictions from the IBM team but could not verify them.'),
('Why transaction-level evidence matters','The published F1 is context only. Without matching predictions we cannot calculate the paper’s flagged USD value or verify a head-to-head comparison. Source   •   arXiv 2306.11586, Tables 2 and 4.')]):
    text(heading,2500,21300+i*18000,94100,5400,navy,15,True)
    text(body,2500,27200+i*18000,92500,11400,gray,13)
footer('The AML overview tab covers the full historical file. The other analysis tabs use only the stated evaluation windows.')
# Keep dashboard window order consistent with the numbered tabs.
for parent,tag in [(dashes,'dashboard'),(win,'window')]:
    group=[e for e in parent if tag=='dashboard' or e.get('class')=='dashboard']
    for e in group:parent.remove(e)
    parent.extend(sorted(group,key=lambda e:e.get('name')))
for d in dashes:
    w=win.find("window[@name='%s']"%d.get('name'))
    assert w is not None and [a.tag for a in w]==['viewpoints','active','device-preview']
    for z in d.find('zones'):
        if z.get('name'):assert ws.find("worksheet[@name='%s']"%z.get('name')) is not None
        assert int(z.get('x'))+int(z.get('w'))<=100000 and int(z.get('y'))+int(z.get('h'))<=100000
for src in ds:
    for conn in src.findall('connection'):assert 'Data/'+conn.get('filename') in files
ET.indent(r)
files['AML-Overview.twb']=ET.tostring(r,encoding='utf-8',xml_declaration=True)
target=shared/'AML-Portfolio.twbx'
with ZipFile(target,'w',8) as z:
    for key,value in files.items():z.writestr(key,value)
with ZipFile(target) as z:
    assert z.testzip() is None
    print([x.get('name') for x in ET.fromstring(z.read('AML-Overview.twb')).find('dashboards')])
