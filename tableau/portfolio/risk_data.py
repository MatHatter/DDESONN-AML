"""Run from the project root with original artifacts, after scoring. No refitting."""
from pathlib import Path
import runpy,csv
import numpy as np
here=Path(__file__).resolve().parent
ctx=runpy.run_path(str(here/'data.py'))
days,ids,y,amount,models,base,root,score=[ctx[k] for k in ('days','ids','y','amount','models','base','root','score')]
out=here/'data'/'risk.csv'
with out.open('w',newline='') as stream:
 w=csv.writer(stream)
 w.writerow('Model,Period,Chart,Point,Day,Band,Status,Value,Share,Cutoff,Reviews,USD'.split(','))
 for r in models:
  m,f=r['method'],r['feature']
  path={'None':base,'XGBoost':root/'xgb140','logistic + forest':root/'combo140/dual140'}.get(f,root/'combo140'/f)
  p=(score(base,'DDESONN')+score(base,'Keras'))/2 if f=='50/50' else score(path,m)
  alert=p>=float(r['cutoff'])
  order=np.lexsort((ids,-p))
  bins=np.digitize(amount,[100000,1000000,10000000,100000000])
  bands=['5  Under $1K','4  $1K to <$10K','3  $10K to <$100K','2  $100K to <$1M','1  $1M and up']
  print(r['name'],flush=True)
  for l in range(9,19):
   for h in range(l,19):
    idx=order[(days[order]>=l)&(days[order]<=h)]
    n=len(idx)
    tp=y[idx].cumsum(); money=amount[idx].cumsum(); total=money[-1]
    def row(chart,point=0,day='-',band='-',status='-',v=0,x=0,t=0,k=0,u=0):
     w.writerow([r['name'],100*l+h,chart,point,day,band,status,'' if v is None else round(float(v),10),round(float(x),10),float(t),int(k),int(u)/100])
    def ratio(a,b):return a/b if b else None
    count=alert[idx].sum()
    caught=money[count-1] if count else 0
    if total:
     for label,value in [('Detected',caught),('Missed',total-caught)]:
      row('Mix',status=label,v=value/total,u=value)
    row('Summary',v=ratio(caught,total),x=tp[count-1]/tp[-1] if count else 0,k=count,u=caught,t=r['cutoff'])
    for d in range(l,h+1):
     j=idx[(days[idx]==d)&(amount[idx]>0)]
     day=f'Sep {d:02}'
     row('Trend',d,day,v=ratio(amount[j][alert[j]].sum(),amount[j].sum()))
     for b,band in enumerate(bands):
      a=j[bins[j]==b]; loss=amount[a][~alert[a]].sum()
      row('Heat',d,day,band,v=ratio(loss,amount[a].sum()),u=loss)
    # Keep score ties together. Thin only the plotted coordinates.
    ends=np.r_[np.flatnonzero(np.diff(p[idx])),n-1]
    pick=np.unique(np.r_[np.arange(0,len(ends),max(1,len(ends)//50)),np.searchsorted(tp[ends],np.linspace(1,tp[-1],151)),len(ends)-1])
    for j in ends[pick]:
     row('PR',j+1,v=tp[j]/(j+1),x=tp[j]/tp[-1],t=p[idx[j]],k=j+1)
    for k in np.unique(np.r_[0,np.ceil(n*np.array([.0001,.0005,.001,.002,.005,.01,.02,.03,.04,.05,.075]+list(np.arange(.1,1,.025)))).astype(int).clip(0,n),n]):
     value=money[k-1] if k else 0
     row('Gain',k,v=ratio(value,total),x=k/n,k=k,u=value)
    k=(n+19)//20
    row('Five',k,v=ratio(money[k-1],total),x=k/n,k=k,u=money[k-1])
