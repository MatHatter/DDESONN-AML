"""Show validation winners and same-settings comparisons without test selection."""
import csv
from pathlib import Path

out=Path('research/pna4')
def read(path):
    with path.open() as f:
        return {(r['method'],r['key']):r for r in csv.DictReader(f)
                if r['window']=='full' and r['seed']=='ensemble' and r['rule']=='floor70'}

old=read(Path('benchmark/payment_test.csv'))
new=read(out/'test.csv')
fields=['precision','recall','f1','average_precision']
rows=[]
for method in ['DDESONN','Keras']:
    def winner(data):
        result,=[r for (m,k),r in data.items() if m==method and r['chosen']=='TRUE']
        return result
    control=winner(old)
    for comparison,a,b in [('validation winner',control,winner(new))]+[
        ('fixed settings',old[method,k],new[method,k])
        for k in ['h24-r0.060-e64','h24-r0.125-e64'] if (method,k) in old and (method,k) in new]:
        row=dict(method=method,comparison=comparison,baseline=a['key'],candidate=b['key'])
        for field in fields:
            before,after=float(a[field]),float(b[field])
            row[field+'_before']=round(100*before,4)
            row[field+'_after']=round(100*after,4)
            row[field+'_change_pp']=round(100*(after-before),4)
        rows.append(row)

with (out/'comparison.csv').open('w') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
