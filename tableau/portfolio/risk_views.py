"""Add or refresh the two financial review tabs in the connected workbook."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from copy import deepcopy as copy
import xml.etree.ElementTree as E
import re,uuid
here=Path(__file__).resolve().parent
book=here.parent/'AML-Portfolio-Connected.twbx'
with ZipFile(book) as f: files={n:f.read(n) for n in f.namelist()}
fname='AML-Portfolio-Connected.twb'
s=files[fname].decode()
r=E.fromstring(s)
def xml(node):return E.tostring(node,encoding='unicode')
def add(node,tag,**args):return E.SubElement(node,tag,{k.replace('_','-'):str(v) for k,v in args.items()})
def uid(node):add(node,'simple-id',uuid='{'+str(uuid.uuid5(uuid.NAMESPACE_URL,'aml/'+node.tag+node.get('name'))).upper()+'}')
def find(group,name):return next(t for t in group if t.get('name')==name)
ds=r.find('datasources')
params=find(ds,'Parameters')
pair=find(r.find('dashboards'),'Compare two models')
# Reuse the workbook's federated CSV connection and its physical table structure.
src=E.fromstring(xml(find(ds,'rates')).replace('ratesleaf','riskleaf').replace('rates.csv','risk.csv'))
src.attrib.update(name='risk',caption='Test period risk metrics')
src.find('.//named-connection').set('caption','Test period risk metrics')
for child in list(src):
 if child.tag not in ['connection','layout','object-graph','semantic-values']:src.remove(child)
conn=src.find('connection')
meta=conn.find('metadata-records')
templates={x.findtext('local-type'):x for x in meta if x.get('class')=='column'}
meta[:]=meta[:1]
headers='Model Period Chart Point Day Band Status Value Share Cutoff Reviews USD'.split()
types='string integer string integer string string string real real real integer real'.split()
for cs in src.findall('.//relation/columns'):
 cs.clear();cs.attrib.update(header='yes',separator=',',locale='en_US')
 for j,(k,t) in enumerate(zip(headers,types)):add(cs,'column',datatype=t,name=k,ordinal=j)
for j,(k,t) in enumerate(zip(headers,types)):
 rec=copy(templates[t])
 for tag,v in [('remote-name',k),('remote-alias',k),('local-name','['+k+']'),('ordinal',str(j))]:
  rec.find(tag).text=v
 meta.append(rec)
cols=[]
def field(k,t,dimension,formula=None):
 c=E.Element('column',name='['+k+']',datatype=t,role='dimension' if dimension else 'measure',type='nominal' if dimension else 'quantitative')
 if formula:add(c,'calculation',formula=formula,**{'class':'tableau'})
 cols.append(c)
 return c
for k,t in zip(headers,types):
 c=field(k,t,t=='string' or k=='Point')
 if k in ['Value','Share','Reviews','USD','Cutoff']:c.set('default-format',dict(Reviews='n#,##0',USD='c$#,##0.00',Cutoff='n0.000000').get(k,'p0.00%'))
for k,base,caption in [('Precision rate','Value','Precision'),('Recall rate','Share','Recall'),('Dollar rate','Value','Share of labeled USD'),('Review share','Share','Share of payments reviewed')]:
 c=field(k,'real',False,'['+base+']');c.set('caption',caption);c.set('default-format','p0.0%')
field('Miss level','string',True,'IF ISNULL([Value]) THEN "No USD" ELSEIF [Value]=0 THEN "None" ELSEIF [Value]<0.25 THEN "Low" ELSEIF [Value]<0.5 THEN "Medium" ELSE "High" END')
dep=E.Element('datasource-dependencies',datasource='Parameters')
chosen=['Model A','Model B','Start day','End day','Test period']
for k in chosen:dep.append(copy(find(params,'['+k+']')))
period='''IF [Parameters].[Test period]="Regular activity · Sep 9–10" THEN 910 ELSEIF [Parameters].[Test period]="Full test · Sep 9–18" THEN 918 ELSE 100*MIN([Parameters].[Start day],[Parameters].[End day])+MAX([Parameters].[Start day],[Parameters].[End day]) END'''
for side in 'AB':
 for kind in ['Heat','Summary','Trend','Mix','PR','Gain','Five']:
  field(kind+side,'boolean',True,f'[Chart]="{kind}" AND [Model]=[Parameters].[Model {side}] AND [Period]=({period})')
src.insert(1,copy(find(find(ds,'rates'),'[__tableau_internal_object_id__].[Migrated Data]')))
for j,c in enumerate(cols):src.insert(j+2,c)
style=E.Element('style')
rule=add(style,'style-rule',element='mark')
for k,colors in [('Status',{'Detected':'#00796B','Missed':'#CA4439'}),('Miss level',{'No USD':'#EDF1F6','None':'#B7E4DE','Low':'#FFE4AD','Medium':'#FFAC5D','High':'#BE3343'})]:
 key='[none:'+k+':nk]'
 src.insert(list(src).index(src.find('layout')),E.Element('column-instance',column='['+k+']',derivation='None',name=key,pivot='key',type='nominal'))
 enc=add(rule,'encoding',attr='color',field=key,type='palette')
 for label,color in colors.items():add(add(enc,'map',to=color),'bucket').text='"'+label+'"'
src.insert(list(src).index(src.find('semantic-values')),style)
src.insert(len(src)-1,dep)
sheets=[];dashboards=[];windows=[]
def tab(name,title,sub):
 global zones,vp
 d=E.Element('dashboard',name=name);dashboards.append(d)
 add(d,'style');add(d,'size',maxheight=1240,minheight=1240,maxwidth=1510,minwidth=1510)
 d.append(copy(pair.find('datasources')));d.append(copy(dep));zones=add(d,'zones');uid(d)
 win=E.Element('window',name=name,**{'class':'dashboard'});windows.append(win)
 vp=add(win,'viewpoints');add(win,'active',id='-1');uid(win)
 note(title,2000,500,96000,4000,19,'#103558')
 note(sub,2000,4650,96000,3600,11)
 for k,x,width in zip(chosen,[2000,26500,75500,87000,51500],[23300,23300,10800,11000,22800]):
  add(zones,'zone',id=len(zones)+1,x=x,w=width,y=8300,h=9850 if k=='Test period' else 7800,mode={'Start day':'slider','End day':'slider','Test period':'list'}.get(k,'compact'),param='[Parameters].['+k+']',type_v2='paramctrl')
def note(msg,x,y,w,h,size=11,color='#425A70'):
 a=add(zones,'zone',id=len(zones)+1,x=x,y=y,w=w,h=h,type_v2='text')
 add(add(a,'formatted-text'),'run',fontsize=size,fontcolor=color,bold=str(size>=12).lower()).text=msg
def chart(side,kind,title,x,y,w,h,metric='Value'):
 name=side+' • '+title
 node=E.Element('worksheet',name=name);sheets.append(node)
 table=add(node,'table');v=add(table,'view');sources=add(v,'datasources')
 add(sources,'datasource',name='risk',caption=src.get('caption'));add(sources,'datasource',name='Parameters')
 v.append(copy(dep));fields=add(v,'datasource-dependencies',datasource='risk')
 for c in cols:
  if c.get('datatype')!='boolean' or c.get('name')=='['+kind+side+']':fields.append(copy(c))
 def ref(k):
  isdim=find(fields,'['+k+']').get('role')=='dimension'
  key='['+('none:' if isdim else 'sum:')+k+(':nk]' if isdim else ':qk]')
  if not any(i.get('name')==key for i in fields):
   add(fields,'column-instance',column='['+k+']',derivation='None' if isdim else 'Sum',name=key,pivot='key',type='nominal' if isdim else 'quantitative')
  return '[risk].'+key
 fl=ref(kind+side)
 add(add(v,'filter',column=fl,**{'class':'categorical'}),'groupfilter',function='member',level=fl.split('.')[1],member='true')
 add(v,'aggregation',value='true');add(table,'style')
 pane=add(add(table,'panes'),'pane',selection_relaxation_option='selection-relaxation-disallow')
 add(add(pane,'view'),'breakdown',value='auto')
 mark={'Heat':'Square','Trend':'Line','PR':'Line','Gain':'Line','Mix':'Bar'}.get(kind,'Text')
 add(pane,'mark',**{'class':mark});enc=add(pane,'encodings')
 def channel(tag,k):add(enc,tag,column=ref(k))
 rows=columns=''
 if kind=='Heat':
  rows=ref('Band');columns=ref('Day');channel('color','Miss level');channel('tooltip','Value');channel('tooltip','USD')
 elif kind=='Mix':
  columns=ref('Dollar rate');channel('color','Status');channel('tooltip','USD')
 elif kind=='Trend':
  rows=ref('Dollar rate');columns=ref('Day');channel('tooltip','Value')
 elif kind in ('PR','Gain'):
  rows=ref('Precision rate' if kind=='PR' else 'Dollar rate');columns=ref('Recall rate' if kind=='PR' else 'Review share')
  channel('path','Point');channel('tooltip','Reviews');channel('tooltip','Cutoff' if kind=='PR' else 'USD')
 else:channel('text',metric)
 st=add(add(pane,'style'),'style-rule',element='mark')
 if kind not in ('Mix','Heat'):add(st,'format',attr='color',value='#007568' if side=='A' else '#43479D')
 if kind in ['Heat','Trend','Mix']:add(st,'format',attr='mark-labels-show',value='false')
 if kind=='Heat':add(st,'format',attr='size',value='1.5')
 add(st,'format',attr='font-size',value='9' if kind in ('Heat','Trend') else '13')
 add(table,'rows').text=rows;add(table,'cols').text=columns;uid(node)
 add(zones,'zone',id=len(zones)+1,x=x,y=y,w=w,h=h,name=name,show_title='false')
 add(add(vp,'viewpoint',name=name),'zoom',type='entire-view')
 win=copy(find(r.find('windows'),'Selected model'));win.set('name',name);win.remove(win.find('simple-id'));uid(win);windows.append(win)
tab('Dollar recall','Which model flagged more dollars, and how many reviews did it take?','Count recall covers all currencies. Dollar recall divides correctly flagged USD by all labeled laundering USD. These are simulated payments. Flagged amounts are not recovered funds.')
for side,x in zip('AB',[2000,51000]):
 for j,(label,key) in enumerate([('Count recall','Share'),('Dollar recall','Value'),('USD detected','USD')]):
  offset=[0,13100,26500][j];width=[13000,13300,20100][j]
  note(side+'   '+label,x+offset,18400,width,3000,12,'#103558')
  chart(side,'Summary',label,x+offset,21400,width,3800,key)
 chart(side,'Mix','USD composition',x,29600,46800,8500)
 for j,metric in enumerate(['Review alerts','False alerts']):
  left=x+23600*j
  name='Pair '+metric+' '+side
  note(metric,left,38700,11900,4000,11,'#103558')
  add(zones,'zone',id=len(zones)+1,x=left+11900,y=38300,w=10500,h=4650,name=name,show_title='false')
  add(add(vp,'viewpoint',name=name),'zoom',type='entire-view')
 chart(side,'Trend','Daily dollar recall',x,47400,46800,13000)
note('Labeled USD     •     Teal = detected     /     Red = missed     •     Compare the red segments, then check the review workload below.',2000,25900,96500,3400,12,'#103558')
note('Daily dollar recall     •     Hover for percentages. A quiet day may have only a few labeled payments.',2000,43600,95800,3500,12,'#103558')
note('Where were dollars missed?     •     Select either model above. Each cell shows the share missed within that day and payment range.',2000,61400,96500,3400,12,'#103558')
note('Teal = 0%     •     Pale yellow = under 25%     •     Orange = 25% to under 50%     •     Red = at least 50%     •     Gray = no labeled USD. Hover for details.',2000,64900,96000,3200)
for side,y in zip('AB',[68400,83700]):
 note(side,1600,y+4000,2700,4500,16,'#103558')
 chart(side,'Heat','Missed USD by payment size',4300,y,93500,14800)
tab('Review capacity','How many payments could investigators review?','These scenarios use saved test scores. They leave the original alert cutoffs unchanged. Select Custom to activate the sliders. The same dates apply to A and B.')
note('If we reviewed the highest-scored 5% of all payments, how much labeled USD would we find?',2000,18300,96500,3400,14,'#103558')
for side,x in zip('AB',[2000,51000]):
 for j,(label,key) in enumerate([('Reviews','Reviews'),('USD found','Value'),('Amount found','USD')]):
  offset=[0,12000,25400][j];width=[11900,13300,21000][j]
  note(side+'   '+label,x+offset,22200,width,3100,12,'#103558')
  chart(side,'Five',label+' at five percent',x+offset,25400,width,4000,key)
 chart(side,'PR','Precision versus recall',x,39200,46800,23400)
 chart(side,'Gain','Cumulative USD gains',x,71100,46800,22600)
note('Review counts round up to whole payments. Equal scores are ordered by transaction ID. The 5% scenario is separate from the model’s usual alert list.',2000,29600,96500,3200)
note('Precision and recall     •     A on the left, B on the right',2000,33100,96000,3300,13,'#103558')
note('Move right to catch more labeled payments. Higher points mean fewer false alerts as a share of reviews. Hover over a point for its score cutoff and review count.',2000,36400,96600,2700)
note('Cumulative gains     •     How much labeled USD is covered as the review queue grows?',2000,63500,96000,3400,13,'#103558')
note('Read left to right from the highest score down. The horizontal axis is the share of all payments reviewed. The vertical axis is the share of labeled USD found.',2000,67100,96500,3300)
note('Curves use selected points from the complete ranking. Each precision–recall point includes all payments tied at its cutoff. Validate any new rule on fresh dates.',2000,94800,96500,4300)
# Refresh only generated sections. Preserve Desktop-specific markup in the original.
for tag in ['worksheet','dashboard','window','datasource']:
 pattern=r'<'+tag+r'\b[^>]*?\bname=[\x27"](?:risk|Dollar recall|Review capacity|[AB] • [^\x27"]+)[\x27"][^>]*>.*?</'+tag+'>'
 s=re.sub(pattern,'',s,flags=re.S)
for end,items in [('datasources',[src]),('worksheets',sheets),('dashboards',dashboards)]:
 s=s.replace('</'+end+'>',''.join(map(xml,items))+'</'+end+'>',1)
pos=s.index('</window>',s.index('name="01 Executive overview"',s.index('<windows ')))+9
s=s[:pos]+''.join(xml(w) for w in windows if w.get('class')=='dashboard')+s[pos:]
s=s.replace('</windows>',''.join(xml(w) for w in windows if w.get('class')=='worksheet')+'</windows>',1)
# Match the speaking notes to the two adjacent presentation tabs.
def tab_color(match):
 tag=match[0]
 title=re.search(r""" name=['"]([^'"]+)""",tag)[1]
 color='#2676BF' if title in ('01 Executive overview','Dollar recall') else '#008477' if title=='Presenter script' else '#A89DC3' if title[:2] in ('06','07','08') else '#95A9BE'
 return re.sub(r""" tab-color=['"][^'"]+['"]""",'',tag)[:-1]+f' tab-color="{color}">'
s=re.sub(r"""<window [^>]*class=['"]dashboard['"][^>]*>""",tab_color,s)
s=re.sub('STEP [1-4] OF 4   +/   +','',s)
s=s.replace('How much work would investigators receive?', 'How much laundering did we flag?')
s=s.replace('How much laundering did we flag, and how many alerts did it take?', 'How many laundering dollars did we flag?')
s=re.sub('Use the tabs below    /    Presenter script[^<]+','Next   /   Select the blue Dollar recall tab to compare missed dollars and false alerts. The teal tab contains the presenter script.',s)
s=s.replace('Next, open 08 Investigation. Compare cases 5, 1 and 3 to see a correct alert, a false alert and a missed payment.','Open Dollar recall to compare the share of labeled dollars missed and the number of false alerts.')
guide=find(r.find('dashboards'),'Presenter script')
guide.find('size').attrib.update(minheight='830',maxheight='830',minwidth='1330',maxwidth='1330')
zones=guide.find('zones')
zones.clear()
lines=[line.strip('# *') for line in (here.parent/'Interview-Walkthrough.md').read_text().splitlines() if line.strip()]
assert len(lines)==14
note(lines[1],2700,1800,94000,5000,12,'#007668')
note(lines[0],2700,6800,94000,7300,22,'#103558')
note(lines[2],2700,14700,94300,9200,12)
for j,y in enumerate([25000,44900,64800]):
 note(lines[3+j*3],2700,y,37000,5200,13,'#1664A5')
 note(lines[4+j*3],2700,y+5400,36000,13800,11)
 note(lines[5+j*3],40500,y,56500,19300,13,'#103558')
note(lines[12],2700,85000,95000,4800,12,'#007668')
note(lines[13],2700,90000,94500,9300,11)
s=re.sub(r"""<dashboard name=['"]Presenter script['"]>.*?</dashboard>""",lambda _:xml(guide),s,flags=re.S)
# Bring the two dollar totals up to the opening row beside missed USD and recall.
def arrange(match):
 node=E.fromstring(match[0])
 by_id={int(z.get('id')):z for z in node.iter('zone')}
 for y,row in [(28300,[29,25,34,27]),(40200,[21,36,11,15])]:
  for j,key in enumerate(row):
   for inc in (0,1):
    by_id[key+inc].attrib.update(x=str(2300+24000*j),y=str(y+4100*inc))
 return xml(node)
s=re.sub(r'''<dashboard name=['"]01 Executive overview['"]>.*?</dashboard>''',arrange,s,flags=re.S)
# Hide support tabs without deleting the worksheets used by dashboards.
def support_tab(match):
 tag=re.sub(r""" (?:hidden|tab-color)=['"][^'"]*['"]""",'',match[0])
 return tag[:-1]+' hidden="true" tab-color="#30C9BF">'
s=re.sub(r"""<window [^>]*class=['"]worksheet['"][^>]*>""",support_tab,s)
navy,accent='#183B59','#00766D'
executive=find(r.find('dashboards'),'01 Executive overview')
summary_names={z.get('name') for z in executive.iter('zone') if z.get('name')}
def quiet_sheet(m):
 if m[1] not in summary_names:return m[0]
 color=accent if m[1] in ('Summary USD detected','Dollar recall KPI') else navy
 return re.sub(r"""(attr=['"]color['"] value=['"])#[0-9A-Fa-f]{6}""",lambda t:t[1]+color,m[0])
s=re.sub(r"""<worksheet name=['"]([^'"]+)['"]>.*?</worksheet>""",quiet_sheet,s,flags=re.S)
s=re.sub(r"""<dashboard name=['"]01 Executive overview['"]>.*?</dashboard>""",
         lambda m:re.sub(r"""fontcolor=['"]#[0-9a-fA-F]{6}['"]""",'fontcolor="'+navy+'"',m[0]),s,flags=re.S)
files[fname]=s.encode()
files['Data/Data/risk.csv']=(here/'data/risk.csv').read_bytes()
check=E.fromstring(s)
assert len(check.find('dashboards'))==15
assert len(check.find('worksheets'))==127+len(sheets)
with ZipFile(book.with_suffix('.tmp'),'w',ZIP_DEFLATED) as out:
 for k,v in files.items():out.writestr(k,v)
book.with_suffix('.tmp').replace(book)
