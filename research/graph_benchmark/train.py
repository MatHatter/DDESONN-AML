"""Train IBM graph-model variants with earlier-day neighborhoods and frozen test rows."""
import argparse
from copy import deepcopy
import csv
import json
from pathlib import Path
import sys

import numpy as np
import torch
from torch.nn import functional as F
from sklearn.metrics import average_precision_score

parser = argparse.ArgumentParser()
parser.add_argument("variant",choices=["multi-pna-eu","multi-pna","gin"])
parser.add_argument("--upstream",type=Path,required=True)
parser.add_argument("--epochs",type=int,default=5)
parser.add_argument("--seed",type=int,default=42)
args = parser.parse_args()
assert args.epochs > 0
sys.path.insert(0,str(args.upstream.resolve()))
from models import GINe, PNA

root = Path("artifacts/graph_benchmark")
out = root / f"{args.variant}-s{args.seed}-e{args.epochs}"
out.mkdir(exist_ok=False)
torch.set_num_threads(3)
torch.manual_seed(args.seed)
rng = np.random.default_rng(args.seed)
graph = np.load(root/"graph.npz")
x = graph["x"]
edges = graph["edges"]
days = graph["days"]
n_nodes = int(edges.max())+1
splits = {name:dict(np.load(root/f"{name}.npz")) for name in ("train","valid","test")}
reverse = args.variant != "gin"
edge_updates = args.variant == "multi-pna-eu"
settings = json.loads((args.upstream/"model_settings.json").read_text())
config = settings["pna" if reverse else "gin"]["params"]

# For each endpoint, look up up to three recent edges strictly before the target day.
indexes = []
for direction in ([1,0] if reverse else [1]):
    keys = edges[:,direction].astype(np.int64)*32+days
    order = np.argsort(keys,kind="stable")
    indexes.append((keys[order],order))

def neighborhood(target,day):
    nodes = np.unique(edges[target])
    frontier = nodes
    history = []
    for _ in range(2):
        for keys,order in indexes:
            end = np.searchsorted(keys,frontier.astype(np.int64)*32+day)
            start = np.searchsorted(keys,frontier.astype(np.int64)*32)
            candidates = end[:,None]-np.arange(1,4)
            history.append(order[candidates[candidates>=start[:,None]]])
        local = np.unique(np.concatenate(history))
        frontier = np.unique(edges[local])
    assert np.all(days[local]<day)
    nodes = np.union1d(nodes,frontier)
    source = torch.from_numpy(np.searchsorted(nodes,edges[local]).T)
    dest = torch.from_numpy(np.searchsorted(nodes,edges[target]).T)
    return source,dest,torch.from_numpy(x[local]),torch.from_numpy(x[target]),len(nodes)

options = dict(num_features=1,num_gnn_layers=config["n_gnn_layers"],
               n_hidden=int(config["n_hidden"]), edge_dim=x.shape[1],edge_updates=edge_updates,
               final_dropout=config["final_dropout"],dropout=config["dropout"])
if reverse:
    incoming = np.bincount(edges[days<=7,1],minlength=n_nodes)
    outgoing = np.bincount(edges[days<=7,0],minlength=n_nodes)
    model = PNA(**options,deg=torch.from_numpy(np.bincount(incoming)))
    model.reverse_convs = PNA(**options,deg=torch.from_numpy(np.bincount(outgoing))).convs
else:
    model = GINe(**options)

def forward(batch):
    edge_index,target_index,history,transaction,n = batch
    nodes = model.node_emb(torch.ones((n,1)))
    history = model.edge_emb(history)
    transaction = model.edge_emb(transaction)
    for layer,conv in enumerate(model.convs):
        message = conv(nodes,edge_index,history)
        if reverse:
            message = (message+model.reverse_convs[layer](nodes,edge_index.flip(0),history))/2
        nodes = (nodes+F.relu(model.batch_norms[layer](message)))/2
        if edge_updates:
            update = model.emlps[layer]
            history = history+update(torch.cat((nodes[edge_index[0]],nodes[edge_index[1]],history),1))/2
            transaction = transaction+update(torch.cat((nodes[target_index[0]],nodes[target_index[1]],transaction),1))/2
    z = nodes[target_index.T].reshape(-1,2*model.n_hidden).relu()
    return model.mlp(torch.cat((z,transaction),1))

def batches(split,shuffle=False):
    indices = splits[split]["index"]
    batches_ = []
    for day in np.unique(days[indices]):
        positions = np.flatnonzero(days[indices]==day)
        if shuffle:
            rng.shuffle(positions)
        batches_.extend((day,positions[start:start+1024]) for start in range(0,len(positions),1024))
    if shuffle:
        rng.shuffle(batches_)
    for day, positions in batches_:
        yield positions, neighborhood(indices[positions],int(day))

@torch.no_grad()
def score(split):
    model.eval()
    scores = np.empty(len(splits[split]["y"]),dtype=np.float64)
    for positions,batch in batches(split):
        scores[positions] = forward(batch).softmax(1)[:,1].numpy()
    assert np.isfinite(scores).all()
    return scores

optimizer = torch.optim.Adam(model.parameters(),lr=config["lr"])
weights = torch.tensor([config["w_ce1"],config["w_ce2"]])
best_ap = -1.
for epoch in range(1,args.epochs+1):
    model.train()
    for positions,batch in batches("train",shuffle=True):
        optimizer.zero_grad()
        loss = F.cross_entropy(forward(batch),torch.from_numpy(splits["train"]["y"][positions]),weight=weights)
        assert torch.isfinite(loss)
        loss.backward()
        optimizer.step()
    p = score("valid")
    ap = average_precision_score(splits["valid"]["y"],p)
    print(f"epoch {epoch} validation average precision {ap:.5f}",flush=True)
    if ap>best_ap:
        best_ap,best_epoch,best,best_p = ap,epoch,deepcopy(model.state_dict()),p

def threshold(y,p):
    ids = np.argsort(-p)
    ends = np.r_[np.flatnonzero(p[ids][1:]!=p[ids][:-1]),len(p)-1]
    hits = np.cumsum(y[ids])[ends]
    eligible = np.flatnonzero(hits*10>=7*(ends+1))
    return p[ids[ends[eligible[np.argmax(hits[eligible])]]]] if len(eligible) else np.inf

from sklearn.metrics import roc_auc_score, precision_recall_curve, auc
model.load_state_dict(best)
cut = threshold(splits["valid"]["y"],best_p)
results = []
for split,p in [("valid",best_p),("test",score("test"))]:
    y = splits[split]["y"]
    np.savez(out/f"{split}-predictions.npz",id=splits[split]["id"],label=y,score=p)
    alert = p>=cut
    tp = int(y[alert].sum())
    fp = int(alert.sum())-tp
    fn = int(y.sum())-tp
    tn = len(y)-tp-fp-fn
    prec,rec,_ = precision_recall_curve(y,p)
    results.append(dict(model=args.variant,split=split,seed=args.seed,epoch=best_epoch,threshold=cut,
        tp=tp,fp=fp,fn=fn,tn=tn,precision=tp/(tp+fp) if tp+fp else None,recall=tp/(tp+fn),
        f1=2*tp/(2*tp+fp+fn),accuracy=(tp+tn)/len(y),specificity=tn/(tn+fp),
        false_positive_rate=fp/(tn+fp),average_precision=average_precision_score(y,p),
        pr_auc=auc(rec,prec),roc_auc=roc_auc_score(y,p)))
    print(results[-1],flush=True)
with (out/"metrics.csv").open("w") as f:
    w = csv.DictWriter(f,fieldnames=list(results[0]))
    w.writeheader()
    w.writerows(results)
torch.save(best,out/"model.pt")
