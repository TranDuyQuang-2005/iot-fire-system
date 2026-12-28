"""Freeze a source-only model and score a sealed cross-source pilot."""

import argparse
from collections import defaultdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import pickle
import subprocess

import numpy as np
from sklearn.metrics import precision_recall_curve, auc

from cross_domain import (CONDITIONS, DEADLINE, FR_CONDITIONS, ROOT, SEED, THERMAL, choose, development,
                          fault, fit, independent, predictions, sha)

from evaluate_legacy import legacy


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def code_digest(path):
    return hashlib.sha256(path.read_text(encoding="utf8").encode("utf8")).hexdigest()


def locked_code():
    local=("evaluate.py","evaluate_legacy.py","cross_domain.py","queue_phase5.py")
    return {name:Path(__file__).with_name(name) for name in local} | {
        "prior_metrics":ROOT/"tools/research/phase4/evaluate.py",
        "prior_nist_loader":ROOT/"tools/research/hybrid.py",
    }


def cached_sha(directory):
    return {name:{"sha256":sha(directory/(name+".xls")),"condition":condition,"label":label,
                  "source":f"https://www.nist.gov/document/{name}xls"}
            for name,(condition,label) in FR_CONDITIONS.items()}


def freeze(args):
    if (args.out/"INDEPENDENT_TEST_MANIFEST.json").exists():
        raise FileExistsError("Freeze is immutable")
    runs=development(args.nist)
    partitions={name:[r for r in runs if r.group in groups]
                for name,groups in (("train",(1,2)),("calibration",(3,)),("validation",(4,)))}
    model=fit(partitions["train"])
    grid=choose(model,partitions["calibration"],partitions["validation"])
    legacy.write_csv(args.out/"MODEL_SELECTION_GRID.csv",grid)
    validation=[p for r in partitions["validation"] for condition in CONDITIONS
                for p in predictions(model,r,condition,fault(r.packets,condition))]
    legacy.write_csv(args.out/"DEVELOPMENT_PREDICTIONS.csv",validation)
    write_metrics(args.out/"DEVELOPMENT_BENCHMARK.csv",validation)
    artifact=args.out/"FROZEN_THERMAL_MODELS.pkl"
    artifact.write_bytes(pickle.dumps(model,protocol=5))
    manifest={"version":"P5-TN1947-to-FR4019-1","frozen_utc":timestamp(),
              "source_commit":subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),
              "source":{"name":"NIST TN1947 Room","doi":"10.18434/T4530X","raw_sha256":sha(args.nist),
                        "groups":{k:[r.run for r in v] for k,v in partitions.items()},"excluded":"G5 locked previously"},
              "target":{"name":"FR4019, manufactured-home experiments","dataset_reference":"https://www.nist.gov/el/nist-report-test-fr-4019",
                        "license":"NIST government research data, source attribution",
                        "outcome":"controlled incipient experimental condition (1) or nuisance (0), not time of ignition",
                        "cohort":cached_sha(args.external),"excluded":["mhn06","mhn22","mhn40","mhn41"],
                        "scope":"eight exploratory runs from a new source/campaign for scoring; one target site"},
              "model":{"artifact":artifact.name,"sha256":sha(artifact),"choices":model["choices"],"seed":SEED,
                       "features":THERMAL,"feature_protocol":"within-run 0-19s median reference; 35s causal trailing summary of normalized level, variance, slope and persistence; nominal temperature and relative humidity only",
                       "reliability":"range, count, freshness and fixed-signal check; fallback one channel with confidence penalty; UNKNOWN when no usable signal or confidence below selected floor",
                       "selection":"three preregistered candidates; min validation cost 3 FN + FP + 0.5 UNKNOWN; clean weight 0.50, four faults 0.125 each; tie FN/FP/UNKNOWN then fixed simplicity order and threshold",
                       "baselines":"matched Thermal Proxy, RF and V5 topology refit on NIST G1-G2; original EN-54 weights incompatible"},
              "code_sha256_normalized_lf":{name:code_digest(path) for name,path in locked_code().items()},
              "scoring":{"deadline_s":DEADLINE,"faults":CONDITIONS,
                         "origin":{"TN1947":"published counter zero","FR4019":"published workbook test clock zero"},
                         "metrics":"whole and accepted confusion and coverage, selective risk, AP and trapezoid PR-AUC separate, ROC-AUC, Brier, bins, stratified paired run bootstrap, seed 50127",
                         "transport":"matched cohort; source, send-once, FIFO, bounded reservation, at 120 s; capacities 12/24 and outage [72,103) or [72,115); equal budgets; missing RH combined stress"}
    }
    legacy.write_json(args.out/"INDEPENDENT_TEST_MANIFEST.json",manifest)
    print("Freeze:",sha(args.out/"INDEPENDENT_TEST_MANIFEST.json"))


def measure(rows):
    result=legacy.summarize(rows,bootstrap=False)
    accepted=[r for r in rows if r["score"] is not None and r["decision"]!="UNKNOWN"]
    if len({r["label"] for r in accepted})==2:
        precision,recall,_=precision_recall_curve([r["label"] for r in accepted],[r["score"] for r in accepted])
        result["accepted_trapezoid_pr_auc"]=float(auc(recall,precision))
    else:
        result["accepted_trapezoid_pr_auc"]=None
    return result


def vector(pairs, n=1800):
    keys=sorted(pairs)
    y=np.array([pairs[key][0]["label"] for key in keys],dtype=bool)
    classes=[np.flatnonzero(y==label) for label in (False,True)]
    rng=np.random.default_rng(SEED)
    draws=np.concatenate([rng.choice(group,(n,len(group)),replace=True) for group in classes if len(group)],axis=1)
    return keys,y,draws


def bootstrap(pairs,index):
    keys,y,draws=index
    pred=np.array([pairs[key]["decision"]=="ALERT" for key in keys])
    known=np.array([pairs[key]["decision"]!="UNKNOWN" for key in keys])
    y,p=y[draws],pred[draws]
    tp=np.sum(y&p,axis=1);fp=np.sum(~y&p,axis=1);fn=np.sum(y&~p,axis=1)
    return np.stack((2*tp/np.maximum(1,2*tp+fp+fn),tp/np.maximum(1,tp+fn),known[draws].mean(axis=1)),axis=1)


def write_metrics(path, records, delta_path=None):
    sets=defaultdict(dict)
    for entry in records:
        key=(entry["domain"],entry["variant"])
        sets[key].setdefault(entry["run"],[]).append(entry)
    summary,deltas=[],[]
    for (domain,variant),pairs in sorted(sets.items()):
        index=vector(pairs)
        methods={r["method"] for stack in pairs.values() for r in stack}
        if any(len(stack)!=len(methods) or len({r["label"] for r in stack})!=1 for stack in pairs.values()):
            raise ValueError("Methods must share exactly the same labelled runs")
        by_method={m:{k:next(r for r in p if r["method"]==m) for k,p in pairs.items()} for m in sorted(methods)}
        boots={m:bootstrap(rows,index) for m,rows in by_method.items()}
        for name,group in by_method.items():
            result=measure(list(group.values()))
            intervals=np.quantile(boots[name],[.025,.975],axis=0)
            for i,metric in enumerate(("f1","recall","coverage")):
                result[metric+"_ci_low"],result[metric+"_ci_high"]=map(float,intervals[:,i])
            summary.append({"domain":domain,"variant":variant,"method":name,**result})
        if "phase5_selected" in boots:
            chosen=summary[-len(methods):]
            reference=next(r for r in chosen if r["method"]=="phase5_selected")
            for name,dist in boots.items():
                if name=="phase5_selected":
                    continue
                other=next(r for r in chosen if r["method"]==name)
                low,high=np.quantile(boots["phase5_selected"]-dist,[.025,.975],axis=0)
                deltas.append({"domain":domain,"variant":variant,"method":"phase5_selected","against":name,
                               "f1_delta":(reference["f1"] or 0)-(other["f1"] or 0),
                               "f1_paired_ci_low":float(low[0]),"f1_paired_ci_high":float(high[0]),
                               "recall_paired_ci_low":float(low[1]),"recall_paired_ci_high":float(high[1]),
                               "coverage_paired_ci_low":float(low[2]),"coverage_paired_ci_high":float(high[2])})
    legacy.write_csv(path,summary)
    if delta_path:
        legacy.write_csv(delta_path,deltas)


def diagnostics(out, rows):
    risk,bins=[],[]
    for keys, group in legacy.grouped(rows):
        for floor in (0,.25,.40,.50,.60,.75,.90):
            eligible=[r for r in group if r["decision"]!="UNKNOWN" and r["confidence"]>=floor]
            errors=sum((r["decision"]=="ALERT")!=bool(r["label"]) for r in eligible)
            risk.append({**keys,"floor":floor,"accepted":len(eligible),"coverage":len(eligible)/len(group),
                         "selective_risk":errors/len(eligible) if eligible else None})
        for b in range(5):
            scored=[r for r in group if r["decision"]!="UNKNOWN" and min(4,int(r["score"]*5))==b]
            if scored:
                bins.append({**keys,"begin":b/5,"end":(b+1)/5,"n":len(scored),
                             "mean_score":float(np.mean([r["score"] for r in scored])),
                             "fire_fraction":float(np.mean([r["label"] for r in scored]))})
    legacy.write_csv(out/"RISK_COVERAGE.csv",risk)
    legacy.write_csv(out/"CALIBRATION.csv",bins)


def score(args):
    from queue_phase5 import integrated

    lock_path=args.out/"INDEPENDENT_TEST_MANIFEST.json"
    lock=json.loads(lock_path.read_text(encoding="utf8"))
    if cached_sha(args.external)!=lock["target"]["cohort"] or sha(args.nist)!=lock["source"]["raw_sha256"]:
        raise ValueError("Source or target fingerprints changed")
    if {name:code_digest(path) for name,path in locked_code().items()}!=lock["code_sha256_normalized_lf"]:
        raise ValueError("Locked scoring code changed")
    artifact=args.out/lock["model"]["artifact"]
    if sha(artifact)!=lock["model"]["sha256"]:
        raise ValueError("Locked model differed from manifest")
    with (args.out/"TARGET_OPENED.json").open("x",encoding="utf8") as log:
        json.dump({"opened_utc":timestamp(),"manifest_sha256":sha(lock_path)},log)
    model=pickle.loads(artifact.read_bytes())
    trials=independent(args.external)
    rows=[p for trial in trials for condition in CONDITIONS
          for p in predictions(model,trial,condition,fault(trial.packets,condition))]
    legacy.write_csv(args.out/"TARGET_PREDICTIONS.csv",rows)
    write_metrics(args.out/"CROSS_DOMAIN_BENCHMARK.csv",rows,args.out/"PAIRED_BOOTSTRAP.csv")
    diagnostics(args.out, rows)
    sample_rows=[{"run":r.run,"condition":r.condition,"label":r.label,"source_s":p.source_s,
                  "temperature_c":p.readings[0],"rh_percent":p.readings[1]} for r in trials for p in r.packets]
    legacy.write_csv(args.out/"FR4019_THERMAL_EXTRACT.csv",sample_rows)
    run_table,transport=integrated(model,trials)
    legacy.write_csv(args.out/"INTEGRATED_RUNS.csv",run_table)
    legacy.write_csv(args.out/"INTEGRATED_PREDICTIONS.csv",transport)
    write_metrics(args.out/"INTEGRATED_METRICS.csv",transport,args.out/"INTEGRATED_PAIRED_BOOTSTRAP.csv")
    print(f"Evaluated {len(trials)} fixed target runs, {len(rows)} fault-model decisions and {len(transport)} transport-model decisions")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage",choices=("freeze","score"))
    parser.add_argument("--nist",type=Path,required=True)
    parser.add_argument("--external",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    a=parser.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    (freeze if a.stage=="freeze" else score)(a)
