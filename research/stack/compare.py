"""Join stacked results to the exact settings from the 97-feature experiment."""
import csv
from pathlib import Path

out = Path("research/stack")
for split, tag in [("validation","valid"),("test","test")]:
    with Path(f"research/tune97/{split}.csv").open() as f:
        old = {(r["key"],r["method"]):r for r in csv.DictReader(f)}
    with (out/f"stack-{tag}.csv").open() as f:
        new = list(csv.DictReader(f))
    assert len(new) == len({(r["key"],r["method"]) for r in new}) == 4
    rows = []
    for r in new:
        control = old[r["key"],r["method"]]
        assert sum(int(r[k]) for k in ("tp","fp","tn","fn")) == (482773 if tag=="valid" else 863900)
        row = {k:r[k] for k in ("method","key")}
        for field in ("precision","recall","f1","average_precision"):
            row[field+"_97"] = control[field]
            row[field+"_98"] = r[field]
        rows.append(row)
    with (out/f"compare-{tag}.csv").open("w") as f:
        w = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
