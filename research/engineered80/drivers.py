"""Build isolated drivers from the previous experiment. Never edit the reference."""
from pathlib import Path

src=Path('research/ibm')
out=Path('artifacts/engineered80')
ref=Path('artifacts/ibm')
assert (out/'final.csv').read_bytes()==(ref/'final.csv').read_bytes()
for epoch in range(1,101):
    f=ref/f'order{epoch}'
    assert f.stat().st_size==3248921*4
    target=out/f.name
    if not target.exists():
        target.symlink_to(f.resolve())

def driver(name,changes):
    code=(src/name).read_text().replace('artifacts/ibm','artifacts/engineered80')
    for old,new in changes:
        assert old in code,old
        code=code.replace(old,new)
    (out/name).write_text(code)

driver('train.R',[
 ('length(y)*6','length(y)*80'),('matrix(x,length(y),6)','matrix(x,length(y),80)'),
 ('ddesonn_model(6L','ddesonn_model(80L'),
 ('if (stage=="final" && !startsWith(job$id,"DDESONN")) return(TRUE)',''),
 ('tr <- data_for("train")','tr <- data_for("train")\ntr$x <- t(tr$x)\ninvisible(gc())'),
 ('net$learn(tr$x[ids,]', 'net$learn(t(tr$x[,ids])'),
 ('ok <- parallel::mclapply(seq_len(nrow(tasks))','ok <- parallel::mclapply(c(1,6,2,7,3,8,4,9,5,10)')])
driver('predict.R',[('ncol=6','ncol=80'),('ddesonn_model(6L','ddesonn_model(80L')])
driver('fit_keras.py',[
 ('reshape(6,-1).T.copy()', 'reshape(80,-1).T.copy()'),
 ('Input((6,))','Input((80,))'),
 ('6*h','80*h'),('7*h','81*h'),('8*h','82*h'),('reshape((6,h)','reshape((80,h)'),
 ('            model.fit(x[order],labels[:,None],sample_weight=w,batch_size=8192,\n                      epochs=1,shuffle=False,verbose=0)',
  '''            for start in range(0,len(order),8192):
                batch=slice(start,start+8192)
                model.train_on_batch(x[order[batch]],labels[batch,None],sample_weight=w[batch])''')])
driver('report.py',[("Path('research/ibm')","Path('research/engineered80')"),("('wide','narrow','final')","('final',)")])
driver('verify.R',[('research/ibm/metrics.csv','research/engineered80/metrics.csv')])
