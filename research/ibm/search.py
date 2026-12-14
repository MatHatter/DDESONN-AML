"""Shared two-round search, then independent five-seed runs."""
import csv
from pathlib import Path
import random
import sys

root=Path('artifacts/ibm')
methods=['DDESONN','Keras']
fields=['id','seed','width','lr','positive','drop','epochs']
def write(stage, rows):
    with (root/(stage+'.csv')).open('w') as f:
        w=csv.writer(f)
        w.writerow(fields)
        w.writerows(rows)

def winner(method, stages):
    rows=[]
    for stage in stages:
        for row in csv.DictReader((root/(stage+'.csv')).open()):
            curve=list(csv.DictReader((root/(row['id']+'-'+method+'.curve')).open()))
            rows.append((max(float(z['f1']) for z in curve),row))
    return max(rows,key=lambda pair:pair[0])[1]

rng=random.Random(71)
stage=sys.argv[1]
if stage=='wide':
    # Include the published repository's PNA loss ratio and broader dense model weights.
    write(stage,[(f'w{i}',71,rng.choice([6,8,12]),rng.choice([.002,.006,.012]),
                  pos,rng.choice([0,.05,.1]),3)
                 for i,pos in enumerate([7.077633468006714/1.0003967674742307,12,50,150,400,900])])
elif stage=='narrow':
    rows=[]
    for m in methods:
        a=winner(m,['wide'])
        for factor in [.7,1.4]:
            rows.append((f'n{len(rows)}',71,int(a['width']),float(a['lr'])*rng.uniform(.7,1.3),
                         float(a['positive'])*factor,float(a['drop']),3))
    write(stage,rows)
elif stage=='final':
    chosen=[winner(m,['wide','narrow']) for m in methods]
    write(stage,[(m+str(seed),seed,a['width'],a['lr'],a['positive'],a['drop'],100)
                 for m,a in zip(methods,chosen) for seed in range(1,6)])
