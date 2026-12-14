import sys, shutil
from pathlib import Path
import numpy as np
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPRegressor
from sklearn.ensemble import RandomForestClassifier

name=sys.argv[1]
base=Path('artifacts/keras140')
out=Path('artifacts/combo140')/name
names=(base/'columns.txt').read_text().splitlines()
use=np.array(names)!='iso'
assert use.sum()==96
def inputs(tag):
    return np.memmap(base/f'{tag}.x','<f8','r').reshape(97,-1).T
_,days,y=np.fromfile(base/'train.meta','<f8').reshape(3,-1)
assert len(y)==140117 and y.sum()==2297 and set(days)==set(range(3,8))
x=inputs('train')[:,use].astype('f4')
def fit(mask):
    a,b=x[mask],y[mask]
    scale=None
    if name in ('logistic','autoencoder'):
        scale=StandardScaler().fit(a if name=='logistic' else a[b==0])
        a=scale.transform(a)
    if name=='logistic':
        model=LogisticRegression(max_iter=1000)
    elif name=='autoencoder':
        model=MLPRegressor(hidden_layer_sizes=(32,8,32),max_iter=60,random_state=42)
        model.fit(a[b==0],a[b==0])
        return model,scale
    elif name=='forest':
        model=RandomForestClassifier(n_estimators=200,min_samples_leaf=3,n_jobs=3,random_state=42)
    elif name=='catboost':
        from catboost import CatBoostClassifier
        model=CatBoostClassifier(iterations=200,depth=5,learning_rate=.08,thread_count=3,
                                 random_seed=42,verbose=False,allow_writing_files=False)
    elif name=='lightgbm':
        from lightgbm import LGBMClassifier
        model=LGBMClassifier(n_estimators=200,max_depth=5,learning_rate=.08,
                             random_state=42,n_jobs=3,verbosity=-1)
    else:
        raise ValueError(name)
    return model.fit(a,b,sample_weight=1+y[mask]),scale

def predict(pair,a):
    model,scale=pair
    if scale is not None:
        a=scale.transform(a)
    if name=='autoencoder':
        return np.log1p(np.mean((model.predict(a)-a)**2,axis=1))
    if name=='lightgbm':
        return model.booster_.predict(a,num_threads=3)
    return model.predict_proba(a)[:,1]

scores=np.full(len(y),np.nan)
for day in range(4,8):
    scores[days==day]=predict(fit(days<day),x[days==day])
    print(name,day,flush=True)
assert np.array_equal(np.isnan(scores),days==3)
mu,sd=np.nanmean(scores),np.nanstd(scores,ddof=1)
assert sd>0
full=fit(days<=7)
for tag,n in [('train',140117),('valid',482773),('test',863900)]:
    a=inputs(tag)
    assert len(a)==n
    p=scores.copy() if tag=='train' else np.concatenate([
        predict(full,a[i:i+50000][:,use].astype('f4')) for i in range(0,n,50000)])
    if tag=='train':
        p[days==3]=mu
    z=(p-mu)/sd
    assert len(z)==n and np.isfinite(z).all()
    shutil.copyfile(base/f'{tag}.meta',out/f'{tag}.meta')
    with (out/f'{tag}.x').open('wb') as f:
        with (base/f'{tag}.x').open('rb') as src:
            shutil.copyfileobj(src,f)
        z.astype('<f8').tofile(f)
(out/'columns.txt').write_text('\n'.join(names+['past_'+name])+'\n')
