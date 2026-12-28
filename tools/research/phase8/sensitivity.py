"""Development-only conditional feature permutation. It cannot select model or threshold."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import pickle

import numpy as np
import pandas as pd

from robust import CHANNELS,GROUPS,SEED,estimate,load,runs,previous,assert_no_footprint_overlap,windows


def evaluate(dataset,evaluation,out):
    out.mkdir(parents=True,exist_ok=True)
    lock=json.loads((evaluation/"MODEL_LOCK.json").read_text(encoding="utf-8"))
    model_file=evaluation/"PHASE8_MODELS.pkl"
    if sha256(model_file.read_bytes()).hexdigest()!=lock["model_sha256"]:
        raise ValueError("Frozen model differs")
    with model_file.open("rb") as handle:
        model=pickle.load(handle)["model"]
    labels=load(dataset,"curated",labels_only=True)
    training=[t for t in runs(labels) if t["id"] in previous.SPLIT["train"]]
    raw=previous.read_raw_subset(previous.verify_source(dataset),assert_no_footprint_overlap(training))
    anchors=[next(r for r in windows(raw,labels,t,"clean") if r["primary"]) for t in training]
    y=np.asarray([r["label"] for r in anchors],dtype=float)
    base=estimate(model,anchors)["adaptive_full"]
    brier=np.mean((base-y)**2)
    x=np.stack([r["x"] for r in anchors])
    rng=np.random.default_rng(SEED)
    permutations=[rng.permutation(len(anchors)) for _ in range(30)]
    entries=[]
    groups=[(name,(i,),slice(None)) for i,name in enumerate(CHANNELS)]
    groups.extend((tag,indices,slice(None)) for tag,indices in zip(("thermal","combustion_gas","PM","UV","VOC"),GROUPS))
    groups.append(("spread_trend_persistence_all",tuple(range(len(CHANNELS))),slice(2,5)))
    for name,cols,features in groups:
        outcomes=[]
        for perm in permutations:
            perturbed=[]
            for row,donor in zip(anchors,perm):
                frame=row["x"].copy()
                frame[list(cols),features]=x[donor,list(cols),features]
                altered=row|{"x":frame}
                perturbed.append(altered)
            p=estimate(model,perturbed)["adaptive_full"]
            valid=np.isfinite(p)
            if valid.all():
                outcomes.append(float(np.mean((p-y)**2)-brier))
        reference=None
        lo=None
        hi=None
        if outcomes:
            reference=float(np.median(outcomes))
            lo,hi=map(float,np.quantile(outcomes,[.1,.9]))
        entries.append({"scope":"TRAIN_REUSE_PERMUTATION_NOT_GENERALIZATION","feature":name,"trials":len(anchors),
                        "permutations_scored":len(outcomes),"median_brier_change":reference,"p10_brier_change":lo,
                        "p90_brier_change":hi})
    pd.DataFrame(entries).to_csv(out/"TRAIN_SENSOR_PERMUTATION.csv",index=False,lineterminator="\n")
    pd.DataFrame(x[:,:,0],columns=CHANNELS).corr(method="spearman").to_csv(
        out/"TRAIN_SENSOR_SPEARMAN.csv",lineterminator="\n")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("dataset","evaluation","out"):
        p.add_argument(f"--{k}",type=Path,required=True)
    a=p.parse_args()
    evaluate(a.dataset,a.evaluation,a.out)
