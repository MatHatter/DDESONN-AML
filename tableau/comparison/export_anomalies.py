"""Count Isolation Forest high scores using a training-only cutoff."""
import csv
from pathlib import Path

import numpy as np

source = Path("artifacts/tune97")
columns = (source/"columns.txt").read_text().splitlines()
iso = columns.index("iso")

def load(split):
    _, day, label = np.fromfile(source/f"{split}.meta","<f8").reshape(3,-1)
    features = np.memmap(source/f"{split}.x","<f8","r",shape=(len(columns),len(day)))
    scores = features[iso]
    assert np.isfinite(scores).all()
    return day,label,scores

_,_,train = load("train")
cut = np.quantile(train,.99)
day,label,scores = load("test")
folder = Path(__file__).resolve().parent
with (folder/"anomaly-daily.csv").open("w") as f:
    writer = csv.writer(f,lineterminator="\n")
    writer.writerow(["date","anomaly_count"])
    for d in sorted(np.unique(day)):
        writer.writerow([f"2022-09-{int(d):02d}",int(((day==d)&(scores>=cut)).sum())])
print(int((scores>=cut).sum()),"test transactions above or equal to the training 99th percentile")
