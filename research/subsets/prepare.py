import sys
from pathlib import Path
import numpy as np
from shutil import copyfile
groups={'A':[0,1,2,3,6,7,8,9],'E':[12,13,14,15,16],'D':[4,5,10,11],'R':[17,18]}
assert sorted(sum(groups.values(),[]))==list(range(19))
mask=int(sys.argv[1])
src=Path('artifacts/pna4')
dest=Path('artifacts/subsets')/str(mask)
dest.mkdir(exist_ok=True)
cols=list(range(80))+sorted(80+j for i,g in enumerate(groups.values()) if mask&(1<<i) for j in g)
names=(src/'columns.txt').read_text().splitlines()
(dest/'columns.txt').write_text(''.join(names[i]+'\n' for i in cols))
for tag,n in [('train',48237),('valid',482773),('test',863900)]:
    copyfile(src/(tag+'.meta'),dest/(tag+'.meta'))
    x=np.memmap(src/(tag+'.x'),'<f8','r').reshape(99,n)
    with (dest/(tag+'.x')).open('wb') as f:
        for i in cols:
            x[i].tofile(f)
