import csv,io,zipfile
from pathlib import Path
from copy import deepcopy
import xml.etree.ElementTree as E
folder=Path('artifacts/tableau')
with zipfile.ZipFile(folder/'AML-Portfolio-September.twbx') as z:
    files={k:z.read(k) for k in z.namelist()}
r=E.fromstring(files['AML-Overview.twb'])
rows=list(csv.DictReader(io.StringIO(files['Data/AML-model-daily.csv'].decode())))
names=sorted(set(t['model'] for t in rows))
assert len(names)==16
params=r.find("datasources/datasource[@name='Parameters']")
src=r.find("datasources/datasource[@name='comparison']")
sheets,windows=r.find('worksheets'),r.find('windows')
dash=r.find('dashboards')[0]
wnd=windows.find("window[@name='%s']"%dash.get('name'))
for n in (dash,wnd):n.set('name','Compare two models')
dash.find('size').attrib.update(minheight='1540',maxheight='1540')
zones=dash.find('zones')
zones.clear()
views=wnd.find('viewpoints')
def add(node,tag,**kw):
    return E.SubElement(node,tag,{k.replace('_','-'):str(v) for k,v in kw.items()})
def zone(x,y,w,h,**kw):
    assert x+w<=100000 and y+h<=100000
    return add(zones,'zone',id=len(zones)+1,x=x,y=y,w=w,h=h,**kw)
navy,blue,teal,red,orange,gray='#103558','#1765A9','#006D68','#AC233C','#AB4807','#435F77'
def text(s,x,y,w,h,c=navy,size=12,b=False):
    n=zone(x,y,w,h,type_v2='text')
    add(add(n,'formatted-text'),'run',fontcolor=c,fontsize=size,bold=str(b).lower()).text=s
for idx,side in enumerate('AB'):
    name='Model '+side
    val='"'+names[idx]+'"'
    p=add(params,'column',name='['+name+']',caption=name,datatype='string',role='dimension',type='nominal',value=val,param_domain_type='list')
    add(p,'calculation',**{'class':'tableau'},formula=val)
    members=add(p,'members')
    for m in names:add(members,'member',value='"'+m+'"')
for name,x,w in [('Model A',2200,30000),('Model B',33300,30000),('Start day',64500,15800),('End day',81900,15800)]:
    zone(x,9500,w,5900,type_v2='paramctrl',param=f'[Parameters].[{name}]')
dates='([day] >= MIN([Parameters].[Start day], [Parameters].[End day]) AND [day] <= MAX([Parameters].[Start day], [Parameters].[End day]))'
def total(s,k):
    return f'SUM(IF {dates} AND [model] = [Parameters].[Model {s}] THEN [{k}] END)'
def metrics(s):
    t,l,c,a,f,u,v=[total(s,k) for k in ('transactions','labeled','caught','alerts','false_alerts','usd_caught','usd_missed')]
    return [f'(2.0*{c}/({a}+{l}))',f'(IF {a}>0 THEN {c}/{a} END)',f'({c}/{l})',a,c,f,f'({l}-{c})',u,v,f'({u}/(1+ABS([Parameters].[End day]-[Parameters].[Start day])))']
A,B=metrics('A'),metrics('B')
physical=[c for c in src.findall('column') if c.find('calculation') is None]
def mark(title,formula,fmt,x,y,w,h,color,size=14,daily=False):
    string=fmt is None
    typ='nominal' if string else 'quantitative'
    field='Pair '+title
    col=add(src,'column',name=f'[{field}]',datatype='string' if string else 'real',role='dimension' if string else 'measure',type=typ)
    if fmt:col.set('default-format',fmt)
    add(col,'calculation',**{'class':'tableau'},formula=formula)
    node=deepcopy(sheets.find("worksheet[@name='Selected model']"))
    node.set('name',field)
    inst=f"[usr:{field}:{'nk' if string else 'qk'}]"
    for dep in node.findall('.//datasource-dependencies'):
        if dep.get('datasource')=='Parameters':
            dep[:]=[deepcopy(c) for c in params if c.get('caption') in ['Model A','Model B','Start day','End day']]
        else:
            dep[:]=deepcopy(physical+[col])
            add(dep,'column-instance',column=f'[{field}]',derivation='User',name=inst,pivot='key',type=typ)
            if daily:
                add(dep,'column-instance',column='[date]',derivation='None',name='[none:date:nk]',pivot='key',type='nominal')
                node.find('table/rows').text='[comparison].[none:date:nk]'
    node.find('.//encodings/text').set('column','[comparison].'+inst)
    node.find(".//format[@attr='color']").set('value',color)
    node.find(".//format[@attr='font-size']").set('value',str(size))
    sheets.append(node)
    wnode=deepcopy(windows.find("window[@name='Selected model']"))
    wnode.set('name',field)
    windows.insert(list(windows).index(wnd),wnode)
    add(add(views,'viewpoint',name=field),'zoom',type='entire-view')
    zone(x,y,w,h,name=field,show_title='false')
text('AML     /     HEAD-TO-HEAD                                      SEPTEMBER 2022     •     HI-SMALL',2300,1200,94000,3000,teal,12,True)
text('Compare two models',2300,4050,37500,4800,navy,23,True)
text('Choose models and days 9–18. Set both days equal for one date. RF means random forest.',40400,5100,58500,3800,gray,12)
lo='MIN([Parameters].[Start day], [Parameters].[End day])'
hi='MAX([Parameters].[Start day], [Parameters].[End day])'
period=f'("Sep " + STR({lo}) + (IF {lo} = {hi} THEN "" ELSE "–" + STR({hi}) END) + ", 2022")'
def leader(i,label):
    diff=f'ROUND({A[i]} - {B[i]}, 8)'
    return f'{period} + "   |   {label}   ·   " + (IF {diff} > 0 THEN [Parameters].[Model A] ELSEIF {diff} < 0 THEN [Parameters].[Model B] ELSE "Tie" END)'
mark('F1 leader',leader(0,'F1 leader'),None,2000,15700,47300,3700,teal,13)
mark('USD leader',leader(7,'Most USD flagged'),None,50000,15700,47700,3700,red,13)
for i,(title,key,fmt) in enumerate([('TRANSACTIONS','transactions','n#,##0'),('HISTORICAL LABELS','labeled','n#,##0'),('LABELED USD','usd_labeled','c$#,##0.00')]):
    x=2300+i*32000
    text(title,x,20400,14500,2900,blue,11,True)
    mark(title,total('A',key),fmt,x+14300,19500,16100,3700,blue,13)
xs=[22500,48500,74500]
text('SELECTED PERIOD',2300,24300,19300,3000,gray,11,True)
for i,v in enumerate(['A','B']):
    mark('Name '+v,'MIN([Parameters].[Model '+v+'])',None,xs[i],23300,25400,3900,navy,13)
text('A  MINUS  B',78900,24300,19000,3100,teal,12,True)
for i,label in enumerate(['F1','Precision','Recall','Review alerts','Detected','False alerts','Missed','USD flagged','USD missed','USD flagged / day']):
    y=27600+3650*i
    color=[teal,navy,navy,orange,red,orange,blue,red,blue,red][i]
    text(label,2300,y+480,19700,3000,color,13,True)
    for j,expr in enumerate([A[i],B[i],f'({A[i]} - {B[i]})']):
        fmt='p0.00%' if i<3 else 'n#,##0' if i<7 else 'c$#,##0.00'
        if j==2 and i<3:
            expr='100 * '+expr
            fmt='n0.00" pp"'
        mark(label.replace('/','per')+' '+['A','B','difference'][j],expr,fmt,xs[j],y,25000 if j<2 else 23300,3450,teal if j==2 else navy,14)
text('Rate differences are percentage points (pp). Positive values mean A is higher. A lower number of missed payments or false alerts is preferable.',2300,64600,95500,3100,gray,11)
text('Daily labeled USD flagged',2300,68100,35100,3500,navy,17,True)
text('Only selected days show amounts. Flagged payment value measures exposure. Bank savings are unknown.',36300,68500,61000,3300,gray,11)
for i,(title,expr) in enumerate([('MODEL A',A[7]),('MODEL B',B[7]),('A  MINUS  B',f'{A[7]} - {B[7]}')]):
    x=2300+i*32100
    text(title,x,72200,30000,2700,teal,11,True)
    mark('Daily '+str(i),expr,'c$#,##0.00',x,74900,30500,18100,navy if i<2 else teal,11,True)
full=leader(0,'F1 leader').replace(dates,'([day] >= 9 AND [day] <= 18)').replace(period,'"Full test   /   Sep 9–18, 2022"')
mark('Full period reference',full,None,1800,93700,47300,5100,navy,12)
text('The full test includes 655 labeled payments from September 11–18. Changing the dates can change which model leads.',50200,93800,47800,5900,gray,12)
for d in r.find('dashboards'):
    name=d.get('name')[:2]
    runs=list(d.iter('run'))
    if name in ('01','02','03','07','08'):
        runs[0].text=runs[0].text.split('    /    HI–SMALL')[-1].strip(' +').split('    /    ')[-1].split('    ')[0]+'     /     FIXED TEST PERIOD     •     SEP 9–18, 2022'
        if name in ('07','08'):runs[0].text+='     /     MODEL 01'
        if name=='03':runs[0].text+='     /     VALIDATION     •     SEP 8, 2022'
    if name=='02':runs[1].text='September 9–18, 2022   /   Full test F1 rankings'
for n in r.findall('.//run'):
    if (n.text or '').startswith('See Sep 09–10 comparison'):
        n.text='Use Compare two models for any two configurations. Set Start day to 9 and End day to 10 for the busy days. Set End day to 18 for the full test period.'
E.indent(r)
files['AML-Overview.twb']=E.tostring(r,encoding='utf-8',xml_declaration=True)
target=folder/'AML-Portfolio-Dated.twbx'
with zipfile.ZipFile(target,'w',8) as z:
    for k,v in files.items():z.writestr(k,v)
with zipfile.ZipFile(target) as z:
    assert z.testzip() is None
    tree=E.fromstring(z.read('AML-Overview.twb'))
    assert [w.get('name') for w in tree.find('windows') if w.get('class')=='dashboard']==[d.get('name') for d in tree.find('dashboards')]
    assert set(n.get('name') for n in views)==set(n.get('name') for n in zones if n.get('name'))
    print(target,len(views))
