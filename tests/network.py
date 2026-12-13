"""Check path ordering, cycle closure and timestamp isolation."""
from python.network import generate, names
import numpy as np

def run(rows):
    data = np.zeros((10,len(names)))
    generate(rows,{'a':(0,3),'c':(0,3)},data)
    return data

def edge(i,t,a,b):
    return (i,t,a,b,True,10,'USD')

prefix = [edge(1,2880,'a','b'),edge(2,2881,'b','c')]
close = edge(3,2882,'c','a')
first = run(prefix+[close])
row = dict(zip(names,first[3]))
assert row['cycle_close']==row['cycle_recent']==row['hop_sources']==1
assert row['leiden_same']==row['dynamic_pass']==row['dynamic_in']==1
np.testing.assert_array_equal(first[3],run(prefix+[close,edge(4,2883,'d','a')])[3])
assert run([prefix[0],edge(2,2882,'b','c'),close])[3,names.index('cycle_close')]==0
assert run(prefix+[edge(3,2882,'c','d')])[3,names.index('cycle_close')]==0
assert run(prefix+[edge(3,14000,'c','a')])[3,names.index('cycle_close')]==0
