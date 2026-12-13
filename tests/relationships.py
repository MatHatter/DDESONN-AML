from python.relationships import generate,columns
import numpy as np
def compute(events):
    a=np.zeros((8,len(columns)))
    generate(events,a)
    return dict(zip(columns,a[3]))
edges=[(1,2880,'a','c',100,'USD'),(2,2890,'d','b',250,'USD'),
       (3,2900,'a','b',104,'USD')]
r=compute(edges)
assert r['similar_split']==1 and r['similar_collection']==0
assert r['both_established']==1 and r['payer_rapid']==1
assert r==compute(edges+[(4,2900,'a','b',104,'USD'),(5,2910,'a','d',106,'USD')])
assert r==compute(edges[:2]+[(4,2900,'a','b',104,'USD'),edges[-1]])
