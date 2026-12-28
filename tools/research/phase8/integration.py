"""Bridge the inherited finite-outbox simulator and the Phase 8 advisory."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import pickle
import sys

import numpy as np
import pandas as pd

from robust import estimate, plan, windows, previous, load, runs, assert_no_footprint_overlap, dump, file_digest

HERE=Path(__file__).resolve()
sys.path.insert(0,str(HERE.parents[1]/"phase5"))
from queue_phase5 import Event, simulate

POLICIES=("send_once","durable_fifo")
SCENARIOS={"clean":None,"interruption_25s":(80,105),"interruption_60s":(80,140)}
CAPACITY=24


def fleet_workload(raw,trial):
    _,_,ref,clock,v=plan(trial,raw)
    reference_index=int(np.flatnonzero(clock==ref)[0])
    events=[Event(i,i*10,False) for i,values in enumerate(v) if np.isfinite(values).any()]
    return events,reference_index


def link(raw,trial,scenario,policy):
    events,ref=fleet_workload(raw,trial)
    rel=SCENARIOS[scenario]
    outage=tuple(ref*10+t for t in rel) if rel else (0,0)
    delivered,report=simulate(events,policy,CAPACITY,outage=outage,lost_ack=scenario!="clean",latency=scenario!="clean")
    arrival={ix:int(np.ceil(t/10)) for ix,(_,t) in delivered.items()}
    endpoint=ref*10+120
    offered=sum(e.tick<=endpoint for e in events)
    by_deadline=sum(t<=endpoint for _,t in delivered.values())
    useful=[endpoint-e.tick for e,t in delivered.values() if t<=endpoint and 0<=endpoint-e.tick<=40]
    return arrival,report,{"offered_by_deadline":offered,"committed_by_deadline":by_deadline,
                           "useful_fresh_fleet_frames":len(useful),"freshest_frame_age_s":min(useful,default=None)}


def evaluate(dataset,benchmark_dir,out):
    out.mkdir(parents=True,exist_ok=True)
    locked=json.loads((benchmark_dir/"MODEL_LOCK.json").read_text(encoding="utf-8"))
    path=benchmark_dir/"PHASE8_MODELS.pkl"
    if locked["model_sha256"]!=file_digest(path):
        raise ValueError("Frozen model changed")
    with path.open("rb") as handle:
        fit=pickle.load(handle)
    labels=load(dataset,"curated",labels_only=True)
    all_trials=runs(labels)
    trial_list=[x for x in all_trials if x["id"] in previous.SPLIT["test"]]
    source=previous.verify_source(dataset)
    raw=previous.read_raw_subset(source,assert_no_footprint_overlap(trial_list))
    metrics=[]
    details=[]
    for scenario in SCENARIOS:
        for policy in POLICIES:
            results=[]
            for trial in trial_list:
                arrivals,report,deadline=link(raw,trial,scenario,policy)
                recs=windows(raw,labels,trial,"clean",delivery=arrivals)
                primary=next(i for i,r in enumerate(recs) if r["primary"])
                for name,probs in estimate(fit["model"],recs).items():
                    threshold=fit["thresholds"][name]
                    p=probs[primary]
                    fire=trial["condition"]=="fire"
                    eligible=[r["tick"] for i,r in enumerate(recs[1:],1) if r["tick"]>=10
                              and r["label"]==recs[i-1]["label"]==int(fire) and recs[i-1]["tick"]>=0
                              and r["tick"]-recs[i-1]["tick"]==10 and (probs[i-1:i+1]>=threshold).all()]
                    results.append({"trial":trial["id"],"method":name,"condition":trial["condition"],"p":p,
                                    "decision":"UNKNOWN" if not np.isfinite(p) else "ALERT" if p>=threshold else "NO_ALERT",
                                    "trace_coverage":float(np.isfinite(probs).mean()),"first_two_alerts_reference_s":min(eligible,default=None),
                                    **deadline,**{k:report[k] for k in ("committed","ack","duplicates_blocked","duplicate_commits",
                                                                     "late_or_out_of_order","peak_slots","recovery_ticks","total_lost")}})
            details.extend({"scenario":scenario,"policy":policy,**r} for r in results)
            for method in fit["thresholds"]:
                subset=[r for r in results if r["method"]==method]
                p=np.asarray([r["p"] for r in subset])
                threshold=fit["thresholds"][method]
                y=[r["condition"]=="fire" for r in subset]
                delays=[r["first_two_alerts_reference_s"] for r in subset if r["condition"]=="fire" and r["first_two_alerts_reference_s"] is not None]
                ages=[r["freshest_frame_age_s"] for r in subset if r["freshest_frame_age_s"] is not None]
                summable=("offered_by_deadline","committed_by_deadline","useful_fresh_fleet_frames","committed","ack",
                          "duplicates_blocked","duplicate_commits","late_or_out_of_order","total_lost")
                metrics.append({"scenario":scenario,"policy":policy,"method":method,
                                **{k:sum(r[k] for r in subset) for k in summable},
                                "trace_coverage_mean":float(np.mean([r["trace_coverage"] for r in subset])),
                                "primary_freshest_frame_median_s":float(np.median(ages)) if ages else None,
                                "fire_confirmed_by_trace":len(delays),
                                "median_confirmed_annotation_latency_s":float(np.median(delays)) if delays else None,
                                "nuisance_confirmed_trace":sum(r["condition"]=="nuisance" and r["first_two_alerts_reference_s"] is not None for r in subset),
                                **previous.metric(y,p,p,threshold)})
    pd.DataFrame(metrics).to_csv(out/"TRANSPORT_AI_EXPERIMENT.csv",index=False,lineterminator="\n")
    pd.DataFrame(details).to_csv(out/"TRANSPORT_TRIAL_DETAILS.csv",index=False,lineterminator="\n")
    print(f"{len(metrics)} transport/AI aggregate rows")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("dataset","benchmark","out"):
        p.add_argument(f"--{k}",type=Path,required=True)
    a=p.parse_args()
    evaluate(a.dataset,a.benchmark,a.out)
