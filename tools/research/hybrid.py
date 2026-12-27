"""Grouped exploratory NIST benchmark. G5 is excluded from all development."""

import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import pickle
import re
import time
from zipfile import ZipFile

import numpy as np
from sklearn.ensemble import ExtraTreesClassifier, HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, auc, brier_score_loss, confusion_matrix, f1_score,
                             precision_recall_curve, precision_score, recall_score, roc_auc_score)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

SEED = 2203
ROOM_SHA = "a36111dc32fa3915c9ac5274ed9df38e964b65832230086294eb52131142666f"
COLUMNS = ("T probe (deg C)", "Rel Hum (%)", "CO (ppm vol)", "CO2 (vol %)")
FIRE = {"FFoam", "SFoam"}
NUISANCE = {"BHB", "FryHB", "SF", "Toast"}
VARIANTS = ("clean", "burst_loss", "duplicate", "delay_reorder", "clock_skew", "sensor_fault", "combined")
ADVISORY = ("proxy_rule", "logistic", "random_forest", "extra_trees", "hist_gradient",
            "hybrid_simple", "hybrid_temporal", "hybrid_reliability", "hybrid_full")


def load(path):
    if hashlib.sha256(path.read_bytes()).hexdigest() != ROOM_SHA:
        raise ValueError("The local snapshot must match the published NIST room archive hash")
    runs = []
    raw_hashes = set()
    with ZipFile(path) as archive:
        for filename in sorted(archive.namelist()):
            name = Path(filename).stem
            m = re.fullmatch(r"([A-Za-z]+)G([1-4])T([1-3])", name)
            if not m or not filename.endswith(".tsv"):
                continue
            condition, group, trial = m.groups()
            raw = archive.read(filename)
            digest = hashlib.sha256(raw).hexdigest()
            if digest in raw_hashes or condition not in FIRE | NUISANCE:
                raise ValueError("Duplicate or unknown experiment")
            raw_hashes.add(digest)
            lines = raw.decode("latin1").splitlines()
            start = next(i for i, line in enumerate(lines[:3]) if line.startswith("Counter (s)\t"))
            data = []
            for item in csv.DictReader(io.StringIO("\n".join(lines[start:])), delimiter="\t"):
                row = {key.strip(): val for key,val in item.items() if key is not None}
                try:
                    second = int(row["Counter (s)"])
                except ValueError:
                    continue
                if not 0 <= second <= 120:
                    continue
                values = []
                for name_in_source in COLUMNS:
                    try:
                        v = float(row[name_in_source])
                    except (TypeError, ValueError):
                        v = np.nan
                    values.append(v if np.isfinite(v) else np.nan)
                data.append((second, tuple(values)))
            if len({t for t, _ in data}) != len(data) or len(data) < 115:
                raise ValueError("Invalid sampling grid")
            runs.append((name, int(group), int(condition in FIRE), data))
    if len(runs) != 72 or len({r[0] for r in runs}) != len(runs):
        raise ValueError("Expected 72 unique G1–G4 runs")
    return runs


def stream(samples, variant):
    """A record is (identity, source_second, arrival_second, values)."""
    events = []
    for second, values in samples:
        if variant in ("burst_loss", "combined") and 76 <= second < 111:
            continue
        source = second + 26 if variant == "clock_skew" and second >= 75 else second
        arrival = second + (18 if variant in ("delay_reorder", "combined") and 86 <= second <= 112 and second % 3 == 0 else 0)
        if variant in ("sensor_fault", "combined") and second >= 74:
            values = (values[0], np.nan, 0.0, values[3])
        events.append((second, source, arrival, values))
        if variant in ("duplicate", "combined") and 75 <= second < 110:
            events.append((second, source, arrival + 4, values))
    return sorted(events, key=lambda x: x[2])


def window(events, deadline, gated=False):
    """Use only arrivals by the decision time. Lateness is simulated, not repaired with future data."""
    rows = []
    seen = set()
    clock_errors = 0
    for seq, source, arrival, values in events:
        if arrival > deadline:
            break
        implausible = source > arrival + 5 or arrival - source > 15
        clock_errors += implausible
        if gated and (seq in seen or implausible):
            continue
        seen.add(seq)
        if source <= deadline:
            rows.append((source, values))
    rows.sort(key=lambda r: r[0])
    latest = max((r[0] for r in rows), default=-999)
    recent = [r for r in rows if r[0] >= max(0, deadline - 45)]
    quality = len({r[0] for r in recent}) / min(46, deadline + 1)
    quality *= min(1.0, np.isfinite(np.array([r[1] for r in recent], dtype=float)).mean() / .90) if recent else 0
    if deadline - latest > 7:
        quality = 0
    if clock_errors:
        quality *= .75
    return rows, float(quality)


def features(rows, deadline, temporal):
    if not rows:
        return [np.nan] * (28 if temporal else 8)
    times = np.array([t for t, _ in rows])
    data = np.array([v for _, v in rows], dtype=float)
    result = []
    for column in data.T:
        valid = np.isfinite(column)
        early = column[valid & (times <= 20)]
        late = column[valid & (times >= max(0, deadline - 45))]
        both = column[valid]
        if not late.size:
            result.extend([np.nan] * (7 if temporal else 2))
            continue
        baseline = np.median(early) if early.size else np.nan
        result.extend([float(late[-1]), float(np.median(late)-baseline)])
        if temporal:
            t = times[valid]
            slope = (np.polyfit(t, both, 1)[0] if len(np.unique(t)) > 1 else np.nan)
            lo, hi = np.percentile(late, [10, 90])
            threshold = baseline + (np.std(early) if early.size else np.nan)
            result.extend([float(np.mean(late)), float(np.std(late)), float(slope), float(hi-lo),
                           float(np.mean(late > threshold)) if np.isfinite(threshold) else np.nan])
    return result


def models():
    return {
        "logistic": make_pipeline(SimpleImputer(), StandardScaler(), LogisticRegression(
            C=1., class_weight="balanced", random_state=SEED)),
        "random_forest": make_pipeline(SimpleImputer(), RandomForestClassifier(
            n_estimators=64, min_samples_leaf=3, n_jobs=1, class_weight="balanced", random_state=SEED)),
        "extra_trees": make_pipeline(SimpleImputer(), ExtraTreesClassifier(
            n_estimators=64, min_samples_leaf=3, n_jobs=1, class_weight="balanced", random_state=SEED)),
        "hist_gradient": make_pipeline(SimpleImputer(), HistGradientBoostingClassifier(
            max_iter=40, max_leaf_nodes=7, min_samples_leaf=6, random_state=SEED)),
    }


def grid_threshold(y, probability):
    return float(max(np.arange(.15,.86,.05), key=lambda x: (f1_score(y, probability >= x, zero_division=0), x)))


def matrix(runs, horizon, variant):
    raw = [window(stream(run[3], variant), horizon) for run in runs]
    gated = [window(stream(run[3], variant), horizon, gated=True) for run in runs]
    return (np.array([features(a,horizon,False) for a,_ in raw]),
            np.array([features(a,horizon,True) for a,_ in raw]),
            np.array([features(a,horizon,True) for a,_ in gated]), np.array([q for _,q in gated]))


def score_row(run, fold, horizon, variant, name, score, decision, abstain=False):
    return {"run":run[0], "group":fold, "window_s":horizon, "variant":variant, "method":name,
            "label":run[2], "score":float(score), "alert":int(decision), "abstained":int(abstain)}


def fit_and_score(runs):
    rows, timings, manifest, artifacts = [], [], [], {}
    group = np.array([r[1] for r in runs]); y = np.array([r[2] for r in runs])
    for horizon in (30, 60, 120):
        clean = matrix(runs,horizon,"clean")
        evaluation = {variant:matrix(runs,horizon,variant) for variant in VARIANTS if variant != "clean"} if horizon == 120 else {}
        evaluation["clean"] = clean
        for held in (1,2,3,4):
            val_group = held % 4 + 1
            test, validation = group==held, group==val_group
            train = ~(test | validation)
            assert not (set(group[train]) & set(group[test]))
            manifest.append({"window_s":horizon,"train_groups":sorted(set(group[train].tolist())),
                             "validation_group":val_group,"evaluation_group":held})
            simple, temporal, _, _ = clean
            proxy_features = [1, 5]
            limits = np.maximum(np.nanpercentile(simple[train & (y==0)][:,proxy_features], 95, axis=0), [.1, 1.])

            def proxy(x):
                return np.nan_to_num(x[:,proxy_features] / limits, nan=0).max(axis=1)

            learned, cutoffs = models(), {}
            for name, model in learned.items():
                model.fit(temporal[train],y[train])
                cutoffs[name] = grid_threshold(y[validation],model.predict_proba(temporal[validation])[:,1])
            plain = models()["logistic"].fit(simple[train],y[train])
            plain_cut = grid_threshold(y[validation],plain.predict_proba(simple[validation])[:,1])
            lr = learned["logistic"]
            limit = cutoffs["logistic"]
            if horizon == 120:
                artifacts[held] = {"models":learned,"simple":plain,"thresholds":cutoffs,
                                   "simple_threshold":plain_cut,"proxy_limits":limits}
                for name, model in learned.items():
                    inference_input = temporal[test]
                    timings.append(inference_measurement(model, inference_input, name, held))
            for variant, (s,t,g,quality) in evaluation.items():
                rule = proxy(s[test])
                decisions = {"proxy_rule":(rule,1.)}
                for name, model in learned.items():
                    decisions[name] = (model.predict_proba(t[test])[:,1],cutoffs[name])
                p = plain.predict_proba(s[test])[:,1]
                q = lr.predict_proba(t[test])[:,1]
                r = lr.predict_proba(g[test])[:,1]
                reliability = quality[test]
                gated_rule = proxy(np.array([features(window(stream(run[3],variant),horizon,True)[0],horizon,False)
                                             for run, keep in zip(runs,test) if keep]))
                decisions["hybrid_simple"] = (np.maximum(rule,p/plain_cut),1.)
                decisions["hybrid_temporal"] = (np.maximum(rule,q/limit),1.)
                decisions["hybrid_reliability"] = (np.maximum(gated_rule,q/limit*reliability),1.)
                decisions["hybrid_full"] = (np.maximum(gated_rule,r/limit*reliability),1.)
                for name, (scores, cutoff) in decisions.items():
                    for run, score, confidence in zip((r0 for r0,use in zip(runs,test) if use),scores,reliability):
                        abstain = name in {"hybrid_reliability","hybrid_full"} and confidence < .70
                        rows.append(score_row(run,held,horizon,variant,name,score,score>=cutoff and not abstain,abstain))
    return rows, timings, manifest, artifacts


def inference_measurement(model, x, name, fold):
    import tracemalloc
    samples=[]
    tracemalloc.start()
    cpu=time.process_time()
    for v in list(x) * 2:
        start=time.perf_counter()
        model.predict_proba(v.reshape(1,-1))
        samples.append((time.perf_counter()-start)*1000)
    elapsed=time.process_time()-cpu
    _, peak=tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return {"method":name,"fold":fold,"observations":len(samples),"cpu_ms_per_row":elapsed*1000/len(samples),
            "p50_ms":float(np.percentile(samples,50)),"p95_ms":float(np.percentile(samples,95)),
            "p99_ms":float(np.percentile(samples,99)),"python_traced_peak_bytes":peak,
            "pickle_bytes":len(pickle.dumps(model, protocol=5))}


def metrics(rows):
    summaries=[]
    for key in sorted({(r["window_s"],r["variant"],r["method"]) for r in rows}):
        horizon,variant,method=key
        chosen=[r for r in rows if (r["window_s"],r["variant"],r["method"])==key]
        y=np.array([r["label"] for r in chosen]); p=np.array([r["alert"] for r in chosen])
        s=np.array([r["score"] for r in chosen])
        tn,fp,fn,tp=map(int,confusion_matrix(y,p,labels=[0,1]).ravel())
        precision,recall,_=precision_recall_curve(y,s)
        per_group=[f1_score([r["label"] for r in chosen if r["group"]==g],
                           [r["alert"] for r in chosen if r["group"]==g],zero_division=0) for g in (1,2,3,4)]
        result={"window_s":horizon,"variant":variant,"method":method,"runs":len(y),
                "accuracy":accuracy_score(y,p),"precision":precision_score(y,p,zero_division=0),
                "recall":recall_score(y,p),"f1":f1_score(y,p,zero_division=0),
                "f1_group_min":min(per_group),"f1_group_max":max(per_group),
                "pr_auc":auc(recall,precision),"roc_auc":roc_auc_score(y,s),
                "false_positive_rate":fp/(fp+tn),"false_negative_rate":fn/(fn+tp),
                "tn":tn,"fp":fp,"fn":fn,"tp":tp,"coverage":1-sum(r["abstained"] for r in chosen)/len(y),
                "brier":brier_score_loss(y,s) if method in ("logistic","random_forest","extra_trees","hist_gradient") else None}
        summaries.append(result)
    return summaries


def csv_out(path, values):
    with path.open("w",encoding="utf-8",newline="") as handle:
        writer=csv.DictWriter(handle,fieldnames=list(values[0]))
        writer.writeheader()
        writer.writerows(values)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--room",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    runs=load(args.room)
    rows,timings,splits,artifacts=fit_and_score(runs)
    csv_out(args.out/"MODEL_BENCHMARK.csv",metrics(rows))
    csv_out(args.out/"CPU_RAM_LATENCY.csv",timings)
    csv_out(args.out/"RUN_PREDICTIONS.csv",rows)
    (args.out/"TRAINING_CONFIG.json").write_text(json.dumps(
        {"seed":SEED,"room_sha256":ROOM_SHA,"g5":"excluded","splits":splits,"variants":VARIANTS},
        indent=2)+"\n",encoding="utf-8")
    with (args.out/"EXPLORATORY_MODELS.pkl").open("wb") as handle:
        pickle.dump(artifacts,handle,protocol=5)
    print(f"Evaluated {len(runs)} unique runs and {len(rows)} predictions; G5 excluded.")


if __name__ == "__main__":
    main()
