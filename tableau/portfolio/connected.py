"""Build linked Tableau views from the dated workbook and the saved experiment counts."""
from pathlib import Path
from copy import deepcopy
from collections import defaultdict
from zipfile import ZipFile
import csv,io,xml.etree.ElementTree as ET
shared=Path('artifacts/tableau')
with ZipFile(shared/'AML-Portfolio-Dated.twbx') as z:
    files={k:z.read(k) for k in z.namelist()}
r=ET.fromstring(files['AML-Overview.twb'])
ds,ws,db,windows=[r.find(x) for x in ('datasources','worksheets','dashboards','windows')]
def find(group,name):
    return next(x for x in group if x.get('name')==name)
def get(name):return list(csv.DictReader(io.StringIO(files['Data/'+name+'.csv'].decode())))
def add(p,tag,**kw):
    return ET.SubElement(p,tag,{k.replace('_','-'):str(v) for k,v in kw.items()})
def save(key,rows):
    buf=io.StringIO()
    w=csv.DictWriter(buf,fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
    files['Data/'+key+'.csv']=buf.getvalue().encode()
def source(key,title,rows,nums):
    save(key,rows)
    s=add(ds,'datasource',name=key,caption=title,inline='true',version='18.1')
    c=add(s,'connection',**{'class':'textscan'},directory='Data',filename=key+'.csv',header='yes',separator=',',charset='UTF-8',locale='en_US')
    t=add(c,'relation',name=key+'.csv',table='['+key+'.csv]',type='table')
    cols=add(t,'columns',header='yes',separator=',')
    for i,k in enumerate(rows[0]):
        typ=nums.get(k,'string')
        add(cols,'column',name=k,datatype=typ,ordinal=i)
        add(s,'column',name='['+k+']',datatype=typ,role='measure' if k in nums else 'dimension',type='quantitative' if k in nums else 'nominal')
navy,blue,teal,red,orange,purple,gray='#103558','#1765A9','#006D68','#AB1C35','#B44A00','#70389D','#405974'
num,pct,usd='n#,##0','p0.00%','c$#,##0.00'
params=find(ds,'Parameters')
def open_tab(i,clear=True):
    global zones,views
    d=db[i]
    zones=d.find('zones')
    views=find(windows,d.get('name')).find('viewpoints')
    if clear:zones.clear();views.clear()
def zone(x,y,w,h,**kw):
    return add(zones,'zone',id=max([int(t.get('id')) for t in zones]+[0])+1,x=x,y=y,w=w,h=h,**kw)
def note(msg,x,y,w,h,color=gray,size=12,bold=False):
    n=zone(x,y,w,h,type_v2='text')
    add(add(n,'formatted-text'),'run',fontcolor=color,fontsize=size,bold=str(bold).lower()).text=msg
def header(tag,title,desc):
    note(tag,2400,1600,95000,4400,teal,11,True)
    note(title,2400,6200,95100,7200,navy,22,True)
    note(desc,2400,14100,94900,7000,gray,12)
def ctrl(name,x,y,w):
    zone(x,y,w,9200,type_v2='paramctrl',param=f'[Parameters].[{name}]')
def dates(y=21600):
    ctrl('Start day',2350,y,21200)
    ctrl('End day',25000,y,21200)
def show(title,x,y,w,h):
    zone(x,y,w,h,name=title,show_title='false')
    add(add(views,'viewpoint',name=title),'zoom',type='entire-view')
def mark(name,src,expr,fmt,x,y,w,h,c=navy,size=13,axes=()):
    s=find(ds,src)
    fields=[k for k in s.findall('column') if k.find('calculation') is None]
    typ='quantitative' if fmt else 'nominal'
    col=add(s,'column',name=f'[{name}]',datatype='real' if fmt else 'string',role='measure' if fmt else 'dimension',type=typ)
    if fmt:col.set('default-format',fmt)
    add(col,'calculation',**{'class':'tableau'},formula=expr)
    node=deepcopy(find(ws,'Selected model'));node.set('name',name)
    view=node.find('table/view')
    view.find('datasources/datasource').attrib.update(name=src,caption=s.get('caption'))
    pd,dep=view.findall('datasource-dependencies')
    pd[:]=[deepcopy(t) for t in params if '[Parameters].'+t.get('name') in expr]
    if not len(pd):
        view.remove(pd)
        sources=view.find('datasources')
        sources.remove(sources[1])
    dep.set('datasource',src)
    dep[:]=deepcopy(fields+[col])
    inst=f"[usr:{name}:{'qk' if fmt else 'nk'}]"
    add(dep,'column-instance',column=f'[{name}]',derivation='User',name=inst,pivot='key',type=typ)
    for axis,k in zip(('rows','cols'),axes):
        add(dep,'column-instance',column=f'[{k}]',derivation='None',name=f'[none:{k}:nk]',pivot='key',type='nominal')
        node.find('table/'+axis).text=f'[{src}].[none:{k}:nk]'
    node.find('.//encodings/text').set('column',f'[{src}].'+inst)
    node.find(".//format[@attr='color']").set('value',c)
    node.find(".//format[@attr='font-size']").set('value',str(size))
    ws.append(node)
    win=deepcopy(find(windows,'Selected model'));win.set('name',name)
    windows.insert(len(ws)-1,win)
    show(name,x,y,w,h)
def runs(i):return list(db[i].iter('run'))
def replace(i,strings):
    nodes=runs(i)
    assert len(nodes)==len(strings),(i,len(nodes),len(strings))
    for n,t in zip(nodes,strings):n.text=t
lo='MIN([Parameters].[Start day], [Parameters].[End day])'
hi='MAX([Parameters].[Start day], [Parameters].[End day])'
period=f'([day] >= {lo} AND [day] <= {hi})'
def total(k):
    return f'SUM(IF {period} AND [model] = [Parameters].[Model A] THEN [{k}] END)'
def date_title():
    mark('Comparison dates '+str(len(ws)),'comparison',f'MIN("September " + STR({lo}) + (IF {lo}={hi} THEN "" ELSE "–"+STR({hi}) END) + ", 2022")',None,49200,21700,45500,7600,teal,16)
daily=get('AML-model-daily')
def read(k):return list(csv.DictReader(Path(k).open()))
valid=read('research/combo140/valid.csv')+[t for t in read('research/dual140/comparison.csv') if t['tag']=='valid' and t['feature']=='logistic + forest']
test=read('research/combo140/test.csv')+[t for t in read('research/dual140/comparison.csv') if t['tag']=='test' and t['feature']=='logistic + forest']
ranking=sorted([t for t in test if (t['method'],t['feature'])!=('DDESONN','None')],key=lambda t:-float(t['f1']))
# The comparison table uses daily counts. Each metric is a separate column on the Tableau shelf.
grid=[]
for t in daily:
    for metric in ('1 F1','2 Precision','3 Recall','4 Detected','5 False alerts','6 Missed','7 USD detected'):
        grid.append(dict(Model=t['model'],Measure=metric,day=t['day'],caught=t['caught'],alerts=t['alerts'],labeled=t['labeled'],dollars=t['usd_caught']))
source('rates','Daily results by model and measure',grid,dict(day='integer',caught='integer',alerts='integer',labeled='integer',dollars='real'))
def s(k):return f'SUM(IF {period} THEN [{k}] END)'
a,l,c,u=map(s,('alerts','labeled','caught','dollars'))
expr=f"""CASE MIN([Measure])
WHEN "1 F1" THEN STR(ROUND(200.0*{c}/({a}+{l}),2))+"%"
WHEN "2 Precision" THEN IF {a}>0 THEN STR(ROUND(100.0*{c}/{a},2))+"%" ELSE "No alerts" END
WHEN "3 Recall" THEN STR(ROUND(100.0*{c}/{l},2))+"%"
WHEN "4 Detected" THEN STR(INT({c}))
WHEN "5 False alerts" THEN STR(INT({a}-{c}))
WHEN "6 Missed" THEN STR(INT({l}-{c}))
WHEN "7 USD detected" THEN "$"+STR(ROUND({u},2))
END"""
open_tab(3)
header('02    /    MODEL COMPARISON     •     SEPTEMBER 2022','How did each model perform on the same payments?',
       'Choose the first and last day. The figures update for those dates. Model numbers stay in full-period F1 order. RF means random forest. Logistic means logistic regression.')
dates();date_title()
mark('Results for selected dates','rates',expr,None,2000,31500,96000,55000,navy,11,('Model','Measure'))
note('Precision is the share of alerts that were labeled laundering. Recall is the share of laundering payments detected. F1 balances the two. Higher is better.',2400,87700,94600,5400,navy,12,True)
note('USD detected counts only labeled US dollar payments that generated alerts. * The autoencoder stopped training before its error settled.',2400,94100,94500,4900)
open_tab(2)
header('01    /    EXECUTIVE OVERVIEW     •     SEPTEMBER 2022','What did the selected model detect?',
       'Choose Model A and the dates. These controls also update Compare two models. Blue shows what the historical file says. Orange shows what the model sent for review.')
ctrl('Model A',2400,21900,43100);ctrl('Start day',49600,21900,20900);ctrl('End day',74200,21900,21300)
t,l,c,a,f,u,v=map(total,('transactions','labeled','caught','alerts','false_alerts','usd_caught','usd_missed'))
for i,(title,form,fmt,col) in enumerate([
 ('All payments',t,num,blue),('Labeled laundering',l,num,blue),('Review alerts',a,num,orange),
 ('Detected',c,num,red),('False alerts',f,num,orange),('Missed',l+' - '+c,num,blue),
 ('Precision',f'IF {a}>0 THEN {c}/{a} END',pct,teal),('Recall',c+'/'+l,pct,teal),('F1',f'2.0*{c}/({a}+{l})',pct,teal),
 ('USD detected',u,usd,red),('USD missed',v,usd,blue),('Total labeled USD',u+' + '+v,usd,blue)]):
    x=2400+i%3*31800;y=33300+i//3*13100
    note(title,x,y,30200,4500,col,13,True)
    mark('Summary '+title,'comparison',form,fmt,x,y+4500,29000,7600,col,19)
note('Review alerts = Detected + False alerts. Labeled laundering = Detected + Missed.',2400,87000,95200,5700,navy,15,True)
note('USD detected is the value of labeled US dollar payments sent for review. The file does not show whether any money was recovered.',2400,93700,94600,5500)
# Compare validation counts and daily test counts using the same formula.
pairs=[]
for i,t in enumerate(ranking,1):
    m,f=t['method'],t['feature']
    group=[x for x in daily if int(x['model_id'])==i]
    assert sum(int(x['caught']) for x in group)==int(t['tp'])
    if f in ('None','50/50'):continue
    typ={'forest':'Random forest','logistic':'Logistic regression','logistic + forest':'Logistic + random forest','autoencoder':'Autoencoder*','lightgbm':'LightGBM','catboost':'CatBoost','XGBoost':'XGBoost'}[f]
    v=next(x for x in valid if x['method']==m and x['feature']==f)
    pairs.append(dict(Input=typ,Network=m+' • 1 Validation',day=8,caught=v['tp'],alerts=int(v['tp'])+int(v['fp']),labeled=int(v['tp'])+int(v['fn'])))
    for x in group:pairs.append(dict(Input=typ,Network=m+' • 2 Test',**{k:x[k] for k in ['day','caught','alerts','labeled']}))
source('experiments','Validation and test counts',pairs,{k:'integer' for k in ['day','caught','alerts','labeled']})
open_tab(4)
header('03    /    MODEL OPTIMIZATION     •     SEPTEMBER 2022','Which additional input helped each network?',
       'Each row names a model whose score was added to the transaction data. Every cell shows F1. Validation uses September 8 to set the alert rule. Test uses the later dates you choose.')
dates();date_title()
def vs(k):return f'SUM(IF [day]=8 OR {period} THEN [{k}] END)'
mark('F1 by extra input','experiments',f'2.0*{vs("caught")}/({vs("alerts")}+{vs("labeled")})',pct,2300,32700,95100,50800,teal,14,('Input','Network'))
note('Validation stays fixed when you change the test dates. A strong result on one set of dates may not hold on another.',2400,85600,95000,5900,navy,14,True)
note('* Autoencoder training stopped before the error settled. Treat these results as preliminary.',2400,93200,95100,5400)
# Read historical counts directly from the original source for each calendar tile.
import calendar
open_tab(1)
header('SEPTEMBER 2022    /    HISTORICAL PAYMENTS','When did the models learn and when were they tested?',
       'Each date shows all payments in the file, then the number labeled laundering. Training used a sample of those payments. The first two days supplied earlier account activity.')
for i,day in enumerate(('SUN','MON','TUE','WED','THU','FRI','SAT')):
    note(day,2000+13800*i,22500,13100,4200,gray,11,True)
for row,week in enumerate(calendar.Calendar(6).monthdayscalendar(2022,9)):
    for j,d in enumerate(week):
        if not d:continue
        x=2000+j*13800;y=27100+row*11600
        phase,color=next((label,k) for end,label,k in [(2,'History',gray),(7,'Training',navy),(8,'Validation',teal),(18,'Test',blue),(30,'',gray)] if d<=end)
        note(f'{d:02d}  {phase}',x,y,13300,3700,color,12,True)
        if d>18:continue
        for k,(field,label) in enumerate([('Transactions','paid'),('Labeled Laundering','labeled')]):
            mark(f'Sep {d} {field}','aml',f'SUM(IF DATEPART("day",[Day]) = {d} THEN [{field}] END)',num,x,y+3600+3300*k,7800,3100,blue,11)
            note('total' if k==0 else label,x+8000,y+3600+3300*k,5430,3200,gray,10)
note('Why check both periods?',2000,86500,28500,5800,navy,15,True)
note('Most payments occurred on September 9–10. Later days had few payments, many labeled laundering. Compare September 9–10 with September 9–18 to see why the F1 leader changes.',29400,86300,68100,10300,gray,13)
# Review alerts by sender. Each record remains an individual payment.
cases=get('Cases')
network=defaultdict(list)
for t in cases:
    sender,receiver=t['route'].split('   →   ')
    detected=t['result']=='Detected'
    alerted=t['result']!='Missed'
    if alerted:network[sender].append((receiver,int(detected),int(t['case_id'])))
    t['unusual']='Unusual payment' if t['unusual'].startswith('Flagged') else 'No unusual pattern found'
    t['history']='Labeled laundering' if t['history']=='Laundering label' else 'No laundering label'
    t['result']={'Detected':'Detected • alert and laundering label','False alert':'False alert • no laundering label','Missed':'Missed • laundering label but no alert'}[t['result']]
save('Cases',cases)
links=[]
for i,(sender,items) in enumerate(sorted(network.items(),key=lambda q:(-len(set(e[0] for e in q[1])),-len(q[1]),q[0]))):
    for receiver,hit,case in items:
        for key in ['1 Recipients','2 Review alerts','3 Detected','4 False alerts','5 First case']:
            links.append(dict(Sender=f'{i+1:03d}   {sender}',Measure=key,recipient=receiver,detected=hit,caseid=case,page=i//10+1))
source('paths','Review alerts by sender',links,dict(detected='integer',caseid='integer',page='integer'))
par=deepcopy(params[0]);par.set('caption','Sender page');par.set('name','[Sender page]');par.find('range').set('max',str((len(network)+9)//10));params.append(par)
# One rank per page row lets aggregate expressions select the right sender without empty rows.
for q in links:q['Position']=f"{(int(q['Sender'][:3])-1)%10+1:02d}"
links=[dict(x,Measure='0 Sender') for x in links if x['Measure']=='1 Recipients']+links
s=find(ds,'paths')
add(s.find('connection/relation/columns'),'column',name='Position',datatype='string',ordinal=6)
add(s,'column',name='[Position]',datatype='string',role='dimension',type='nominal')
save('paths',links)
open_tab(8)
header('07    /    DDESONN + LOGISTIC REGRESSION     •     SEPTEMBER 9–18, 2022','Which senders reached the most recipients?',
       'Only review alerts appear here. Each sender is ranked by how many different accounts received these payments. A large network alone does not establish laundering.')
ctrl('Sender page',2400,21000,28700)
note('To inspect a payment, enter its First case number on tab 08. Sender page changes this table only.',33500,22300,63100,7700,navy,13)
form="""IF COUNT(IF [page]=[Parameters].[Sender page] THEN [caseid] END)>0 THEN
CASE MIN([Measure])
WHEN "0 Sender" THEN MIN(IF [page]=[Parameters].[Sender page] THEN [Sender] END)
WHEN "1 Recipients" THEN STR(COUNTD(IF [page]=[Parameters].[Sender page] THEN [recipient] END))
WHEN "2 Review alerts" THEN STR(COUNT(IF [page]=[Parameters].[Sender page] THEN [caseid] END))
WHEN "3 Detected" THEN STR(SUM(IF [page]=[Parameters].[Sender page] THEN [detected] END))
WHEN "4 False alerts" THEN STR(SUM(IF [page]=[Parameters].[Sender page] THEN 1-[detected] END))
WHEN "5 First case" THEN STR(MIN(IF [page]=[Parameters].[Sender page] THEN [caseid] END))
END END"""
mark('Sender review','paths',form,None,2400,31900,95200,55100,navy,12,('Position','Measure'))
note('Detected means the file labeled the alerted payment as laundering. False alerts are the remaining alerts. First case is the earliest alert for this sender.',2400,89400,94800,8500)
# Plain wording and one definition beside each daily chart.
open_tab(7,False)
replace(7,['06    /    DAILY MONITORING     •     SEPTEMBER 2022','Which payments went to review?',
           'Choose a model and dates. The first two charts describe the payments. The next two show what the model did. Each chart has its own scale.',
           '■  Labeled laundering','■  Unusual payments','■  Review alerts','■  Detected',
           'A payment may appear in several charts. For example, a review alert with a laundering label also counts as Detected. Do not add the four charts together.'])
for z in zones:
    if z.get('name') in ['Historical laundering','Isolation Forest anomalies','Review alerts','Laundering caught']:
        z.set('y','63200');z.set('h','28000')
    if z.get('name') in ['Selected model','Precision','Recall','F1','False alerts in period']:
        z.set('show-title','false');z.set('y','35200');z.set('h','9400')
    if z.get('param')=='[Parameters].[Model number]':z.set('param','[Parameters].[Model A]')
for i,desc in enumerate(['The historical file identifies these payments as laundering, whether or not the model raised an alert.',
    'Isolation Forest marks payments that look very different from past payments. This alone does not send them for review.',
    'The selected model sent these payments for review. Some have a laundering label and some do not.',
    'These review alerts matched payments labeled laundering. The other review alerts are false alerts.']):
    note(desc,1800+i*24400,51400,23200,11300,gray,11)
for x,lab in zip([1800,37000,52000,66500,80000],['Model A','Precision','Recall','F1','False alerts']):
    note(lab,x,31000,15500,4100,navy,12,True)
# Share Model A with the pair and executive tabs.
for col in r.findall('.//calculation'):
    formula=col.get('formula','')
    if '[Parameters].[Model number]' in formula:
        col.set('formula',formula.replace('[model_id] = [Parameters].[Model number]','[model] = [Parameters].[Model A]'))
for sheet in ws:
    dep=sheet.find(".//datasource-dependencies[@datasource='Parameters']")
    if dep is not None and any('[Parameters].[Model A]' in t.get('formula','') for t in sheet.iter('calculation')) and not any(t.get('caption')=='Model A' for t in dep):
        dep.append(deepcopy(find(params,'[Model A]')))
replace(5,['04    /    DETECTION     •     SEPTEMBER 2022','How many payments did each model detect?',
 'Choose dates to compare the same payments. Detected means a review alert matched a laundering label. False alerts had no laundering label.',
 '■  Detected','■  False alerts','■  F1 score',
 'F1 balances precision and recall. A higher score is better. The model numbers follow the full September 9–18 ranking.'])
replace(6,['05    /    USD PAYMENTS     •     SEPTEMBER 2022','How much labeled laundering did each model detect in USD?',
 'The last chart subtracts each model’s detected amount from DDESONN + Logistic, then divides by the number of selected days. Positive values favor DDESONN + Logistic.',
 'Only US dollar payments with a laundering label are counted. The amounts do not tell us how much money the bank saved.'])
for idx,labels in [(5,['Detected','False alerts','F1 score']),(6,['USD detected','USD missed','Daily USD difference from model 01'])]:
    open_tab(idx,False)
    for j,z in enumerate([n for n in zones if n.get('name')]):
        z.set('show-title','false')
        z.set('y','36800');z.set('h','49500' if idx==5 else '53200')
        note(labels[j],int(z.get('x')),31600,31400,4900,navy,13,True)
    if idx==5:
        for z in list(zones):
            if (z.findtext('formatted-text/run') or '').startswith('■'):zones.remove(z)
        note('Red shows detected payments. Orange shows false alerts. The blue chart shows F1.',2400,87300,94100,5200)
replace(9,['08    /    DDESONN + LOGISTIC REGRESSION     •     SEPTEMBER 9–18, 2022','Inspect one payment',
    'Choose a case number. This list includes every review alert and every missed laundering payment. Case numbers follow payment time.',
    'Higher scores indicate greater model suspicion. The score is rounded.','TRANSACTION AND TIME','SENDER → RECIPIENT','PAYMENT TYPE AND AMOUNT','HISTORICAL LABEL','MODEL DECISION','UNUSUAL PAYMENT CHECK','OUTCOME',
    'The unusual payment check runs separately. It cannot tell us whether a payment was laundering. The outcome compares the review decision with the file’s label.'])
# Replace fixed numerical claims with definitions, methods or data marks.
runs(0)[2].text='Choose September days 9–18. Dates update tabs 01–06. Model A also updates tabs 01 and 06.'
runs(0)[4].text='LABELED LAUNDERING'
runs(0)[5].text='USD LABELED AS LAUNDERING'
runs(0)[-1].text='The full test always covers September 9–18. Later days contain fewer payments but a much higher share labeled laundering. Changing dates can change the F1 leader.'
runs(0)[18].text='A minus B is positive when A is higher. pp means percentage points. Fewer false alerts and missed payments are better. F1 balances precision and recall.'
runs(0)[20].text='USD detected counts labeled dollar payments sent for review. Only selected dates show amounts.'
for n in runs(0):
    n.text=n.text.replace('USD flagged','USD detected').replace('Daily labeled USD detected','Daily USD detected')
for node in r.iter('calculation'):
    if 'Most USD flagged' in node.get('formula',''):
        node.set('formula',node.get('formula').replace('Most USD flagged','More USD detected'))
replace(10,['09    /    READING THE DASHBOARDS','What do the numbers mean?',
    'The file contains simulated payments. A laundering label is the answer supplied with the file. The model makes its decision without seeing that answer.',
    'Review alerts, detected payments and misses',
    'Review alerts are payments sent for investigation. Detected means the alert matched a laundering label. A false alert had no laundering label. Missed means a labeled payment received no alert.',
    'Precision, recall and F1',
    'Precision asks how many alerts were correct. Recall asks how many labeled payments the model found. F1 balances both. We calculate them from all selected payments. A blank precision means there were no alerts.',
    'How we compared models',
    'The models learned from September 3–7. We used September 8 to choose a cutoff for each model that caught as many labeled payments as possible while keeping precision at or above 70%. The cutoffs stay fixed as you change dates.',
    'Published research   /   Multi-PNA with Edge Updates',
    'The paper reports 68.16% F1. We tried to obtain the exact data release, split and predictions. The linked file had a different label rate. We cannot verify a direct comparison or compute the paper’s dollar amounts.',
    'Source   •   IBM AML-World HI-Small and arXiv 2306.11586, tables 2 and 4. We examined the test period repeatedly. Check results on new dates before relying on them.'])
runs(0)[0].text='SEPTEMBER 2022    /    RF = random forest    •    Logistic = logistic regression    •    * Autoencoder training stopped early'
runs(0)[20].text='USD detected is the value of labeled dollar payments sent for review. Actual savings are unknown.'
runs(10)[2].text='These are simulated payments. A label is the answer in the file. Isolation Forest flags payments that score as high as the most unusual 1% of training payments.'
runs(10)[6].text='Precision asks what share of alerts were correct. Recall asks what share of laundering payments were detected. F1 balances both. A blank precision means there were no alerts.'
runs(11)[-1].text='Historical payments only. Blue shows counts and rates from the simulated IBM file. This tab contains no model decisions or Citi customer data.'
for d in db:
    window=find(windows,d.get('name'))
    assert [e.tag for e in window]==['viewpoints','active','device-preview']
    shown=[z.get('name') for z in d.find('zones') if z.get('name')]
    assert sorted(shown)==sorted(n.get('name') for n in window.find('viewpoints'))
    for name in shown: find(ws,name)
    print(d.get('name'),len(shown))
assert len(set(w.get('name') for w in ws))==len(ws)
for s in ds:
    for conn in s.findall('connection'):
        assert 'Data/'+conn.get('filename') in files
ET.indent(r)
files['AML-Overview.twb']=ET.tostring(r,encoding='utf-8',xml_declaration=True)
dest=shared/'AML-Portfolio-Connected.twbx'
with ZipFile(dest,'w',8) as z:
    for k,v in files.items():z.writestr(k,v)
with ZipFile(dest) as z:
    assert z.testzip() is None
    ET.fromstring(z.read('AML-Overview.twb'))
