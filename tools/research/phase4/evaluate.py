"""Freeze development artefacts, then score the disjoint EN-54 campaigns once."""

import argparse
from collections import defaultdict
import csv
from datetime import datetime, timezone
import json
from pathlib import Path
import pickle
import platform
import subprocess
import time
import tracemalloc

import numpy as np
import sklearn
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score

from en54 import (CAMPAIGNS, GROUPS, SENSORS, closed_roles, deduplicate, file_hash, normalized_writer,
                  prefix_key, profile)
from hybrid_phase4 import FAULTS, HORIZONS, METHODS, SEED, decide, fit_models, inject, packets, scores, tune


ROOT = Path(__file__).resolve().parents[3]
EVALUATION_CODE = ("en54.py", "hybrid_phase4.py", "evaluate.py", "transport.py")


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2)+"\n",encoding="utf8")


def write_csv(path, rows):
    if not rows:
        raise ValueError(f"Empty result: {path.name}")
    with path.open("w",encoding="utf8",newline="") as out:
        writer = csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def freeze(args):
    manifest_path = args.out/"LOCKED_EVALUATION_MANIFEST.json"
    if manifest_path.exists():
        raise FileExistsError("Existing lock must remain unchanged")
    training = list(closed_roles(args.dataset,args.index,{"fit","validation"}))
    fit = [run for run in training if run.role=="fit"]
    validation = [run for run in training if run.role=="validation"]
    if (len(fit),len(validation)) != (19,23):
        raise ValueError("Unexpected development sizes")
    fit,fit_audit = deduplicate(fit)
    validation,val_audit = deduplicate(validation,{prefix_key(run) for run in fit})
    model = fit_models(fit)
    development, calibration, tuning = tune(model,validation)
    artifact = args.out/"EN54_FROZEN_MODELS.pkl"
    artifact.write_bytes(pickle.dumps(model,protocol=5))
    write_csv(args.out/"DEVELOPMENT_THRESHOLD_GRID.csv",development)
    write_csv(args.out/"DEVELOPMENT_PREFIX_AUDIT.csv",fit_audit+val_audit)
    write_json(args.out/"DEVELOPMENT_DATA_PROFILE.json",[profile(run) for run in training])
    lock = {
        "frozen_utc":datetime.now(timezone.utc).isoformat(),
        "checkpoint":subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),
        "source":{"doi":"10.5281/zenodo.5707399","sha256":file_hash(args.dataset),"member_index_sha256":file_hash(args.index)},
        "roles":CAMPAIGNS, "development_members":{"fit":[r.identifier for r in fit],
                                                  "calibration":[r.identifier for r in calibration],
                                                  "threshold":[r.identifier for r in tuning]},
        "evaluation_roles":["campaign_test","site_test"],
        "duplicate_policy":"SHA-256 on first 61 causal bins. Exclude development-matching and conflicting held-out prefixes from primary; first run per exact prefix by archive order; retain all nominal rows in descriptive comparisons. Less than 10 populated bins counted as insufficient rather than deduplicated.",
        "scoring_code_sha256":{name:file_hash(Path(__file__).with_name(name)) for name in EVALUATION_CODE},
        "model":{"artifact":artifact.name,"artifact_sha256":file_hash(artifact),
                 "seed":SEED,"numpy":np.__version__,"sklearn":sklearn.__version__,"python":platform.python_version(),
                 "rf":{"trees":48,"depth":4,"min_leaf":2,"class_weight":"balanced","n_jobs":1},
                 "logistic":{"C":.25,"scale":"RobustScaler","fit_median_retains_empty":True,"class_weight":"balanced"},
                 "calibration":{"type":"one-dimensional sigmoid on clean V2","C":4,"fit":"disjoint subset of Large Scale 2"},
                 "thresholds":model["thresholds"]},
        "features":{"channels":SENSORS,"groups":GROUPS,"units":"as-published native numerical scale",
                    "windows_s":HORIZONS,"preprocessing":"unit conversion from named clock column, first segment, 1 s causal bins, relative to baseline 0–19 s, feature vector clipped at +/-50",
                    "summaries":["median of relative change","latest relative change","p90-p10","endpoint slope per second","fraction above 10% absolute change"]},
        "label_definition":"Archive Type stable across experiment; Fire=1, Nuisance=0. No onset target.",
        "decision":{"primary":"hybrid_v5","policy":"minimum 2 trusted modalities; UNKNOWN when insufficient",
                    "quality_min":.5,"cost":"0.7 clean + 0.3 combined, each cost = 3 FN + FP + 0.25 UNKNOWN; ties prefer F1 then higher threshold",
                    "false_alarm_basis":"per nuisance run at acquisition+120 s"},
        "metrics":{"whole_population":"UNKNOWN has no alert; report UNKNOWN fire separately",
                   "accepted":"confusion, F1, risk = error count / accepted; AUPRC (average precision), AUROC, Brier, five fixed bins among scored rows",
                   "uncertainty":"stratified bootstrap with 600 replications per campaign/condition/method, seed 41027",
                   "risk_coverage_grid":[0,.25,.50,.65,.80,.90,1],"faults":FAULTS,"methods":METHODS},
        "transport_integration":{"policies":["original","send_once","durable_fifo","adaptive_reserved"],
                                 "conditions":["clean","interrupted","combined"],
                                 "capacity":24,"outage":[70,101],"deadline_s":120,
                                 "observable_priority":"fixed cadence markers, independent of labels and readings",
                                 "twin_scope":"separate matched trace, no mapping EN-54 voltages to firmware ADC"}
    }
    write_json(manifest_path,lock)
    print("Locked development and disjoint evaluation:",file_hash(manifest_path),flush=True)


def checked_model(args):
    lock_path = args.out/"LOCKED_EVALUATION_MANIFEST.json"
    lock = json.loads(lock_path.read_text(encoding="utf8"))
    actual = [file_hash(args.dataset),file_hash(args.index)]
    if actual != [lock["source"]["sha256"],lock["source"]["member_index_sha256"]]:
        raise ValueError("Dataset or index differs from freeze")
    for name, expected in lock["scoring_code_sha256"].items():
        if file_hash(Path(__file__).with_name(name)) != expected:
            raise ValueError(f"Evaluation code changed after freeze: {name}")
    path = args.out/lock["model"]["artifact"]
    if file_hash(path) != lock["model"]["artifact_sha256"]:
        raise ValueError("Artifact differs from freeze")
    return pickle.loads(path.read_bytes()), lock


def ratio(num, den):
    return float(num/den) if den else None


def counts(labels, alerts):
    tn = int(np.count_nonzero(~alerts & ~labels))
    fp = int(np.count_nonzero(alerts & ~labels))
    fn = int(np.count_nonzero(~alerts & labels))
    tp = int(np.count_nonzero(alerts & labels))
    return tn,fp,fn,tp


def summarize(rows, bootstrap=True):
    y = np.array([row["label"] for row in rows],dtype=bool)
    alerts = np.array([row["decision"]=="ALERT" for row in rows],dtype=bool)
    accepted = np.array([row["decision"]!="UNKNOWN" for row in rows],dtype=bool)
    probs = np.array([row["score"] for row in rows],dtype=float)
    tn,fp,fn,tp = counts(y,alerts)
    atn,afp,afn,atp = counts(y[accepted],alerts[accepted])
    yn, pr = y[accepted],probs[accepted]
    summary = {"n":len(rows),"fire":int(y.sum()),"nuisance":int((~y).sum()),
               "tn":tn,"fp":fp,"fn":fn,"tp":tp,"precision":ratio(tp,tp+fp),"recall":ratio(tp,tp+fn),
               "f1":ratio(2*tp,2*tp+fp+fn),"fpr":ratio(fp,fp+tn),"fnr":ratio(fn,fn+tp),
               "coverage":float(accepted.mean()),"abstention_rate":float((~accepted).mean()),
               "unknown_fire":int((~accepted & y).sum()),"unknown_nuisance":int((~accepted & ~y).sum()),
               "accepted_n":int(accepted.sum()),"accepted_tn":atn,"accepted_fp":afp,"accepted_fn":afn,"accepted_tp":atp,
               "accepted_precision":ratio(atp,atp+afp),"accepted_recall":ratio(atp,atp+afn),
               "accepted_f1":ratio(2*atp,2*atp+afp+afn),"selective_risk":ratio(afp+afn,int(accepted.sum())),
               "accepted_average_precision":float(average_precision_score(yn,pr)) if len(set(yn))==2 else None,
               "accepted_roc_auc":float(roc_auc_score(yn,pr)) if len(set(yn))==2 else None,
               "accepted_brier":float(brier_score_loss(yn,pr)) if len(yn) else None}
    if bootstrap:
        rng = np.random.default_rng(SEED)
        groups = [np.flatnonzero(y==label) for label in (False,True)]
        draws = np.concatenate([rng.choice(group,(600,len(group)),replace=True) for group in groups],axis=1)
        yr, ar = y[draws],alerts[draws]
        tp_boot = (yr & ar).sum(axis=1)
        fp_boot = (~yr & ar).sum(axis=1)
        fn_boot = (yr & ~ar).sum(axis=1)
        for key, values in (("f1", 2*tp_boot/np.maximum(1,2*tp_boot+fp_boot+fn_boot)),
                            ("recall",tp_boot/np.maximum(1,tp_boot+fn_boot)),
                            ("coverage",accepted[draws].mean(axis=1))):
            summary[key+"_ci_low"],summary[key+"_ci_high"] = map(float,np.quantile(values,[.025,.975]))
    return summary


def predict(model, stream, run, variant, methods=METHODS):
    estimates = scores(model,stream)
    return [{"domain":run.role,"run":run.identifier,"variant":variant,"method":method,"label":run.label,
             "decision":decide(estimate,model["thresholds"][method]),"score":estimate,"confidence":confidence}
            for method in methods for estimate,confidence in [estimates[method]]]


def grouped(rows):
    groups = defaultdict(list)
    for row in rows:
        key = tuple(row[k] for k in ("domain","variant","method"))
        groups[key].append(row)
    return [(dict(zip(("domain","variant","method"),k)),value) for k,value in sorted(groups.items())]


def additional_metrics(predictions):
    curves, calibrations = [], []
    for keys, rows in grouped(predictions):
        if keys["variant"] not in ("clean","combined"):
            continue
        for min_quality in (0,.25,.50,.65,.80,.90,1):
            kept=[r for r in rows if r["decision"]!="UNKNOWN" and r["confidence"]>=min_quality]
            errors=sum((r["decision"]=="ALERT") != bool(r["label"]) for r in kept)
            curves.append({**keys,"minimum_quality":min_quality,"coverage":len(kept)/len(rows),
                           "n":len(kept),"selective_risk":ratio(errors,len(kept))})
        for b in range(5):
            assigned = [r for r in rows if r["score"] is not None and min(4,int(r["score"]*5))==b]
            if assigned:
                calibrations.append({**keys,"bin_start":b/5,"bin_end":(b+1)/5,"n":len(assigned),
                                     "mean_score":float(np.mean([r["score"] for r in assigned])),
                                     "fire_fraction":float(np.mean([r["label"] for r in assigned]))})
    return curves,calibrations


def evaluate(args):
    from transport import evaluate_transport

    model,lock = checked_model(args)
    sentinel = args.out/"EVALUATION_STARTED.json"
    with sentinel.open("x",encoding="utf8") as handle:
        json.dump({"frozen_manifest_sha256":file_hash(args.out/"LOCKED_EVALUATION_MANIFEST.json"),
                   "started_utc":datetime.now(timezone.utc).isoformat()},handle)
    runs = list(closed_roles(args.dataset,args.index,{"fit","validation","campaign_test","site_test"}))
    if len(runs)!=98 or sum(len(r.seconds) for r in runs)!=727138:
        raise ValueError("Incomplete EN-54")
    write_json(args.out/"EN54_DATA_PROFILE.json",[profile(run) for run in runs])
    normalized_writer(args.out/"EN54_NORMALIZED.csv.gz",runs)
    development_cases = [(run,fault) for run in runs if run.role in ("fit","validation") for fault in FAULTS]
    development = [row for run,fault in development_cases
                   for row in predict(model,inject(packets(run),fault),run,fault)]
    write_csv(args.out/"DEVELOPMENT_ROBUSTNESS.csv",[{**key,**summarize(group)} for key,group in grouped(development)])
    nominal = [run for run in runs if run.role in lock["evaluation_roles"]]
    actual_counts = [sum(run.role==role for run in nominal) for role in lock["evaluation_roles"]]
    if actual_counts != [23,33]:
        raise ValueError("Unexpected evaluation sizes")
    blocked = {prefix_key(r) for r in runs if r.role in ("fit","validation")}
    primary,audit = [],[]
    for role in lock["evaluation_roles"]:
        extracted,checks = deduplicate([r for r in nominal if r.role==role],blocked)
        primary.extend(extracted)
        audit.extend(checks)
    write_csv(args.out/"EVALUATION_PREFIX_AUDIT.csv",audit)
    selected = {run.identifier for run in primary}
    samples = [(run,packets(run)) for run in nominal]
    predictions = []
    timing = []
    for run, original in samples:
        for variant in FAULTS:
            stream = inject(original,variant)
            started = time.perf_counter()
            cpu_before = time.process_time_ns()
            predictions.extend(predict(model,stream,run,variant))
            timing.append({"domain":run.role,"run":run.identifier,"variant":variant,
                           "wall_ms":(time.perf_counter()-started)*1000,"cpu_ms":(time.process_time_ns()-cpu_before)/1e6})
    tracemalloc.start()
    sample_run,sample_stream = samples[0]
    predict(model,sample_stream,sample_run,"clean")
    _,peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    write_json(args.out/"MODEL_RESOURCES.json",{"all_methods_python_tracemalloc_example_bytes":peak,
               "all_models_pickle_bytes":(args.out/lock["model"]["artifact"]).stat().st_size,
               "workload":"all methods and feature extraction per run from observation packets; CPU process time and wall milliseconds are host-dependent"})
    write_csv(args.out/"MODEL_TIMING.csv",timing)
    write_csv(args.out/"EN54_LOCKED_PREDICTIONS.csv",[{**row,"primary":row["run"] in selected} for row in predictions])
    write_csv(args.out/"EN54_NOMINAL_WITH_DUPLICATES.csv",[{**k,**summarize(v)} for k,v in grouped(predictions)])
    retained = [row for row in predictions if row["run"] in selected]
    write_csv(args.out/"ROBUSTNESS_BENCHMARK.csv",[{**k,**summarize(v)} for k,v in grouped(retained)])
    curves,calibrations = additional_metrics(retained)
    write_csv(args.out/"RISK_COVERAGE.csv",curves)
    write_csv(args.out/"CALIBRATION_BINS.csv",calibrations)
    evaluate_transport(args.out,model,[(r,s) for r,s in samples if r.identifier in selected],
                       predict,grouped,summarize,write_csv)
    print("Evaluated separately:",actual_counts,"runs,",len(predictions),"per-run decisions",flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage",choices=("freeze","evaluate"))
    parser.add_argument("--dataset",required=True,type=Path)
    parser.add_argument("--index",required=True,type=Path)
    parser.add_argument("--out",required=True,type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    (freeze if args.stage=="freeze" else evaluate)(args)
