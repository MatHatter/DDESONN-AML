"""Matched full-batch Keras run. R scores both frameworks with the same functions."""
import csv
import os
from pathlib import Path
os.environ.update(KERAS_BACKEND='jax', KERAS_X64_MODE='explicit_x64', JAX_PLATFORMS='cpu')
out = Path(os.environ.get("MATCH_DIR","artifacts/keras"))
os.environ['KERAS_HOME'] = str(out.resolve() / 'home')
import keras
import numpy as np

keras.config.set_x64_mode('explicit_x64')
keras.config.set_floatx('float64')

def matrix(file, p):
    return np.fromfile(out/file,dtype='<f8').reshape((-1,p),order='F').copy()

width = len((out/'columns.txt').read_text().splitlines())
x = matrix('train.x',width)
y = matrix('train.meta',3)[:,2:3]
assert x.shape == (48237,width) and y.sum()==2297
weights = 1 + y[:,0]


def run(seed,hidden,rate,epochs,prefix,tags,train):
    keras.utils.set_random_seed(seed)
    reg = keras.regularizers.L1(.00028)
    model = keras.Sequential([
        keras.Input(shape=(width,),dtype='float64'),
        keras.layers.Dense(hidden,activation='relu',kernel_regularizer=reg),
        keras.layers.Dropout(.1,seed=seed),
        keras.layers.Dense(1,activation='sigmoid',kernel_regularizer=reg)])
    a = np.fromfile(out/f'{prefix}.init',dtype='<f8')
    split = width*hidden
    params = [a[:split].reshape((width,hidden),order='F'),a[split:split+hidden],
              a[split+hidden:split+2*hidden,None],a[split+2*hidden:]]
    model.set_weights(params)
    for before, after in zip(params,model.get_weights()):
        np.testing.assert_array_equal(before,after)
        assert after.dtype == np.float64
    checkpoint = out/f'{prefix}.weights.h5'
    if train:
        model.compile(optimizer=keras.optimizers.Adagrad(
            learning_rate=rate,initial_accumulator_value=0.,epsilon=1e-7),
            loss=keras.losses.BinaryCrossentropy(reduction='sum'),jit_compile=True)
        for epoch in range(epochs):
            loss = model.train_on_batch(x,y,sample_weight=weights)
            assert np.isfinite(loss)
        assert int(model.optimizer.iterations.numpy())==epochs
        model.save_weights(checkpoint)
    else:
        model.load_weights(checkpoint)
        # Confirm that the restored checkpoint generated the validation predictions.
        v = matrix('valid.x',width)
        saved = np.fromfile(out/f'{prefix}-Keras-valid.bin',dtype='<f8')
        for i in range(0,len(v),50000):
            restored = np.asarray(model(v[i:i+50000],training=False)).ravel()
            np.testing.assert_allclose(restored,saved[i:i+50000],rtol=1e-12,atol=1e-12)
        del v
    for tag in tags:
        data = matrix(tag+'.x',width)
        scores = np.concatenate([np.asarray(model(data[i:i+50000],training=False)).ravel()
                                 for i in range(0,len(data),50000)])
        assert scores.dtype == np.float64 and np.isfinite(scores).all()
        name = f'{prefix}-Keras' if grid_mode else f'Keras-{seed}'
        scores.astype('<f8').tofile(out/f'{name}-{tag}.bin')
    print('Completed',prefix,flush=True)

grid_mode = os.environ.get('GRID_PHASE')
if grid_mode:
    assert grid_mode in ('valid','test')
    with (out/'grid.csv').open() as f:
        tasks = list(csv.DictReader(f))
    if grid_mode=='test':
        keys = (out/'test_keys.txt').read_text().splitlines()
        tasks = [t for t in tasks if t['key'] in keys]
    for t in tasks:
        run(int(t['seed']),int(t['hidden']),float(t['rate']),int(t['epochs']),
            t['key']+'-'+t['seed'],[grid_mode],grid_mode=='valid')
else:
    for seed in (42,43,44):
        run(seed,12,.06,128,str(seed),('valid','test'),True)
