"""Matched full-batch Keras run. R scores both frameworks with the same functions."""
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
for seed in (42,43,44):
    keras.utils.set_random_seed(seed)
    reg = keras.regularizers.L1(.00028)
    model = keras.Sequential([
        keras.Input(shape=(width,),dtype='float64'),
        keras.layers.Dense(12,activation='relu',kernel_regularizer=reg),
        keras.layers.Dropout(.1,seed=seed),
        keras.layers.Dense(1,activation='sigmoid',kernel_regularizer=reg)])
    a = np.fromfile(out/f'{seed}.init',dtype='<f8')
    split = width*12
    params = [a[:split].reshape((width,12),order='F'),a[split:split+12],
              a[split+12:split+24,None],a[split+24:]]
    model.set_weights(params)
    for before, after in zip(params,model.get_weights()):
        np.testing.assert_array_equal(before,after)
        assert after.dtype == np.float64
    model.compile(optimizer=keras.optimizers.Adagrad(
        learning_rate=.06,initial_accumulator_value=0.,epsilon=1e-7),
        loss=keras.losses.BinaryCrossentropy(reduction='sum'),jit_compile=True)
    for epoch in range(128):
        loss = model.train_on_batch(x,y,sample_weight=weights)
        assert np.isfinite(loss)
    assert int(model.optimizer.iterations.numpy())==128
    model.save_weights(out/f'{seed}.weights.h5')
    for tag in ('valid','test'):
        data = matrix(tag+'.x',width)
        scores = np.concatenate([np.asarray(model(data[i:i+50000],training=False)).ravel()
                                 for i in range(0,len(data),50000)])
        assert scores.dtype == np.float64 and np.isfinite(scores).all()
        scores.astype('<f8').tofile(out/f'Keras-{seed}-{tag}.bin')
    print('Completed',seed,flush=True)
