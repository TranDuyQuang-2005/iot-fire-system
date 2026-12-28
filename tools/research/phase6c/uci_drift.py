"""Lock and evaluate chronological drift on UCI 270, with sensor-level dropout."""
import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import pickle
from time import perf_counter, process_time
import tracemalloc
from zipfile import ZipFile

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.special import softmax
from sklearn.ensemble import ExtraTreesClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, auc, precision_recall_curve, roc_auc_score
from sklearn.preprocessing import RobustScaler

from incidents import write_json


ARCHIVE_SHA = "98fe3a30981a222dd4518fbcc3dddd45d5c0ce9b03ef6dc6fe5cf7a04cfbff5e"
SPLIT = {"train": [1,2,3,4,5], "validation": [6,7], "test": [8,9,10]}
SENSORS = 16
LABELS = np.arange(1,7)
METHODS = ("amplitude_prototype", "extra_trees_full", "extra_trees_steady", "channel_logit", "hybrid_reliability")
VARIANTS = {"clean": (), "four_missing": (0,4,8,12), "eight_missing": tuple(range(0,16,2)),
            "all_missing": tuple(range(16))}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def freeze(archive, out):
    if digest(archive) != ARCHIVE_SHA:
        raise ValueError("Source archive fingerprint changed")
    path = out/"UCI270_LOCK.json"
    if path.exists():
        raise FileExistsError("Protocol already present")
    with ZipFile(archive) as z:
        index = {f.filename:f.CRC for f in z.infolist()}
        if set(index) != {f"batch{i}.dat" for i in range(1,11)}:
            raise ValueError("Unexpected UCI batch manifest")
    lock = {"source": "https://doi.org/10.24432/C5MK6M", "archive_sha256": ARCHIVE_SHA,
            "source_code_sha256": digest(Path(__file__)), "locked_utc":datetime.now(timezone.utc).isoformat(),
            "grouping":"chronological batches only; each row already aggregated from one source measurement",
            "split_batches":SPLIT,"zip_crc_index":index, "input_labels":"six posed gas classes, no ambient negatives",
            "exclude_features":"gas ID, concentration, batch index, test timestamps",
            "duplicate_policy":"exclude exact 128-feature match in earlier partition or earlier within same partition",
            "methods":list(METHODS),"missing_sensor_zero_based":{k:list(v) for k,v in VARIANTS.items()},
            "prototype":"train-only class median on robust-scaled two steady features per valid sensor; distance softmax",
            "extra_trees":"96 trees max_features 0.55 min_samples_leaf 2 balanced class weights seed 270 single-thread",
            "channel_logit":"16 train-only balanced logistic models, validation macro-recall weights with 0.05 floor",
            "hybrid":"available pooled full RF-like Extra Trees 0.50, channel logit 0.40, prototype 0.10; renormalize",
            "selective_threshold":"validation 10th percentile of clean max scores (lower quantile); unchanged on test",
            "metrics":"macro over six classes; abstentions count as missed class; AUC on scored one-v-rest where valid",
            "study_limits":"retrospective whole-experiment features; no early warning, field safety or An Tam transfer claim"}
    write_json(path, lock)
    print("Locked UCI270", digest(path))


def read_part(z, batches, seen):
    x, y, group = [], [], []
    counts, duplicates = Counter(), Counter()
    for batch in batches:
        with z.open(f"batch{batch}.dat") as source:
            for row in source:
                tokens = row.split()
                if not tokens:
                    continue
                lab = int(tokens[0].split(b";",1)[0])
                pairs = [cell.split(b":",1) for cell in tokens[1:]]
                if [int(k) for k,_ in pairs] != list(range(1,129)) or lab not in LABELS:
                    raise ValueError(f"Unexpected format in batch {batch}")
                feature = np.array([float(v) for _,v in pairs], dtype="<f8")
                if not np.isfinite(feature).all():
                    raise ValueError(f"Nonfinite source input in batch {batch}")
                counts[batch] += 1
                # Fingerprint the source feature vector only; labels cannot prevent a duplicate match.
                fingerprint = sha256(feature.tobytes()).digest()
                if fingerprint in seen:
                    duplicates[batch] += 1
                    continue
                seen.add(fingerprint)
                x.append(feature)
                y.append(lab)
                group.append(batch)
    return np.array(x).reshape(-1,SENSORS,8), np.array(y), np.array(group), counts, duplicates


def flatten(x):
    return x.reshape(len(x),-1)


def train(x, y, xv, yv):
    clf = ExtraTreesClassifier
    kwargs = dict(n_estimators=96,max_features=.55,min_samples_leaf=2,class_weight="balanced",
                  random_state=270,n_jobs=1)
    models = {"extra_trees_full":clf(**kwargs).fit(flatten(x),y),
              "extra_trees_steady":clf(**kwargs).fit(flatten(x[:,:,:2]),y)}
    scalers, channels, weights, prototypes = [], [], [], []
    for j in range(SENSORS):
        scaler = RobustScaler(quantile_range=(15,85)).fit(x[:,j,:])
        xx = scaler.transform(x[:,j,:])
        model = LogisticRegression(max_iter=1500,class_weight="balanced",random_state=270).fit(xx,y)
        decisions = model.predict(scaler.transform(xv[:,j,:]))
        recalls = [(decisions[yv==k]==k).mean() for k in LABELS if (yv==k).any()]
        weights.append(max(.05,float(np.mean(recalls))))
        scalers.append(scaler)
        channels.append(model)
        prototypes.append(np.stack([np.median(xx[y==k,:2],axis=0) for k in LABELS]))
    models.update(scalers=scalers,channels=channels,weights=np.array(weights),prototypes=prototypes)
    return models


def probabilities(models, x, removed):
    left = [i for i in range(SENSORS) if i not in removed]
    if not left:
        return {name:None for name in METHODS}
    normalized = [models["scalers"][i].transform(x[:,i,:]) for i in left]
    distance = np.stack([np.abs(q[:,None,:2]-models["prototypes"][i][None,:,:]).mean(axis=2)
                         for i,q in zip(left,normalized)])
    prototype = softmax(-distance.mean(axis=0),axis=1)
    votes = np.stack([models["channels"][i].predict_proba(q) for i,q in zip(left,normalized)])
    logit = np.average(votes,axis=0,weights=models["weights"][left])
    full = None if removed else models["extra_trees_full"].predict_proba(flatten(x))
    steady = None if removed else models["extra_trees_steady"].predict_proba(flatten(x[:,:,:2]))
    hybrid = (
        .50*full+.40*logit+.10*prototype if full is not None else (.40*logit+.10*prototype)/.50)
    return dict(zip(METHODS,(prototype,full,steady,logit,hybrid)))


def details(y, proba, threshold):
    n = len(y)
    valid = (proba.max(axis=1)>=threshold) if proba is not None else np.zeros(n,dtype=bool)
    pred = np.zeros(n,dtype=int)
    if proba is not None:
        pred[valid] = LABELS[np.argmax(proba[valid],axis=1)]
    cm = [[int(np.sum((y==k)&(pred==v))) for v in [*LABELS,0]] for k in LABELS]
    result = {k:[] for k in ("precision","recall","f1","fpr","fnr","ap","pr_auc","roc_auc")}
    for j,k in enumerate(LABELS):
        tp = np.sum((y==k)&(pred==k))
        fp = np.sum((y!=k)&(pred==k))
        fn = np.sum((y==k)&(pred!=k))
        tn = np.sum((y!=k)&(pred!=k))
        result["precision"].append(tp/(tp+fp) if tp+fp else 0.)
        result["recall"].append(tp/(tp+fn) if tp+fn else 0.)
        result["f1"].append(2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else 0.)
        if fp+tn: result["fpr"].append(fp/(fp+tn))
        if fn+tp: result["fnr"].append(fn/(fn+tp))
        yy = y[valid]==k
        if len(set(yy))==2:
            ss = proba[valid,j]
            pr,re,_ = precision_recall_curve(yy,ss)
            result["ap"].append(average_precision_score(yy,ss))
            result["pr_auc"].append(auc(re,pr))
            result["roc_auc"].append(roc_auc_score(yy,ss))
    return ({"measurements":n,"accuracy_with_abstention":float(np.mean(pred==y)),
             "coverage":float(np.mean(valid)),"abstention":int((~valid).sum()),
             **{"macro_"+k:float(np.mean(v)) if v else None for k,v in result.items()},
             "class_support":list(map(int,np.bincount(y,minlength=7)[1:]))}, cm, pred)


def performance(models,x):
    probe=x[:64]
    report={}
    for variant in ("clean","four_missing"):
        times,cpu=[],[]
        for _ in range(16):
            t,c=perf_counter(),process_time()
            probabilities(models,probe,VARIANTS[variant])
            times.append((perf_counter()-t)*1e3)
            cpu.append((process_time()-c)*1e3)
        tracemalloc.start()
        probabilities(models,probe,VARIANTS[variant])
        _,peak=tracemalloc.get_traced_memory()
        tracemalloc.stop()
        report[variant]={"batch_size":len(probe),"all_methods_median_ms":float(np.median(times)),
                         "all_methods_p95_ms":float(np.quantile(times,.95)),"mean_cpu_ms":float(np.mean(cpu)),
                         "traced_python_peak_bytes":peak,
                         "scope":"shared batched method pass; traced Python peak excludes full process RSS"}
    return report


def validate(archive,out):
    path=out/"UCI270_LOCK.json"
    lock=json.loads(path.read_text(encoding="utf-8"))
    if (digest(archive)!=lock["archive_sha256"] or digest(Path(__file__))!=lock["source_code_sha256"]
            or lock["split_batches"]!=SPLIT):
        raise ValueError("Score input does not agree with frozen protocol")
    opened=out/"UCI270_TEST_OPENED.json"
    if opened.exists():
        raise FileExistsError("Holdout already opened in this output directory")
    seen=set()
    with ZipFile(archive) as z:
        x,y,_,train_counts,train_duplicates=read_part(z,SPLIT["train"],seen)
        xv,yv,_,val_counts,val_duplicates=read_part(z,SPLIT["validation"],seen)
        if set(y)!=set(LABELS) or set(yv)!=set(LABELS):
            raise ValueError("Development partitions must represent all classes")
        model=train(x,y,xv,yv)
        val_prob=probabilities(model,xv,())
        thresholds={k:float(np.quantile(p.max(axis=1),.10,method="lower")) for k,p in val_prob.items()}
        write_json(opened,{"opened_utc":datetime.now(timezone.utc).isoformat(),"lock_sha256":digest(path),
                           "frozen_validation_thresholds":thresholds})
        xt,yt,batches,test_counts,test_duplicates=read_part(z,SPLIT["test"],seen)
    rows=[]
    prediction=[]
    matrices={}
    for variant,removed in VARIANTS.items():
        for method,prob in probabilities(model,xt,removed).items():
            for partition in (0,*SPLIT["test"]):
                keep=(batches==partition) if partition else np.ones(len(yt),dtype=bool)
                result, cm, pred=details(yt[keep],prob[keep] if prob is not None else None,thresholds[method])
                row={"source":"UCI270_NATIVE_DRIFT", "variant":variant,"method":method,
                     "test_batch":partition or "pooled", "threshold":thresholds[method],
                     **{k:v for k,v in result.items() if k!="class_support"}}
                rows.append(row)
                matrices[f"{variant}/{method}/{partition or 'pooled'}"]={"actual":LABELS.tolist(),
                    "predicted":[*LABELS.tolist(),"UNKNOWN"],"counts":cm,"support":result["class_support"]}
                if partition==0:
                    prediction.extend({"variant":variant,"method":method,"row":i+1,"batch":int(batches[i]),
                                       "true":int(yt[i]),"predicted":int(v),
                                       "confidence":float(prob[i].max()) if prob is not None else None}
                                      for i,v in enumerate(pred))
    for file,data in (("UCI270_BENCHMARK.csv",rows),("UCI270_PREDICTIONS.csv",prediction)):
        with (out/file).open("w",encoding="utf-8",newline="") as handle:
            writer=csv.DictWriter(handle,fieldnames=list(data[0]),lineterminator="\n")
            writer.writeheader()
            writer.writerows(data)
    write_json(out/"UCI270_CONFUSION.json",matrices)
    write_json(out/"UCI270_RESOURCE_PROFILE.json",performance(model,xt))
    with (out/"UCI270_OFFLINE_MODELS.pkl").open("wb") as handle:
        pickle.dump({"models":model,"thresholds":thresholds,"lock":lock,"labels":LABELS},handle,protocol=5)
    write_json(out/"UCI270_DATA_SUMMARY.json",{"raw_rows":sum((train_counts+val_counts+test_counts).values()),
        "raw_rows_by_batch":dict(train_counts+val_counts+test_counts),
        "excluded_exact_duplicate_by_batch":dict(train_duplicates+val_duplicates+test_duplicates),
        "retained_by_role":{"train":len(x),"validation":len(xv),"test":len(xt)},
        "measurements_by_class_in_test":list(map(int,np.bincount(yt,minlength=7)[1:])),
        "model_sha256":digest(out/"UCI270_OFFLINE_MODELS.pkl"),"archive_sha256":digest(archive)})
    pooled=[r for r in rows if r["test_batch"]=="pooled"]
    fig,axes=plt.subplots(1,2,figsize=(11,4.5),layout="constrained")
    offsets=np.arange(len(METHODS))*.15-.30
    xloc=np.arange(len(VARIANTS))
    for method,offset in zip(METHODS,offsets):
        selected=[r for r in pooled if r["method"]==method]
        axes[0].bar(xloc+offset,[r["macro_f1"] for r in selected],width=.15,label=method)
        axes[1].bar(xloc+offset,[r["coverage"] for r in selected],width=.15,label=method)
    for ax,title in zip(axes,("Macro-F1 có tính abstention","Coverage")):
        ax.set_xticks(xloc,("Đủ kênh","Mất 4","Mất 8","Mất 16"))
        ax.set_ylim(0,1.06)
        ax.set_title(title)
        ax.grid(axis="y",alpha=.2)
    axes[0].legend(fontsize=7,loc="upper right")
    fig.suptitle("UCI 270 • Phân loại khí trên ba batch thời gian giữ riêng")
    fig.savefig(out/"uci270_drift.png",dpi=140)
    plt.close(fig)
    print(f"UCI270 fit {len(x)}, validation {len(xv)}, holdout {len(xt)}; {len(rows)} metric rows")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("freeze","score"))
    p.add_argument("--archive",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    (freeze if args.action=="freeze" else validate)(args.archive,args.out)
