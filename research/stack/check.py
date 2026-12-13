"""Verify input identity, earlier-day scores and every ensemble result."""
import csv
import numpy as np
from baselines import counts, cutoff, inputs, metrics, output, source

for split,n in counts.items():
    original,days,_ = inputs(split)
    assert (source/f"{split}.meta").read_bytes() == (output/f"{split}.meta").read_bytes()
    stacked = np.memmap(output/f"{split}.x", "<f8", "r", shape=(98,n))
    assert np.array_equal(stacked[:97],original.T)
    score = stacked[-1]
    assert np.isfinite(score).all()
    if split == "train":
        assert (score[days==days.min()]==0).all()
        np.testing.assert_allclose(score[days>days.min()].std(ddof=1),1)
        np.testing.assert_allclose(score.mean(),0,atol=1e-12)

thresholds = {}
for split in ("valid","test"):
    _,_,y = inputs(split)
    with open(f"research/stack/stack-{split}.csv") as f:
        for r in csv.DictReader(f):
            key,method = r["key"],r["method"]
            scores = np.mean([np.fromfile(output/f"{key}-{s}-{method}-{split}.bin","<f8")
                              for s in (42,43,44)],axis=0)
            assert len(scores)==len(y)
            if split == "valid":
                thresholds[key,method] = cutoff(y,scores)
            cut = thresholds[key,method]
            if np.isfinite(cut):
                assert abs(float(r["threshold"])-cut)<1e-12
            else:
                assert r["threshold"]=="NA"
            for k,value in metrics(y,scores,cut).items():
                if value is None:
                    assert r[k]=="NA"
                else:
                    assert abs(float(r[k])-value)<1e-8
print("Stacking inputs and metrics verified.")
