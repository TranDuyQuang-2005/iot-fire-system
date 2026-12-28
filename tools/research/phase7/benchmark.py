"""Freeze, fit and score a single-site incident-grouped Mendeley research benchmark."""
import argparse
from collections import defaultdict
from datetime import datetime, timezone
from io import StringIO
from pathlib import Path
import json
import math
import pickle
import time
import tracemalloc

import numpy as np
import pandas as pd
import psutil
from scipy.special import logit
from scipy.stats import beta
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, auc, precision_recall_curve, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import RobustScaler

from audit import FILES, STEP, dump, file_digest, load, runs
from features import CHANNELS, FEATURES, FLOORS, GROUPS, NODES, VARIANTS, assert_no_footprint_overlap, grid, prepare_trial


SEED=7323
SPLIT={
    "train":("Wood-E0","Wood-E1","Cable-E0","Cable-E1","Candles-E0","Lunts-E0","Ethanol-E0","Deodorant-E0"),
    "validation":("Lunts-E1","Candles-E1","Ethanol-E1","Ethanol-E2"),
    "test":("Wood-E2","Cable-E3","Candles-E2","Lunts-E2","Ethanol-E3","Deodorant-E1","Hairspray-E0"),
}
METHODS=("rule_proxy","logistic","random_forest","hybrid_v5","hybrid_temporal","hybrid_reliability_no_history",
         "thermal_only_logistic")
THRESHOLDS=(.35,.40,.45,.50,.55,.60,.65)
SCRIPT_DIR=Path(__file__).resolve().parent


def verify_source(path):
    name,size,digest=FILES["source"]
    source=path/name
    if not source.is_file() or source.stat().st_size!=size or file_digest(source)!=digest:
        raise ValueError("Original CSV differs from publisher digest")
    return source


def freeze(dataset,out):
    path=out/"PHASE7_PROTOCOL_LOCK.json"
    if path.exists():
        raise FileExistsError(path)
    verify_source(dataset)
    clean_labels=load(dataset,"curated",labels_only=True)
    trial_list=runs(clean_labels)
    footprints=assert_no_footprint_overlap(trial_list)
    flat=[item for role in SPLIT.values() for item in role]
    if set(flat)!={r["id"] for r in trial_list} or len(flat)!=len(set(flat)):
        raise ValueError("Locked roles must partition every trial exactly once")
    lock={
        "locked_at_utc":datetime.now(timezone.utc).isoformat(),"source_files":{k:dict(zip(("file","bytes","sha256"),v)) for k,v in FILES.items()},
        "source_code_sha256":{name:file_digest(SCRIPT_DIR/name) for name in ("audit.py","features.py","benchmark.py")},
        "site":"EN54_ROOM_1","split":{k:list(v) for k,v in SPLIT.items()},"seed":SEED,
        "channels":list(CHANNELS),"features":list(FEATURES),"modality_indices":[list(g) for g in GROUPS],
        "methods":list(METHODS),"fault_variants":list(VARIANTS),
        "grouping":"contiguous fleet experiment area, scenario + repetition, all nodes and 2 versions in same role",
        "split_policy":"incident-grouped within one site, prespecified stratified by material and nuisance; no site generalization",
        "reference":"earliest majority curated Fire + active phase, or earliest majority nuisance label",
        "endpoint":"one decision per trial at reference+120 seconds, fire anchor must still be active",
        "baseline_seconds_before_trial_start":[180,70],"comparison_history_seconds":[-50,300],
        "background":"five time ticks before experiment start; contextual, not independent trials",
        "fit_seconds_relative_reference":[30,60,90,120,150,180],
        "fit_background_seconds_relative_start":[-40,-10],"node_aggregation":"median across available nodes",
        "primary_precision_recall":"abstention positive counts as non-detection; separate coverage and negative abstentions",
        "probability_calibration":"regularized Platt on 4 validation trial anchors if two scored per class; otherwise identity",
        "threshold_grid":list(THRESHOLDS),"validation_policy":"minimize 2*FN+FP+0.25*negative_abstentions; ties toward 0.5",
        "label_policy":"omit Ventilating/End_of_Experiment/Unknown, mixed with no majority and pre-reference fire intervals",
        "timing_policy":"first two consecutive alerts, only dataset reference and phase marker, no independent onset claim",
        "transport_policy":"right-closed receipt bins; simulated copied node/time ids deduplicated before trailing features",
        "trial_footprints_nonoverlap":len(footprints),
        "fault_scope":"all experiments use original raw signals only; row-wise curated features are never used",
    }
    dump(path,lock)
    print("Frozen Phase 7 protocol",file_digest(path))


def read_raw_subset(source,footprints):
    # Filter by temporal membership before parsing any sensor values in a different role.
    windows=[((a-STEP).to_pydatetime(),b.to_pydatetime()) for a,b,_ in footprints]
    with source.open(encoding="utf-8-sig",newline="") as handle:
        included=[next(handle)]
        for row in handle:
            stamp=datetime.fromisoformat(row.partition(",")[0])
            if any(a<stamp<=b for a,b in windows):
                included.append(row)
    data=pd.read_csv(StringIO("".join(included)),usecols=["Date","Sensor_ID",*CHANNELS])
    data=data.rename(columns={"Date":"ts","Sensor_ID":"node"})
    data["ts"]=pd.to_datetime(data.ts,utc=True,format="ISO8601")
    data=data.sort_values("ts",kind="stable")
    data["node"]=data.node.str.extract(r"(\d{4})$",expand=False)
    if not set(data.node)<=set(NODES):
        raise ValueError("Unexpected node in recorded role")
    return grid(data)


def trial_records(raw,labels,trial_list,variant):
    records=[]
    retries=0
    for trial in trial_list:
        rows,count=prepare_trial(raw,labels,trial,variant)
        records.extend(rows)
        retries+=count
    return records,retries


def weights(records):
    counts=defaultdict(int)
    for r in records:
        counts[r.group,r.label]+=1
    w=np.array([1./counts[r.group,r.label] for r in records])
    return w/w.mean()


def estimator(kind):
    if kind=="random_forest":
        return make_pipeline(SimpleImputer(strategy="median",keep_empty_features=True),
                             RandomForestClassifier(n_estimators=72,max_depth=5,min_samples_leaf=2,
                                                    random_state=SEED,n_jobs=1,class_weight="balanced"))
    return make_pipeline(SimpleImputer(strategy="median",keep_empty_features=True),RobustScaler(),
                         LogisticRegression(class_weight="balanced",C=.4,max_iter=1500,random_state=SEED))


def train(records):
    keep=[r for r in records if r.fit_window and r.label>=0]
    features=np.stack([r.values for r in keep])
    labels=np.array([r.label for r in keep])
    if set(labels)!={0,1}:
        raise ValueError("Development set lacks a class")
    w=weights(keep)
    models={}
    for key in ("logistic","random_forest","thermal_only_logistic"):
        cols=features[:,:2,:] if key=="thermal_only_logistic" else features
        est=estimator(key)
        fit_name="randomforestclassifier" if key=="random_forest" else "logisticregression"
        models[key]=est.fit(cols.reshape(len(cols),-1),labels,**{fit_name+"__sample_weight":w})
    experts=[]
    for j in range(len(CHANNELS)):
        xx=features[:,j,:]
        good=np.isfinite(xx).all(axis=1)
        interpreter=estimator("logistic") if set(labels[good])=={0,1} else None
        if interpreter is not None:
            interpreter.fit(xx[good],labels[good],logisticregression__sample_weight=w[good])
        experts.append(interpreter)
    limit=[]
    for j in range(len(CHANNELS)):
        s=np.abs(features[labels==0,j,0])
        finite=s[np.isfinite(s)]
        limit.append(max(FLOORS[j],float(np.quantile(finite,.90))) if len(finite) else FLOORS[j])
    return {**models,"experts":experts,"limits":np.array(limit),"training_windows":len(keep)}


def scores(model,records):
    x=np.stack([r.values for r in records])
    q=np.stack([r.q for r in records])
    robust_q=np.stack([r.enhanced_q for r in records])
    present=np.isfinite(x[:,:,0])
    n=len(x)
    out={name:np.full(n,np.nan) for name in METHODS}
    active_modalities=np.sum(np.stack([np.any(present[:,cols],axis=1) for cols in GROUPS]),axis=0)
    for name in ("logistic","random_forest","thermal_only_logistic"):
        allowed=present[:,:2].any(axis=1) if name=="thermal_only_logistic" else active_modalities>=2
        cols=x[:,:2,:] if name=="thermal_only_logistic" else x
        if allowed.any():
            part=cols[allowed]
            out[name][allowed]=model[name].predict_proba(part.reshape(len(part),-1))[:,1]
    replies=np.full_like(q,np.nan)
    for j,expert in enumerate(model["experts"]):
        good=present[:,j]
        if expert is not None and good.any():
            replies[good,j]=expert.predict_proba(x[good,j,:])[:,1]
    excursions=np.abs(x[:,:,0])/model["limits"]
    previous=[]
    last_group=None
    for i,r in enumerate(records):
        if last_group!=r.group:
            previous=[]
            last_group=r.group
        def pooled(eligible,weights):
            group_alarm=[]
            group_prob=[]
            trust=[]
            for cols in GROUPS:
                selected=[j for j in cols if eligible[j] and np.isfinite(excursions[i,j])]
                if selected:
                    group_alarm.append(float(np.median(excursions[i,selected])))
                trained=[j for j in selected if np.isfinite(replies[i,j])]
                if trained:
                    group_prob.append(float(np.average(replies[i,trained],weights=weights[trained])))
                    trust.append(float(np.mean(weights[trained])))
            a=sorted(group_alarm)
            rule=(a[-2]/(1+a[-2])) if len(a)>=2 else np.nan
            hybrid=(.82*np.average(group_prob,weights=trust)+.18*rule
                    if len(group_prob)>=2 and np.isfinite(rule) else np.nan)
            return rule,hybrid
        rule,_=pooled(present[i],np.ones(len(CHANNELS)))
        _,v5=pooled(q[i]>=.5,q[i])
        _,robust=pooled(robust_q[i]>=.5,robust_q[i])
        out["rule_proxy"][i],out["hybrid_v5"][i],out["hybrid_reliability_no_history"][i]=rule,v5,robust
        if np.isfinite(robust):
            past=[score for j,score in previous[-3:] if r.tick-j<=30 and np.isfinite(score)]
            out["hybrid_temporal"][i]=.75*robust+.25*np.median(past) if past else robust
        previous.append((r.tick,robust))
    return out


def probabilities(calibrator,raw):
    shaped=np.array(raw,copy=True)
    allowed=np.isfinite(shaped)
    if calibrator is not None and allowed.any():
        z=logit(np.clip(shaped[allowed],.001,.999))
        shaped[allowed]=calibrator.predict_proba(z[:,None])[:,1]
    return shaped


def calibrate(records,out):
    primary=np.array([r.primary for r in records])
    y=np.array([r.label for r in records])[primary]
    calibrators={}
    thresholds={}
    for name,raw in out.items():
        val=raw[primary]
        provided=np.isfinite(val)
        cl=None
        if provided.sum()>=4 and all(np.count_nonzero((y==lab)&provided)>=2 for lab in (0,1)):
            z=logit(np.clip(val[provided],.001,.999))
            cl=LogisticRegression(C=.4,random_state=SEED).fit(z[:,None],y[provided])
        calibrators[name]=cl
        q=probabilities(cl,val)
        def cost(threshold):
            alerts=q>=threshold
            fp=np.count_nonzero(alerts & (y==0))
            fn=np.count_nonzero(~alerts & (y==1))
            unknown_negative=np.count_nonzero(~provided & (y==0))
            return 2*fn+fp+.25*unknown_negative,abs(threshold-.5),-threshold
        thresholds[name]=min(THRESHOLDS,key=cost)
    return calibrators,thresholds


def safe_rate(num,den):
    return float(num/den) if den else None


def interval(n,k):
    if not n:
        return None,None
    return (float(beta.ppf(.025,k,n-k+1)) if k else 0.0,
            float(beta.ppf(.975,k+1,n-k)) if k<n else 1.0)


def metric(y,raw,p,threshold):
    y=np.asarray(y,dtype=bool)
    scored=np.isfinite(p)
    positive=p>=threshold
    tp=int(np.count_nonzero(positive&y))
    fp=int(np.count_nonzero(positive&~y))
    fn=int(np.count_nonzero(~positive&scored&y))
    tn=int(np.count_nonzero(~positive&scored&~y))
    unknown_pos=int(np.count_nonzero(~scored&y))
    unknown_neg=int(np.count_nonzero(~scored&~y))
    positives=int(y.sum())
    negatives=len(y)-positives
    ap=roc=pr_auc=brier=raw_brier=None
    if scored.any():
        brier=float(np.mean((p[scored]-y[scored])**2))
        raw_brier=float(np.mean((raw[scored]-y[scored])**2))
    if set(y[scored])=={False,True}:
        ap=float(average_precision_score(y[scored],p[scored]))
        roc=float(roc_auc_score(y[scored],p[scored]))
        prec,rec,_=precision_recall_curve(y[scored],p[scored])
        pr_auc=float(auc(rec,prec))
    recall_lo,recall_hi=interval(positives,tp)
    fpr_lo,fpr_hi=interval(negatives,fp)
    return {"trials":len(y),"positive_trials":positives,"negative_trials":negatives,"tp":tp,"fp":fp,
            "fn_scored":fn,"tn_scored":tn,"unknown_positive":unknown_pos,"unknown_negative":unknown_neg,
            "coverage":float(np.mean(scored)),"precision":safe_rate(tp,tp+fp),"recall":safe_rate(tp,positives),
            "f1":safe_rate(2*tp,2*tp+fp+fn+unknown_pos),"fpr":safe_rate(fp,negatives),
            "fnr_including_abstain":safe_rate(fn+unknown_pos,positives),"ap_scored":ap,"pr_auc_scored":pr_auc,
            "roc_auc_scored":roc,"brier_scored_raw":raw_brier,"brier_scored_calibrated":brier,
            "recall_exact95_low":recall_lo,"recall_exact95_high":recall_hi,
            "fpr_exact95_low":fpr_lo,"fpr_exact95_high":fpr_hi}


def timing(records,trial,values,threshold):
    ticks=[r.tick for r in records]
    alert=np.isfinite(values)&(values>=threshold)
    confirmation=[i for i in range(1,len(records)) if alert[i-1] and alert[i] and ticks[i]-ticks[i-1]==10]
    after=[i for i in confirmation if ticks[i-1]>=0 and records[i-1].label==records[i].label==1]
    negative=[i for i in confirmation if ticks[i-1]>=0 and records[i-1].scope==records[i].scope=="nuisance"]
    background=[i for i in confirmation if records[i-1].scope==records[i].scope=="background"]
    t_mark=pd.Timestamp(trial["reference_utc"])
    flaming=pd.Timestamp(trial["flaming_marker_utc"]) if trial["flaming_marker_utc"] else None
    delay=ticks[after[0]] if after else None
    phase_margin=(flaming-t_mark).total_seconds()-delay if flaming is not None and delay is not None else None
    return {"trial":trial["id"],"condition":trial["condition"],"first_confirmed_active_after_reference_s":delay,
            "descriptive_margin_to_curated_flaming_s":phase_margin,
            "pre_reference_confirmations":sum(ticks[i]<0 for i in confirmation),
            "nuisance_session_any_confirmation":bool(negative),"background_any_confirmation":bool(background),
            "nuisance_observation_s":sum(r.scope=="nuisance" and r.tick>=0 for r in records)*10,
            "background_observation_s":sum(r.scope=="background" for r in records)*10,
            "stream_coverage":float(np.isfinite(values).mean())}


def profile(model,records):
    chunk=records[:24]
    elapsed=[]
    cpu=[]
    process=psutil.Process()
    rss_before=process.memory_info().rss
    for _ in range(8):
        a,b=time.perf_counter(),time.process_time()
        scores(model,chunk)
        elapsed.append((time.perf_counter()-a)*1e3)
        cpu.append((time.process_time()-b)*1e3)
    tracemalloc.start()
    scores(model,chunk)
    _,peak=tracemalloc.get_traced_memory()
    tracemalloc.stop()
    total=process.memory_info()
    return {"windows_per_batch":len(chunk),"iterations":8,"median_ms_batch":float(np.median(elapsed)),
            "p95_ms_batch":float(np.quantile(elapsed,.95)),"mean_cpu_ms_batch":float(np.mean(cpu)),
            "rss_snapshot_before_bytes":rss_before,"rss_snapshot_after_bytes":total.rss,
            "process_peak_working_set_bytes":getattr(total,"peak_wset",None),"traced_python_peak_bytes":peak,
            "scope":"Host model scoring only; feature generation and physical transport excluded."}


def evaluate(dataset,out):
    frozen=out/"PHASE7_PROTOCOL_LOCK.json"
    lock=json.loads(frozen.read_text(encoding="utf-8"))
    if any(file_digest(SCRIPT_DIR/name)!=digest for name,digest in lock["source_code_sha256"].items()):
        raise ValueError("Source code changed after freeze")
    opening=out/"TEST_OPENED.json"
    if opening.exists():
        raise FileExistsError("This evaluation already opened the locked test")
    source=verify_source(dataset)
    labels=load(dataset,"curated",labels_only=True)
    trials=runs(labels)
    groups={role:[r for r in trials if r["id"] in ids] for role,ids in SPLIT.items()}
    development={}
    for role in ("train","validation"):
        cohort=groups[role]
        raw=read_raw_subset(source,assert_no_footprint_overlap(cohort))
        development[role],_=trial_records(raw,labels,cohort,"clean")
    model=train(development["train"])
    cals,thresholds=calibrate(development["validation"],scores(model,development["validation"]))
    with (out/"PHASE7_RESEARCH_MODELS.pkl").open("wb") as e:
        pickle.dump({"model":model,"calibrators":cals,"thresholds":thresholds,"lock":lock},e,protocol=5)
    dump(opening,{"opened_at_utc":datetime.now(timezone.utc).isoformat(),"lock_sha256":file_digest(frozen),
                  "model_sha256":file_digest(out/"PHASE7_RESEARCH_MODELS.pkl"),"validation_thresholds":thresholds,
                  "calibrated":{k:v is not None for k,v in cals.items()},
                  "training_windows":model["training_windows"]})
    target=groups["test"]
    test=read_raw_subset(source,assert_no_footprint_overlap(target))
    all_metrics=[]
    predictions=[]
    traces=[]
    case_details=[]
    by_id={r["id"]:r for r in target}
    reference=None
    fault_report={}
    for variant in VARIANTS:
        records,retries=trial_records(test,labels,target,variant)
        actual=np.array([r.label for r in records])
        primary=np.array([r.primary for r in records])
        per_case={k:np.array([r.group==k for r in records]) for k in by_id}
        measures=scores(model,records)
        fault_report[variant]={"retransmission_copies_removed":retries,"windows":len(records)}
        if variant=="clean":
            reference=measures
            dump(out/"HOST_RESOURCE_PROFILE.json",profile(model,records))
        if variant=="duplicates" and any(not np.array_equal(measures[k],reference[k],equal_nan=True) for k in METHODS):
            raise ValueError("Duplicate injection changed causal decisions")
        for method,raw in measures.items():
            threshold=thresholds[method]
            calibrated=probabilities(cals[method],raw)
            all_metrics.append({"variant":variant,"method":method,"threshold":threshold,
                                **metric(actual[primary],raw[primary],calibrated[primary],threshold)})
            for row,value,original in zip(records,calibrated,raw):
                if row.primary:
                    predictions.append({"variant":variant,"method":method,"trial":row.group,"scope":row.scope,
                                        "label":row.label,"p":value,"raw_score":original,
                                        "decision":"UNKNOWN" if not math.isfinite(value) else "ALERT" if value>=threshold else "NO_ALERT"})
                if variant=="clean":
                    traces.append({"method":method,"trial":row.group,"relative_reference_s":row.tick,"scope":row.scope,
                                   "label":row.label,"p":value,"threshold":threshold})
            for case, mask in per_case.items():
                record_subset=[row for row,keep in zip(records,mask) if keep]
                case_details.append({"variant":variant,"method":method,
                                     **timing(record_subset,by_id[case],calibrated[mask],threshold)})
        print("Evaluated",variant,flush=True)
    for name,table in (("MODEL_BENCHMARK.csv",all_metrics),("TRIAL_PREDICTIONS.csv",predictions),
                       ("REFERENCE_TIMING.csv",case_details),("CAUSAL_TRACES.csv",traces)):
        pd.DataFrame(table).to_csv(out/name,index=False,lineterminator="\n")
    dump(out/"FAULT_SCENARIOS.json",fault_report)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("freeze","score"))
    parser.add_argument("--dataset",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    (freeze if args.action=="freeze" else evaluate)(args.dataset,args.out)
