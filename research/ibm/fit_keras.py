import csv
import os
from pathlib import Path
import sys
import numpy as np

root=Path('artifacts/ibm')
os.environ.update(KERAS_BACKEND='jax',JAX_PLATFORMS='cpu',KERAS_HOME=str(root.resolve()/'home'))
import keras

def load(tag):
    x=np.fromfile(root/(tag+'.x'),dtype='<f4').reshape(6,-1).T.copy()
    y=np.fromfile(root/(tag+'.y'),dtype='<i4').astype('float32')
    return x,y

def build(job):
    h=int(job['width'])
    keras.utils.set_random_seed(int(job['seed']))
    model=keras.Sequential([keras.Input((6,)),keras.layers.Dense(h,activation='relu'),
        keras.layers.Dropout(float(job['drop'])),keras.layers.Dense(1,activation='sigmoid')])
    a=np.fromfile(root/(job['id']+'.init'),dtype='<f8')
    model.set_weights([a[:6*h].reshape((6,h),order='F'),a[6*h:7*h],a[7*h:8*h,None],a[8*h:]])
    model.compile(optimizer=keras.optimizers.Adam(float(job['lr']),epsilon=1e-8),
                  loss=keras.losses.BinaryCrossentropy(reduction='sum'),jit_compile=True)
    return model

def score(model,x):
    return np.concatenate([np.asarray(model(x[i:i+65536],training=False)).ravel()
                           for i in range(0,len(x),65536)]).astype('<f8')

def fit(job,x,y,v,vy):
    stem=str(root/(job['id']+'-Keras'))
    model=build(job)
    best=-1
    with open(stem+'.curve','w') as f:
        writer=csv.writer(f)
        writer.writerow(['epoch','f1','tp','alerts'])
        for epoch in range(1,int(job['epochs'])+1):
            order=np.fromfile(root/f'order{epoch}',dtype='<i4')
            assert len(order)==len(y)
            labels=y[order]
            w=1+(float(job['positive'])-1)*labels
            cut=len(y)//8192*8192
            full=w[:cut].reshape(-1,8192)
            full/=full.sum(axis=1,keepdims=True)
            w[cut:]/=w[cut:].sum()
            model.fit(x[order],labels[:,None],sample_weight=w,batch_size=8192,
                      epochs=1,shuffle=False,verbose=0)
            s=score(model,v)
            assert np.isfinite(s).all()
            tp=int(vy[s>.5].sum())
            f1=2*tp/(int((s>.5).sum())+int(vy.sum()))
            writer.writerow([epoch,f1,tp,int((s>.5).sum())])
            print(stem,epoch,f1,flush=True)
            if f1>best:
                best,at=f1,epoch
                model.save_weights(stem+'.weights.h5')
            if epoch-at>=4:
                break
    keras.backend.clear_session()

if __name__=='__main__':
    stage=sys.argv[1]
    if stage=='predict':
        for job in csv.DictReader((root/'final.csv').open()):
            stem=str(root/(job['id']+'-Keras'))
            model=build(job)
            model.load_weights(stem+'.weights.h5')
            for tag in ['valid','test']:
                score(model,load(tag)[0]).tofile(stem+'-'+tag+'.bin')
    else:
        x,y=load('train')
        v,vy=load('valid')
        for job in csv.DictReader((root/(stage+'.csv')).open()):
            if stage!='final' or job['id'].startswith('Keras'):
                fit(job,x,y,v,vy)
