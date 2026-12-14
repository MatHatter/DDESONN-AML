"""Compare matched seeds with the earlier six-input experiment."""
from pathlib import Path
import csv
from statistics import mean, stdev

out=Path('research/engineered80')
def index(path):
    with path.open() as stream:
        rows=list(csv.DictReader(stream))
    by_key={(r['recipe'],r['method'],r['split'],r['seed']):r for r in rows}
    assert len(by_key)==len(rows)==40
    return by_key

old=index(Path('research/ibm/metrics.csv'))
new=index(out/'metrics.csv')
assert old.keys()==new.keys()
def percent(x):
    return f'{100*x:.2f}'

lines=['| Settings from | Model | Precision | Recall | Six-input F1 | 80-input F1 ± SD | Change (pp) | Average precision |',
       '|---|---|---:|---:|---:|---:|---:|---:|']
for recipe in ('DDESONN','Keras'):
    for model in ('DDESONN','Keras'):
        keys=[(recipe,model,'test',str(i)) for i in range(1,6)]
        def values(field,source=new):
            return [float(source[k][field]) for k in keys]
        before=mean(values('f1',old))
        after=mean(values('f1'))
        cells=[recipe,model,percent(mean(values('precision'))),percent(mean(values('recall'))),
               percent(before),percent(after)+' ± '+percent(stdev(values('f1'))),
               f'{100*(after-before):+.2f}',percent(mean(values('average_precision')))]
        lines.append('| '+' | '.join(cells)+' |')
(out/'results.md').write_text('# Test percentages across five seeds per row\n\n'+'\n'.join(lines)+'\n')
