"""Use pinned IBM loaders and model; checkpoint by validation argmax F1."""
import argparse
import json
import logging
from pathlib import Path
import sys
from types import SimpleNamespace

import numpy as np
import pandas as pd
import torch
from sklearn.metrics import f1_score

parser = argparse.ArgumentParser()
parser.add_argument("--upstream", type=Path, required=True)
parser.add_argument("--work", type=Path, required=True)
parser.add_argument("--seed", type=int, default=1)
parser.add_argument("--epochs", type=int, default=100)
parser.add_argument("--batch-size", type=int, default=8192)
opts = parser.parse_args()
sys.path.insert(0, str(opts.upstream.resolve()))

from data_loading import get_data
from train_util import AddEgoIds, add_arange_ids, get_loaders
from training import get_model
from util import set_seed
from torch_geometric.nn import to_hetero
import torch.fx._symbolic_trace as symbolic_trace
from typing import List
import data_util

# PyG 2.6 reads an annotation removed from the PyTorch 2.7 FX module.
if not hasattr(symbolic_trace,"List"):
    symbolic_trace.List = List

def adjacency(data):
    # Same order and timestamp precision as IBM's tensor loop.
    incoming = {i:[] for i in range(data.num_nodes)}
    outgoing = {i:[] for i in range(data.num_nodes)}
    rows = torch.cat((data.edge_index.T,data.timestamps.reshape(-1,1)),dim=1)
    for sender,receiver,time in rows.tolist():
        sender,receiver,time = int(sender),int(receiver),int(time)
        outgoing[sender].append((receiver,time))
        incoming[receiver].append((sender,time))
    return incoming,outgoing

def port_numbers(edge_index,neighbors):
    rank = {}
    for receiver,history in neighbors.items():
        if not history:
            continue
        rows = np.asarray(history)
        rows = rows[rows[:,-1].argsort()]
        _, first = np.unique(rows[:,[0]],return_index=True,axis=0)
        for port,sender in enumerate(rows[np.sort(first),0]):
            rank[int(sender),receiver] = port
    return torch.tensor([rank[u,v] for u,v in edge_index.T.tolist()],
                        dtype=torch.float32).reshape(-1,1)

data_util.to_adj_nodes_with_times = adjacency
data_util.ports = port_numbers

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
torch.set_num_threads(4)
set_seed(opts.seed)
work = opts.work.resolve()
run = work / f"seed-{opts.seed}-batch-{opts.batch_size}"
run.mkdir(exist_ok=True)
args = SimpleNamespace(data="Small_HI",model="pna",ports=True,tds=False,
    reverse_mp=True,ego=True,emlps=True,num_neighs=[100,100],batch_size=opts.batch_size)
config = SimpleNamespace(**json.loads((opts.upstream/"model_settings.json").read_text())["pna"]["params"])
train, valid, test, tr_idx, va_idx, te_idx = get_data(args, {"paths":{"aml_data":str(work)}})
add_arange_ids([train,valid,test])
loaders = get_loaders(train,valid,test,tr_idx,va_idx,te_idx,AddEgoIds(),args)
rel = ("node","to","node")
rev = ("node","rev_to","node")
sample = next(iter(loaders[0]))
model = to_hetero(get_model(sample,config,args),test.metadata(),aggr="mean")
del sample
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
model.to(device)
optimizer = torch.optim.Adam(model.parameters(),lr=config.lr)
criterion = torch.nn.CrossEntropyLoss(weight=torch.tensor([config.w_ce1,config.w_ce2],device=device))
checkpoint = run/"last.pt"
best_f1,best_epoch,start = -1.,0,1
if checkpoint.exists():
    saved = torch.load(checkpoint,map_location=device)
    model.load_state_dict(saved["model"])
    optimizer.load_state_dict(saved["optimizer"])
    best_f1,best_epoch,start = saved["best_f1"],saved["best_epoch"],saved["epoch"]+1
    torch.set_rng_state(saved["rng"].cpu())
logging.info("Device %s, batch %d, starting epoch %d",device,opts.batch_size,start)

def batch_logits(batch,loader,indices,ensure_full=False):
    store = batch[rel]
    seeds = indices[store.input_id]
    edge_ids = store.edge_attr[:,0].long()
    matched = torch.isin(edge_ids,seeds)
    if ensure_full:
        missing = seeds[~torch.isin(seeds,edge_ids)]
        if len(missing):
            original = loader.data[rel]
            endpoints = original.edge_index[:,missing]
            order = batch["node"].n_id.argsort()
            local = order[torch.searchsorted(batch["node"].n_id[order],endpoints)]
            assert torch.equal(batch["node"].n_id[local],endpoints)
            store.edge_index = torch.cat([store.edge_index,local],dim=1)
            store.edge_attr = torch.cat([store.edge_attr,original.edge_attr[missing]])
            store.y = torch.cat([store.y,original.y[missing]])
            edge_ids = torch.cat([edge_ids,missing])
            matched = torch.cat([matched,torch.ones(len(missing),dtype=torch.bool)])
    for direction in (rel,rev):
        batch[direction].edge_attr = batch[direction].edge_attr[:,1:]
    batch.to(device)
    logits = model(batch.x_dict,batch.edge_index_dict,batch.edge_attr_dict)[rel][matched]
    return logits, batch[rel].y[matched],edge_ids[matched]

@torch.no_grad()
def evaluate(loader,indices,ensure_full=False):
    model.eval()
    ids, scores, labels, predictions = [],[],[],[]
    for batch in loader:
        logits,y,edge_ids = batch_logits(batch,loader,indices,ensure_full)
        predictions.append(logits.argmax(-1).cpu().numpy())
        labels.append(y.cpu().numpy())
        if ensure_full:
            ids.append(edge_ids.numpy())
            scores.append(logits.softmax(-1)[:,1].cpu().numpy())
    y = np.concatenate(labels)
    f1 = f1_score(y,np.concatenate(predictions),zero_division=0)
    return f1,len(y),(np.concatenate(ids),np.concatenate(scores),y) if ensure_full else None

for epoch in range(start,opts.epochs+1):
    model.train()
    for step,batch in enumerate(loaders[0],1):
        optimizer.zero_grad()
        logits,y,_ = batch_logits(batch,loaders[0],tr_idx)
        if not len(y):
            continue
        loss = criterion(logits,y)
        assert torch.isfinite(loss)
        loss.backward()
        optimizer.step()
        if step==1 or step%50==0:
            logging.info("Epoch %d batch %d/%d loss %.6f",epoch,step,len(loaders[0]),loss.item())
    f1,n,_ = evaluate(loaders[1],va_idx)
    if f1>best_f1:
        best_f1,best_epoch = f1,epoch
        torch.save(model.state_dict(),run/"best.tmp")
        (run/"best.tmp").replace(run/"best.pt")
    torch.save(dict(epoch=epoch,best_epoch=best_epoch,best_f1=best_f1,model=model.state_dict(),
                    optimizer=optimizer.state_dict(),rng=torch.get_rng_state()),run/"last.tmp")
    (run/"last.tmp").replace(checkpoint)
    with (run/"validation.jsonl").open("a") as f:
        print(json.dumps(dict(epoch=epoch,paper_f1=f1,scored=n,total=len(va_idx))),file=f)
    logging.info("Epoch %d paper validation F1 %.5f (%d/%d rows)",epoch,f1,n,len(va_idx))

model.load_state_dict(torch.load(run/"best.pt",map_location=device))
edge_ids = pd.read_csv(work/"Small_HI/formatted_transactions.csv",usecols=["EdgeID"])["EdgeID"].to_numpy()+1
for tag,loader,indices in [("valid",loaders[1],va_idx),("test",loaders[2],te_idx)]:
    paper_f1,n,_ = evaluate(loader,indices)
    f1,count,(order,scores,y) = evaluate(loader,indices,ensure_full=True)
    assert count==len(indices) and np.array_equal(np.sort(order),np.sort(indices.numpy()))
    expected = np.fromfile(f"artifacts/ibm/{tag}.id","<i4")
    ids = edge_ids[order]
    assert np.array_equal(np.sort(ids),np.sort(expected))
    np.savez(run/f"{tag}-predictions.npz",id=ids,score=scores,label=y)
    logging.info("%s epoch %d paper F1 %.5f (%d/%d), full F1 %.5f",tag,best_epoch,paper_f1,n,count,f1)
