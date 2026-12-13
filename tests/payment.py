from python.payment import generate, names
import numpy as np

def features(events):
    data=np.zeros((9,len(names)))
    generate(events,data)
    return dict(zip(names,data[4]))

past=[(1,2870,'a','b',100,'USD'),(2,2871,'c','b',50,'USD'),(3,2872,'d','b',90,'EUR')]
current=(4,2880,'b','e',140,'USD')
row=features(past+[current])
assert row['in_peers']==2 and row['in_total_match']==1 and row['in_match']==0
assert row==features(past+[(5,2880,'z','b',140,'USD'),current,(6,2881,'q','b',110,'USD')])
assert features(past+[(4,6000,'b','e',140,'USD')])['in_peers']==0
