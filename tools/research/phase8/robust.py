"""Causal deadline, freshness and partial-window evaluation for Phase 8."""
import argparse
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
import json
import pickle
import sys
import time
import tracemalloc

import numpy as np
import pandas as pd
import psutil
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import RobustScaler

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"phase7"))
import benchmark as previous
from audit import FILES, dump, file_digest, load, majority, runs
from features import CHANNELS, FLOORS, GROUPS, NODES, assert_no_footprint_overlap, prepare_trial, variant_packets

SEED=80427
MAX_AGE_TICKS=4
HISTORY_TICKS=12
MIN_BASE=4
MIN_OBS=3
VARIANTS=("clean","burst_loss","random_loss","delayed_reordered","duplicates","out_of_order","clock_skew",
          "missing_temperature","missing_humidity","without_combustion_gas","without_uv","without_pm",
          "saturation","all_sensors_missing","combined")
P7_VARIANTS={"clean","burst_loss","delayed_reordered","duplicates","without_combustion_gas","without_uv",
             "without_pm","all_sensors_missing","combined"}
AUGMENT=("clean","random_loss","missing_temperature","missing_humidity","without_pm")
END={"burst_loss":130,"delayed_reordered":280,"random_loss":250,"duplicates":260,"out_of_order":220,
     "clock_skew":220,"combined":300}
METHODS=("phase7_full","phase7_thermal","adaptive_full","adaptive_common","adaptive_hybrid")
CANDIDATES=METHODS[2:]
P7_REF={"phase7_full":"hybrid_temporal","phase7_thermal":"thermal_only_logistic"}


def fingerprint_inputs(directory,artifacts):
    out={}
    for kind,(filename,size,digest) in FILES.items():
        src=directory/filename
        if src.stat().st_size!=size or file_digest(src)!=digest:
            raise ValueError("Phase 7 dataset changed")
        out[kind]=digest
    model=artifacts/"PHASE7_RESEARCH_MODELS.pkl"
    expected=json.loads((artifacts/"TEST_OPENED.json").read_text(encoding="utf-8"))["model_sha256"]
    if file_digest(model)!=expected or expected!="e443a2dec05df77c8da3ac9d8fe35b5963ba31d13369aeb58530809845ecd567":
        raise ValueError("Phase 7 model artifact changed")
    out["phase7_model"]=expected
    return out


def freeze(dataset,artifacts,out):
    lock=out/"LOCKED_EVALUATION_MANIFEST.json"
    if lock.exists():
        raise FileExistsError(lock)
    dump(lock,{"created_utc":datetime.now(timezone.utc).isoformat(),
               "base_commit":"63bff23925cf029377e1818a0757d2618c178a38",
               "scope":"exploratory; Phase 7 roster reused and already opened",
               "independent_validation":"BLOCKED_NO_NEW_COMPATIBLE_COHORT",
               "phase7_input_hashes":fingerprint_inputs(dataset,artifacts),
               "code_sha256":{p.name:file_digest(p) for p in sorted(HERE.glob("*.py")) if not p.name.startswith("test_")},
               "roles":{k:list(v) for k,v in previous.SPLIT.items()},
               "sensor_mapping":{"COMMON_SENSOR":[CHANNELS[0],CHANNELS[1]],"FULL_SENSOR":list(CHANNELS),
                                 "AN_TAM_NATIVE":["Temperature","Humidity","SmokeRaw","FlameDetected"],
                                 "excluded_native":["MQ-2 DO","CO","CO2","PM","H2","VOC","UV"]},
               "sampling_s":10,"trailing_history_s":HISTORY_TICKS*10,"max_sample_age_s":MAX_AGE_TICKS*10,
               "minimum_samples":MIN_OBS,"minimum_baseline":MIN_BASE,"fit_variants":list(AUGMENT),
               "diagnostic_baseline":"Phase 7 model and features, original faults reused",
               "normalization":"RobustScaler fitted on train only; no future interpolation; missing masks explicit",
               "thresholds":"select 0.40,0.50,0.60 by validation cost 2FN+FP+0.25 UNKNOWN-negative for clean/partial/delay equally; tie nearest 0.50",
               "probability_claim":"uncalibrated scores; risk–coverage is descriptive and not a threshold selection",
               "abstention":"require sufficient samples, recent delivery, paired modalities for full; thermal one-channel selective at margin .12",
               "variants":list(VARIANTS),"seed":SEED,
               "endpoint":"one window per group at annotation +120 s; wider timing exploratory",
               "transport":"inherited Phase 5 finite-outbox host simulation over fleet frames, capacity 24, two sends/s, outages 80–105/80–140 s plus lost ACK",
               "native_scope":"sensor-domain observations and diagnostic agreement only, zero fit fire labels",
               "locks_after_development":["MODEL_LOCK.json"],"heldout_already_seen":True})
    print("Frozen exploratory protocol",file_digest(lock))


def tolerance_gate(values,arrival,source,issued,at):
    # In simulation the immutable original tick is an independent receipt/sequence reference.
    good=(arrival<=at)&(source<=at)&(source>=0)&(np.abs(source-issued)<=1)
    return np.where(good[:,:,None],values,np.nan)


def faults(values,clock,ref,name,key,delivery=None):
    relative=((clock-ref).total_seconds()/10).astype(int).to_numpy()
    n=len(relative)
    base=np.broadcast_to(np.arange(n)[:,None],(n,len(NODES)))
    retry=0
    if delivery is not None:
        values=values.copy()
        arrival=np.full(base.shape,10*n)
        for offset,when in delivery.items():
            arrival[offset,:]=when
        return values,arrival,base.copy(),base,0
    canonical=name if name in P7_VARIANTS else "clean"
    data,arrival=variant_packets(values,clock,ref,canonical)
    source=base.copy()
    mask=(relative>=4)&(relative<=24)
    if name=="random_loss":
        rng=np.random.default_rng(SEED+sum(map(ord,key)))
        data[mask & (rng.random(n)<.25),:,:]=np.nan
        misses=rng.random((n,len(NODES)))<.25
        data[misses & mask[:,None]]=np.nan
    elif name=="out_of_order":
        late=(relative>=5)&(relative<=20)&(relative%2==0)
        arrival[late,::2]+=3
    elif name=="clock_skew":
        source[(relative>=5)&(relative<=20),:]+=3
    elif name in ("missing_temperature","missing_humidity"):
        data[:,:,0 if name=="missing_temperature" else 1]=np.nan
    elif name=="saturation":
        # Synthetic explicit invalid-status injection for two Mendeley channels, not inferred from real concentration.
        data[mask,:,2]=np.nan
        data[mask,:,5]=np.nan
    if name in ("duplicates","combined"):
        retry=int(np.count_nonzero((relative>=5)&(relative<=25)&(relative%3==0)))*len(NODES)
    return data,arrival,source,base,retry


def summary(values,baseline,ages):
    """Per-channel native deltas, trend and persistence plus explicit coverage/age."""
    feature=np.full((len(CHANNELS),5),np.nan)
    quality=np.zeros(len(CHANNELS))
    max_age=np.full(len(CHANNELS),np.nan)
    counts=np.zeros(len(CHANNELS),dtype=int)
    why=Counter()
    for col in range(len(CHANNELS)):
        node_values=[]
        quals=[]
        node_ages=[]
        node_counts=[]
        for node in range(len(NODES)):
            anchor=baseline[:,node,col]
            series=values[:,node,col]
            ix=np.flatnonzero(np.isfinite(series))
            ref=anchor[np.isfinite(anchor)]
            if len(ref)<MIN_BASE:
                why["baseline_support"]+=1
                continue
            if len(ix)<MIN_OBS:
                why["recent_support"]+=1
                continue
            age=ages[ix[-1],node]
            if age>MAX_AGE_TICKS:
                why["stale"]+=1
                continue
            baseline_value=np.median(ref)
            noise=max(FLOORS[col],2*np.median(np.abs(ref-baseline_value)))
            deltas=series[ix]-baseline_value
            node_values.append([np.median(deltas),deltas[-1],np.std(deltas),
                               (deltas[-1]-deltas[0])/max(1,ix[-1]-ix[0]),
                               np.mean(np.abs(deltas)>noise)])
            quals.append(min(1.,len(ix)/6.,len(ref)/7.)*(1-.12*age))
            node_ages.append(float(age)*10)
            node_counts.append(len(ix))
        if node_values:
            feature[col]=np.median(node_values,axis=0)
            quality[col]=float(np.median(quals))*min(1.,len(quals)/3)
            max_age[col]=float(np.median(node_ages))
            counts[col]=max(node_counts)
    return feature,quality,max_age,counts,why


def plan(trial,raw):
    a=pd.Timestamp(trial["start_utc"])
    end=pd.Timestamp(trial["end_utc"])
    ref=pd.Timestamp(trial["reference_utc"])
    clock=pd.date_range(a-pd.Timedelta(seconds=180),min(end,ref+pd.Timedelta(seconds=300)),freq="10s")
    ix=pd.MultiIndex.from_product([clock,NODES],names=["ts","node"])
    v=raw.reindex(ix).to_numpy().reshape((len(clock),len(NODES),len(CHANNELS)))
    return a,end,ref,clock,v


def windows(raw,labels,trial,name,delivery=None):
    start,end,ref,clock,values=plan(trial,raw)
    data,arrival,source,issued,retries=faults(values,clock,ref,name,trial["id"],delivery)
    b=(clock>=start-pd.Timedelta(seconds=180)) & (clock<=start-pd.Timedelta(seconds=70))
    span=labels.loc[labels.ts.between(start,end)]
    active=majority(span,"fire_label").eq("Fire") & ~majority(span,"progress_label").isin(
        {"Ventilating","End_of_Experiment","Unknown","AMBIGUOUS"})
    follow=[]
    for i,stamp in enumerate(clock):
        if stamp<start-pd.Timedelta(seconds=50):
            continue
        x=(stamp-ref).total_seconds()
        label=0 if stamp<start or trial["condition"]=="nuisance" else 1 if active.get(stamp,False) else -1
        primary=x==120 and label==int(trial["condition"]=="fire")
        fit=(stamp<start and (stamp-start).total_seconds() in (-40,-10)
             or label==int(trial["condition"]=="fire") and stamp>=start and 30<=x<=180 and x%30==0)
        left=max(0,i-HISTORY_TICKS)
        useful=tolerance_gate(data[left:i+1],arrival[left:i+1],source[left:i+1],issued[left:i+1],i)
        past=tolerance_gate(data[b],arrival[b],source[b],issued[b],i)
        ft,q,age,obs,why=summary(useful,past,i-source[left:i+1])
        follow.append({"trial":trial["id"],"tick":int(x),"label":label,"primary":primary,"fit":fit,
                       "x":ft,"q":q,"age":age,"observations":obs,"why":why,"retries":retries})
    return follow


def vector(row,idx):
    values=row["x"][idx].copy()
    values[row["q"][idx]<.35]=np.nan
    missing=~np.isfinite(values[:,0])
    # Zero is a placeholder with an explicit mask, not an input sensor reading.
    return np.concatenate((np.nan_to_num(values,nan=0).ravel(),missing.astype(float)))


def train(records):
    chosen=[r for r in records if r["fit"] and r["label"]>=0]
    totals=Counter((r["trial"],r["label"]) for r in chosen)
    fitted={}
    for name,idx in (("full",list(range(len(CHANNELS)))),("common",[0,1])):
        used=[r for r in chosen if (r["q"][idx]>=.35).any()]
        x=np.stack([vector(r,idx) for r in used])
        y=np.array([r["label"] for r in used])
        w=np.array([1./totals[r["trial"],r["label"]] for r in used])
        estimator=make_pipeline(RobustScaler(),LogisticRegression(C=.4,class_weight="balanced",
                                                                     max_iter=1500,random_state=SEED))
        fitted[name]=estimator.fit(x,y,logisticregression__sample_weight=w/w.mean())
    baseline=np.asarray([r["x"][:,0] for r in chosen if r["label"]==0])
    fitted["limits"]=np.asarray([max(FLOORS[j],np.nanquantile(np.abs(baseline[:,j]),.9)) for j in range(len(CHANNELS))])
    fitted["fit_rows"]=len(chosen)
    return fitted


def estimate(model,records,thresholds=None):
    q=np.stack([r["q"] for r in records])
    x=np.stack([r["x"] for r in records])
    indices=list(range(len(CHANNELS)))
    known=q>=.35
    active=np.stack([np.any(known[:,g],axis=1) for g in GROUPS],axis=1)
    thermal=known[:,:2].sum(axis=1)
    pa=model["full"].predict_proba(np.stack([vector(r,indices) for r in records]))[:,1]
    pb=model["common"].predict_proba(np.stack([vector(r,[0,1]) for r in records]))[:,1]
    available=np.isfinite(x[:,:,0]) & known
    rule=np.full(len(q),np.nan)
    for i,num in enumerate(active.sum(axis=1)):
        if num>=2:
            score=sorted(float(np.median(np.abs(x[i,np.array(g)[available[i,g]],0])/model["limits"][np.array(g)[available[i,g]]]))
                         for g in GROUPS if available[i,g].any())
            rule[i]=score[-2]/(1+score[-2])
    full=active.sum(axis=1)>=3
    common=(thermal==2)|((thermal==1)&(np.abs(pb-.5)>=.12))
    af=np.where(full,pa,np.nan)
    ac=np.where(common,pb,np.nan)
    hybrid=np.where(full,.85*pa+.15*rule,ac)
    return {"adaptive_full":af,"adaptive_common":ac,"adaptive_hybrid":hybrid}


def select(model,by_fault):
    result={}
    for method in CANDIDATES:
        def cost(t):
            score=0.
            for records in by_fault.values():
                selected=[r for r in records if r["primary"]]
                p=estimate(model,selected)[method]
                y=np.array([r["label"] for r in selected])
                score+=2*np.count_nonzero((y==1)&~(p>=t))+np.count_nonzero((y==0)&(p>=t))
                score+=.25*np.count_nonzero((y==0)&~np.isfinite(p))
            return score,abs(t-.5),-t
        result[method]=min((.4,.5,.6),key=cost)
    return result


def recovery(records,p,end):
    if end is None:
        return None
    for i,r in enumerate(records[:-1]):
        following=records[i+1]
        if r["tick"]>=end and following["tick"]-r["tick"]==10 and np.isfinite(p[i:i+2]).all():
            return following["tick"]-end
    return None


def develop(dataset,artifacts,out):
    d=json.loads((out/"LOCKED_EVALUATION_MANIFEST.json").read_text(encoding="utf-8"))
    if d["phase7_input_hashes"]!=fingerprint_inputs(dataset,artifacts) or any(file_digest(HERE/name)!=h for name,h in d["code_sha256"].items()):
        raise ValueError("Frozen code or data changed")
    source=previous.verify_source(dataset)
    labels=load(dataset,"curated",labels_only=True)
    cohort=runs(labels)
    parts={role:[r for r in cohort if r["id"] in ids] for role,ids in d["roles"].items()}
    assert_no_footprint_overlap(cohort)
    dev={role:previous.read_raw_subset(source,assert_no_footprint_overlap(parts[role])) for role in ("train","validation")}
    trained=train([r for v in AUGMENT for trial in parts["train"] for r in windows(dev["train"],labels,trial,v)])
    validation={v:[r for trial in parts["validation"] for r in windows(dev["validation"],labels,trial,v)]
                for v in ("clean","delayed_reordered","missing_humidity")}
    chosen=select(trained,validation)
    product=out/"PHASE8_MODELS.pkl"
    with product.open("wb") as handle:
        pickle.dump({"model":trained,"thresholds":chosen},handle,protocol=5)
    dump(out/"MODEL_LOCK.json",{"model_sha256":file_digest(product),"thresholds":chosen,
         "evaluation_manifest_sha256":file_digest(out/"LOCKED_EVALUATION_MANIFEST.json"),
         "saved_at_utc":datetime.now(timezone.utc).isoformat(),"training_rows_after_augmentation":trained["fit_rows"]})
    return cohort,labels,parts,source,trained,chosen


def profile(model,raw,labels,trial,out):
    feature=[]
    score=[]
    cpu=[]
    process=psutil.Process()
    rss=process.memory_info().rss
    for _ in range(5):
        c=time.process_time()
        t=time.perf_counter()
        r=windows(raw,labels,trial,"clean")
        m=time.perf_counter()
        estimate(model,r)
        end=time.perf_counter()
        feature.append((m-t)*1000/len(r))
        score.append((end-m)*1000/len(r))
        cpu.append((time.process_time()-c)*1000/len(r))
    tracemalloc.start()
    estimate(model,r)
    _,peak=tracemalloc.get_traced_memory()
    tracemalloc.stop()
    stats=lambda samples:{f"p{q}_ms":float(np.percentile(samples,q)) for q in (50,95,99)}
    mem=process.memory_info()
    dump(out/"RESOURCE_PROFILE.json",{"repeats":5,"batch_windows":len(r),"feature_ms_per_window_batch_average":stats(feature),
             "inference_ms_per_window_batch_average":stats(score),"mean_cpu_ms_per_window":float(np.mean(cpu)),
             "rss_before_bytes":rss,"rss_after_bytes":mem.rss,"process_peak_working_set_bytes":getattr(mem,"peak_wset",None),
             "traced_inference_alloc_peak_bytes":peak,"model_pickle_bytes":(out/"PHASE8_MODELS.pkl").stat().st_size,
             "note":"host batch averages across repetitions, includes Python and full process memory; no ESP32 or wire measurement"})


def diagnostics(raw,labels,trial,variant,record):
    a,_,reference,clock,values=plan(trial,raw)
    nearest=np.where(clock==reference+pd.Timedelta(seconds=120))[0][0]
    data,arrival,*_=faults(values,clock,reference,variant,trial["id"])
    left=nearest-6
    available=np.isfinite(data[left:nearest+1]) & (arrival[left:nearest+1]<=nearest)[:,:,None]
    age=np.min(np.where(available,nearest-np.arange(left,nearest+1)[:,None,None],1000),axis=0)
    count=available.sum(axis=0)
    base=(clock>=a-pd.Timedelta(seconds=180))&(clock<=a-pd.Timedelta(seconds=70))
    baseline_ok=np.isfinite(data[base]).sum(axis=0)>=4
    source_count=np.isfinite(data[left:nearest+1]).sum(axis=0)
    return {"trial":trial["id"],"variant":variant,"p7_baseline_valid_node_channels":int(baseline_ok.sum()),
            "p7_recent_below_3_node_channels":int((count<3).sum()),
            "p7_stale_over_20s_or_absent_node_channels":int((age>2).sum()),
            "p7_node_channels_with_3_source_samples_but_late":int(((source_count>=3)&(count<3)).sum()),
            "p8_usable_channels":int((record["q"]>=.35).sum()),"p8_reason_baseline_support":record["why"]["baseline_support"],
            "p8_reason_recent_support":record["why"]["recent_support"],"p8_reason_stale":record["why"]["stale"]}


def evaluate(dataset,artifacts,out):
    if (out/"MODEL_LOCK.json").exists():
        raise FileExistsError("Use a new output directory for reproduction")
    cohort,labels,parts,source,model,ts=develop(dataset,artifacts,out)
    test=previous.read_raw_subset(source,assert_no_footprint_overlap(parts["test"]))
    with (artifacts/"PHASE7_RESEARCH_MODELS.pkl").open("rb") as handle:
        inherited=pickle.load(handle)
    thresholds={**ts,**{k:inherited["thresholds"][m] for k,m in P7_REF.items()}}
    metrics=[]
    predictions=[]
    health=[]
    risks=[]
    diagnostics_rows=[]
    for name in VARIANTS:
        rows=[r for t in parts["test"] for r in windows(test,labels,t,name)]
        values=estimate(model,rows)
        if name in P7_VARIANTS:
            inherited_windows=[r for t in parts["test"] for r in prepare_trial(test,labels,t,name)[0]]
            if [(r.group,r.tick) for r in inherited_windows]!=[(r["trial"],r["tick"]) for r in rows]:
                raise ValueError("Phase 7 and 8 do not share endpoint roster")
            prior_scores=previous.scores(inherited["model"],inherited_windows)
            values.update({k:previous.probabilities(inherited["calibrators"][m],prior_scores[m]) for k,m in P7_REF.items()})
        pick=np.array([r["primary"] for r in rows])
        y=np.array([r["label"] for r in rows])[pick]
        for method,p in values.items():
            score=p[pick]
            threshold=thresholds[method]
            metrics.append({"scope":"EXPLORATORY_REUSED_P7","variant":name,"method":method,"threshold":threshold,
                            **previous.metric(y,score,score,threshold)})
            for margin in (0.,.05,.10,.15,.20,.30):
                masked=np.where(np.abs(score-threshold)>=margin,score,np.nan)
                eligible=np.isfinite(masked)
                error=np.count_nonzero(((masked>=threshold)!=y.astype(bool))&eligible)
                risks.append({"variant":name,"method":method,"margin":margin,"coverage":float(eligible.mean()),
                              "accepted":int(eligible.sum()),"accepted_errors":int(error),
                              "accepted_risk":float(error/eligible.sum()) if eligible.any() else None,
                              "missed_fire_scored":int(((masked<threshold)&(y==1)).sum()),
                              "fire_abstain":int((~eligible&(y==1)).sum())})
            for trial in parts["test"]:
                use=np.array([r["trial"]==trial["id"] for r in rows])
                local=[r for r,k in zip(rows,use) if k]
                code=next(i for i,r in enumerate(local) if r["primary"])
                pred=p[use]
                val=pred[code]
                r=local[code]
                predictions.append({"variant":name,"method":method,"trial":trial["id"],"label":r["label"],"score":val,
                                    "decision":"UNKNOWN" if not np.isfinite(val) else "ALERT" if val>=threshold else "NO_ALERT"})
                health.append({"variant":name,"method":method,"trial":trial["id"],
                               "recovery_after_fault_end_s":recovery(local,pred,END.get(name)),
                               "trace_coverage":float(np.isfinite(pred).mean()),
                               "recent_max_observations":int(r["observations"].max()),
                               "freshest_ms":float(np.nanmin(r["age"])*1000) if np.isfinite(r["age"]).any() else None})
        if name in ("clean","burst_loss","delayed_reordered","combined"):
            for t in parts["test"]:
                r=next(r for r in rows if r["trial"]==t["id"] and r["primary"])
                diagnostics_rows.append(diagnostics(test,labels,t,name,r))
        if name=="duplicates" and any(r["retries"]<=0 for r in rows):
            raise ValueError("Duplicate fixture failed to inject retries")
        print("Evaluated",name,flush=True)
    for name,data in (("ROBUSTNESS_BENCHMARK.csv",metrics),("PHASE8_PREDICTIONS.csv",predictions),
                      ("RISK_COVERAGE.csv",risks),("RECOVERY_READOUT.csv",health),("MISSING_CAUSE.csv",diagnostics_rows)):
        pd.DataFrame(data).to_csv(out/name,index=False,lineterminator="\n")
    profile(model,test,labels,parts["test"][0],out)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("freeze","evaluate"))
    for name in ("dataset","artifacts","out"):
        p.add_argument(f"--{name}",type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    (freeze if a.action=="freeze" else evaluate)(a.dataset,a.artifacts,a.out)
