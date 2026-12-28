"""Registered, within-source UCI 309 baseline-versus-controlled-release experiment."""

import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
from hashlib import sha256
import io
import json
from pathlib import Path, PurePosixPath
import re
from zipfile import ZipFile

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, auc, precision_recall_curve, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import RobustScaler

SEED = 60731
REGEX = re.compile(r"(\d{3})_Et_([nLMH])_(Me|CO)_([nLMH])",re.I)
MISSING = ("clean","three_mox_missing","all_mox_missing")
METHODS = ("proxy","rf_snapshot","rf_temporal","hybrid_reliability")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def write_json(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,allow_nan=False,indent=2)+"\n",encoding="utf8")


def write_rows(path,rows):
    with path.open("w",encoding="utf8",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def members(path):
    index=[]
    with ZipFile(path) as z:
        for name in sorted(z.namelist()):
            member=PurePosixPath(name)
            if member.parent.name!="dataset_twosources_raw":
                continue
            m=REGEX.fullmatch(member.stem)
            if m:
                run,eth,gas,target=m.groups()
                index.append({"path":name,"run":run,"gas_family":gas.upper(),
                              "group":"_".join((gas.upper(),eth.upper(),target.upper()))})
    if len(index)!=180 or len({r["run"] for r in index})!=180:
        raise ValueError("Expected 180 unique original runs")
    counts=Counter(r["group"] for r in index)
    if len(counts)!=30 or set(counts.values())!={6}:
        raise ValueError("Unexpected mixture design")
    if any(r["group"].endswith("_N_N") for r in index):
        raise ValueError("Unexpected all-zero run")
    return index


def freeze(path,out):
    index=members(path)
    rng=np.random.default_rng(SEED)
    role={}
    for family in ("CO","ME"):
        groups=sorted({r["group"] for r in index if r["gas_family"]==family})
        for i,group in enumerate(rng.permutation(groups)):
            role[group]="test" if i<3 else "validation" if i<6 else "train"
    manifest={"dataset":"UCI 309","source":"https://doi.org/10.24432/C5JS5P","archive_sha256":digest(path),
              "code_sha256_lf":sha256(Path(__file__).read_text(encoding="utf8").encode()).hexdigest(),
              "frozen_utc":datetime.now(timezone.utc).isoformat(),"seed":SEED,"roles":role,
              "members":[{**r,"role":role[r["group"]]} for r in index],
              "scope":"same-site experiment, hold out mixture configurations, original raw files only",
              "labels":"negative window 35-55 s before release; positive window 95-115 s during scheduled 60-240 s release",
              "feature_protocol":"baseline 0-20 s; each raw run reduced to 1 sample per completed second; relative response by channel; slope and dispersion; no experiment timestamps, IDs, mixtures or setpoints as predictor",
              "missing_windows":"at least 15 samples in baseline and each scoring window without imputation; unavailable training or validation pairs excluded; held-out unavailable pairs retained with UNKNOWN",
              "variants":MISSING,"methods":METHODS,
              "optimization":"validation only, equal costs FN and FP; choose larger threshold at ties; initial hybrid threshold 0.5 is a candidate; no target optimization",
              "confidence":"a minimum of four available MOX channels for hybrid or proxy; RF needs all eight; missing returns UNKNOWN",
              "source_understanding":"operation phases from lab protocol, not local concentration onset or fire onset"}
    loc=out/"UCI309_LOCK.json"
    if loc.exists():
        raise FileExistsError(loc)
    write_json(loc,manifest)
    print("UCI 309 lock",digest(loc))


def features(raw,start,end):
    # Columns: time, temperature, RH, and eight MOX responses.
    second=raw[:,0]
    defined=np.isfinite(raw[:,3:11]).all(axis=1)
    baseline=raw[((second>=0)&(second<=20)&defined),3:11]
    active=raw[((second>=start)&(second<=end)&defined),3:11]
    if len(baseline)<15 or len(active)<15:
        return None
    base=np.median(baseline,axis=0)
    change=(active-base)/np.maximum(np.abs(base),1.)
    t=second[(second>=start)&(second<=end)&defined]
    age=t[-1]-t[0]
    return np.stack((np.median(change,axis=0),change[-1],np.std(change,axis=0),
                     (change[-1]-change[0])/age),axis=1)


def one_run(archive,member):
    content=archive.read(member["path"])
    raw=np.loadtxt(io.BytesIO(content),delimiter=",",ndmin=2)
    if raw.shape[1]!=11:
        raise ValueError(f"Unexpected columns: {member['path']}")
    t=raw[:,0]
    if (np.diff(t)<0).any() or t.min()<0 or t.max()<240:
        raise ValueError(f"Unexpected timebase: {member['path']}")
    # Retain the last source sample at or before each integral second.
    targets=np.arange(0.,116.)
    pick=np.searchsorted(t,targets,side="right")-1
    keep=(pick>=0)&(targets-t[np.maximum(pick,0)]<=.10)
    reduced=raw[pick[keep]]
    return [(y,features(reduced,s,e)) for y,s,e in ((0,35,55),(1,95,115))], len(raw), float(np.median(np.diff(t)))


def score_methods(model,x,case):
    if x is None:
        return dict.fromkeys(METHODS)
    active=np.ones(8,dtype=bool)
    if case=="three_mox_missing":
        active[[0,3,6]]=False
    if case=="all_mox_missing":
        active[:]=False
    if active.sum()<4:
        return dict.fromkeys(METHODS)
    proxy=np.median(np.abs(x[active,0])/model["scale"][active])
    proxy=float(proxy/(1+proxy))
    p=[est.predict_proba(x[i][None,:])[0,1] for i,est in enumerate(model["experts"]) if active[i]]
    result={"proxy":proxy,"hybrid_reliability":.80*float(np.mean(p))+.20*proxy,
            "rf_snapshot":None,"rf_temporal":None}
    if active.all():
        result["rf_snapshot"]=float(model["rf_snapshot"].predict_proba(x[:,0][None,:])[0,1])
        result["rf_temporal"]=float(model["rf_temporal"].predict_proba(x.reshape(1,-1))[0,1])
    return result


def rf(seed):
    return RandomForestClassifier(n_estimators=64,max_depth=5,min_samples_leaf=2,
                                  random_state=seed,n_jobs=1,class_weight="balanced")


def fit(examples):
    x=np.array([a["feature"] for a in examples])
    y=np.array([a["label"] for a in examples])
    experts=[make_pipeline(RobustScaler(),LogisticRegression(C=.5,random_state=SEED,max_iter=1000))
             .fit(x[:,i,:],y) for i in range(8)]
    return {"rf_snapshot":rf(SEED).fit(x[:,:,0],y),"rf_temporal":rf(SEED).fit(x.reshape(len(y),-1),y),
            "experts":experts,"scale":np.maximum(np.quantile(np.abs(x[y==0,:,0]),.9,axis=0),.003)}


def select_thresholds(model,validation):
    scored={case:[(item["label"],score_methods(model,item["feature"],case)) for item in validation]
            for case in MISSING[:2]}
    thresholds={}
    for method in METHODS:
        cases=("clean",) if method.startswith("rf_") else MISSING[:2]
        def loss(thresh):
            return sum((score[method]>=thresh)!=bool(y) for case in cases for y,score in scored[case])
        thresholds[method]=float(min(np.linspace(.05,.95,37),key=lambda t:(loss(t),-t)))
    return thresholds


def stats(rows):
    y=np.array([r["label"] for r in rows],dtype=bool)
    known=np.array([r["decision"]!="UNKNOWN" for r in rows])
    predicted=np.array([r["decision"]=="ALERT" for r in rows])
    tp=int((y&predicted).sum()); fp=int((~y&predicted).sum()); fn=int((y&~predicted).sum()); tn=int((~y&~predicted).sum())
    scores=np.array([r["score"] for r in rows],dtype=float)
    encoded=y[known]
    precision,recall,_=precision_recall_curve(encoded,scores[known]) if len(set(encoded))==2 else (None,None,None)
    ratio=lambda a,b:a/b if b else None
    return {"windows":len(y),"runs":len({r["run"] for r in rows}),"tp":tp,"fp":fp,"fn":fn,"tn":tn,
            "precision":ratio(tp,tp+fp),"recall":ratio(tp,tp+fn),"f1":ratio(2*tp,2*tp+fn+fp),
            "fpr":ratio(fp,fp+tn),"fnr":ratio(fn,fn+tp),"coverage":float(known.mean()),
            "unknown_positive":int((~known&y).sum()),
            "ap_on_scored":float(average_precision_score(encoded,scores[known])) if precision is not None else None,
            "pr_auc_on_scored":float(auc(recall,precision)) if precision is not None else None,
            "roc_auc_on_scored":float(roc_auc_score(encoded,scores[known])) if precision is not None else None}


def paired_f1(rows,first,second):
    rng=np.random.default_rng(SEED)
    ids=sorted({r["run"] for r in rows})
    groups={r["run"]:r["group"] for r in rows}
    sets=sorted(set(groups.values()))
    members={group:[i for i,k in enumerate(ids) if groups[k]==group] for group in sets}
    decisions={(r["run"],r["label"],r["method"]):r["decision"]=="ALERT" for r in rows}
    values=[]
    for method in (first,second):
        values.append(np.array([[decisions[k,1,method],decisions[k,0,method]] for k in ids],dtype=int))
    # Preserve both windows and all repeats of sampled mixture configurations.
    draws=np.array([np.concatenate([members[g] for g in rng.choice(sets,len(sets),replace=True)])
                    for _ in range(1000)])
    def f1(x):
        return 2*x[:,0]/(x[:,0]+x[:,1]+len(ids))
    delta=f1(values[0][draws].sum(axis=1))-f1(values[1][draws].sum(axis=1))
    return [float(q) for q in np.quantile(delta,[.025,.975])]


def run(source,out):
    import pickle
    lock=out/"UCI309_LOCK.json"
    manifest=json.loads(lock.read_text(encoding="utf8"))
    if digest(source)!=manifest["archive_sha256"] or sha256(Path(__file__).read_text(encoding="utf8").encode()).hexdigest()!=manifest["code_sha256_lf"]:
        raise ValueError("Locked source or protocol changed")
    partitions={r:[] for r in ("train","validation","test")}
    profiles=[]
    with ZipFile(source) as z:
        for role in ("train","validation","test"):
            if role=="test":
                with (out/"UCI309_TEST_OPENED.json").open("x",encoding="utf8") as f:
                    json.dump({"lock_sha256":digest(lock),"opened_at_utc":datetime.now(timezone.utc).isoformat(),
                               "thresholds":thresholds},f)
            for row in (r for r in manifest["members"] if r["role"]==role):
                windows,n,cadence=one_run(z,row)
                complete=all(feature is not None for _,feature in windows)
                if complete or role=="test":
                    partitions[role].extend({**row,"label":label,"feature":feature if complete else None}
                                            for label,feature in windows)
                profiles.append({**row,"raw_rows":n,"median_dt_s":cadence,"complete_window_pair":complete})
            if role=="train":
                model=fit(partitions[role])
            if role=="validation":
                thresholds=select_thresholds(model,partitions[role])
    payload=out/"UCI309_PUBLIC_DOMAIN_MODELS.pkl"
    payload.write_bytes(pickle.dumps({"model":model,"thresholds":thresholds},protocol=5))
    predictions=[]
    for example in partitions["test"]:
        for case in MISSING:
            for method,score in score_methods(model,example["feature"],case).items():
                predictions.append({"run":example["run"],"group":example["group"],"label":example["label"],
                                    "variant":case,"method":method,"score":score,
                                    "decision":"UNKNOWN" if score is None else "ALERT" if score>=thresholds[method] else "NO_ALERT"})
    report=[]
    for case in MISSING:
        for method in METHODS:
            selection=[r for r in predictions if r["variant"]==case and r["method"]==method]
            report.append({"source":"UCI309_TGS_NATIVE","variant":case,"method":method,
                           "threshold":thresholds[method],**stats(selection)})
    clean=[r for r in predictions if r["variant"]=="clean"]
    write_json(out/"UCI309_EXPERIMENT_SUMMARY.json",{"archive_sha256":digest(source),"fitted_model_sha256":digest(payload),
               "total_raw_rows":sum(r["raw_rows"] for r in profiles),
               "cases_by_role":{role:len({r["run"] for r in rows}) for role,rows in partitions.items()},
               "bootstrap_f1_hybrid_minus_rf_temporal_95":paired_f1(clean,"hybrid_reliability","rf_temporal"),
               "bootstrap_unit":"mixture configuration on 6 held-out groups; two paired windows per run",
               "scope":"UCI source only, phase discrimination; not exposure or fire efficacy on An Tâm"})
    write_rows(out/"UCI309_RUN_PROFILES.csv",profiles)
    write_rows(out/"UCI309_HELD_OUT_PREDICTIONS.csv",predictions)
    write_rows(out/"MODEL_BENCHMARK_UPDATE.csv",report)
    print(len(report),"native-domain metric rows; no fit on An Tâm")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("step",choices=("freeze","score"))
    p.add_argument("--archive",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    (freeze if a.step=="freeze" else run)(a.archive,a.out)
