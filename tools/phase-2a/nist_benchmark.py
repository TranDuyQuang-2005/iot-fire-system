"""Classify published NIST experiment conditions offline, with a held-out setup group."""

import argparse
from collections import Counter
import csv
import hashlib
import io
import json
from pathlib import Path
import re
from statistics import median
from time import perf_counter_ns, process_time_ns
import tracemalloc
from zipfile import ZipFile

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (auc, average_precision_score, confusion_matrix, f1_score,
                             precision_recall_curve, precision_score, recall_score)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from data import common, number, sha, write_clean


ROOM_HASH = "a36111dc32fa3915c9ac5274ed9df38e964b65832230086294eb52131142666f"
SUMMARY_HASH = "7b5a958d4101cea4d73e0d22c9329c372d1f22d71e64e5c23bd304f1d61384d0"
WINDOW_SECONDS = 120
LABEL = {"FFoam": 1, "SFoam": 1, "BHB": 0, "FryHB": 0, "SF": 0, "Toast": 0}
FIELDS = ("T probe (deg C)", "Rel Hum (%)", "CO (ppm vol)", "CO2 (vol %)")
SPLIT = {1: "train", 2: "train", 3: "train", 4: "validation", 5: "test"}
FILE = re.compile(r"([A-Za-z]+)G([1-5])T([1-3])\.tsv")


def observations(payload):
    lines = payload.decode("latin1").splitlines()
    header = next(i for i, line in enumerate(lines[:3]) if line.startswith("Counter (s)\t"))
    for raw in csv.DictReader(io.StringIO("\n".join(lines[header:])), delimiter="\t"):
        row = {key.strip(): value for key, value in raw.items() if key is not None}
        counter = number(row.get("Counter (s)"))
        if counter is not None and 0 <= counter <= WINDOW_SECONDS:
            yield int(counter), [number(row.get(field)) for field in FIELDS]


def load_room(path):
    runs = []
    records = []
    seen = set()
    with ZipFile(path) as archive:
        for member in sorted(archive.namelist()):
            name = Path(member).name
            if not name.endswith(".tsv"):
                continue
            condition, setup, trial = FILE.fullmatch(name).groups()
            setup, trial = int(setup), int(trial)
            payload = archive.read(member)
            checksum = hashlib.sha256(payload).hexdigest()
            if checksum in seen:
                raise ValueError("Duplicate raw experiment would compromise the split.")
            seen.add(checksum)
            run_id = Path(name).stem
            points = list(observations(payload))
            times = [counter for counter, _ in points]
            if (len(times) < 115 or times != sorted(set(times)) or
                    times[0] > 5 or times[-1] < WINDOW_SECONDS - 5):
                raise ValueError(f"Insufficient or unordered sample grid for {run_id}")
            runs.append((run_id, condition, setup, trial, checksum, points))
            for counter, values in points:
                row = common("PUBLIC_REAL", "nist-tn1947-room", f"nist-room-G{setup}",
                             f"{run_id}:{counter}", "UNLABELED")
                humidity = values[1] if values[1] is not None and 0 <= values[1] <= 100 else None
                row.update(clock="SOURCE_LOCAL_UNSPECIFIED_ZONE", scenario_id=run_id,
                           temperature=values[0], humidity=humidity,
                           features={"counter_s": counter, "co_ppm_reference": values[2],
                                     "co2_pct_reference": values[3]})
                records.append(row)
    expected = {(kind, setup, trial) for kind in LABEL for setup in SPLIT for trial in range(1, 4)}
    if len(runs) != len(expected) or {(r[1], r[2], r[3]) for r in runs} != expected:
        raise ValueError("Unexpected coverage of NIST conditions or setup groups.")
    return runs, records


def features(points):
    values = np.array([values for _, values in points], dtype=float)
    baseline = values[[counter <= 20 for counter, _ in points]]
    change, variability = [], []
    for column, initial in zip(values.T, baseline.T):
        column = column[np.isfinite(column)]
        initial = initial[np.isfinite(initial)]
        low, high = np.percentile(column, [10, 90]) if column.size else (np.nan, np.nan)
        change.append(high - np.median(initial) if initial.size else np.nan)
        variability.append(high - low)
    return change + variability


def threshold(labels, scores):
    return max(np.linspace(.05, .95, 19), key=lambda value: (f1_score(labels, scores >= value), value))


def measure(score, features_test):
    samples = []
    tracemalloc.start()
    cpu_started = process_time_ns()
    for _ in range(8):
        for row in features_test:
            started = perf_counter_ns()
            score(row.reshape(1, -1))
            samples.append((perf_counter_ns() - started) / 1e6)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return {"inferences": len(samples), "latency_p50_ms": median(samples),
            "latency_p95_ms": float(np.percentile(samples, 95)),
            "cpu_ms_per_inference": (process_time_ns() - cpu_started) / 1e6 / len(samples),
            "python_traced_peak_bytes": peak}


def evaluate(labels, scores, decision):
    tn, fp, fn, tp = confusion_matrix(labels, decision, labels=[0, 1]).ravel()
    precision, recall, _ = precision_recall_curve(labels, scores)
    return {"precision": precision_score(labels, decision, zero_division=0),
            "recall": recall_score(labels, decision, zero_division=0),
            "f1": f1_score(labels, decision, zero_division=0),
            "pr_auc": float(auc(recall, precision)),
            "average_precision": average_precision_score(labels, scores),
            "false_alarm_rate_per_nuisance_run": float(fp / (tn + fp)),
            "confusion": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)}}


def experiment(runs, out):
    columns = np.array([features(run[-1]) for run in runs])
    labels = np.array([LABEL[run[1]] for run in runs])
    partitions = np.array([SPLIT[run[2]] for run in runs])
    train, validation, test = (partitions == name for name in ("train", "validation", "test"))
    test_x, test_y = columns[test], labels[test]
    # External comparator uses ambient temperature and CO changes. It does not use
    # the NIST alarm channels, scenario identity, or the An Tam actuator engine.
    rule_features = [0, 2]
    normal = columns[train & (labels == 0)][:, rule_features]
    bounds = [np.percentile(column[np.isfinite(column)], 95) if np.isfinite(column).any() else 0
              for column in normal.T]
    limits = np.maximum(bounds, [.1, 1.0])

    def rule(x):
        return np.nan_to_num(x[:, rule_features] / limits, nan=0).max(axis=1)

    models = {
        "AI Logistic Regression": make_pipeline(SimpleImputer(strategy="median"), StandardScaler(),
                                                 LogisticRegression(class_weight="balanced", random_state=42)),
        "AI Random Forest": make_pipeline(SimpleImputer(strategy="median"),
                                          RandomForestClassifier(n_estimators=96, min_samples_leaf=2,
                                                                 class_weight="balanced", random_state=42, n_jobs=1)),
    }
    predictors = {"Rule proxy": (rule, 1.0)}
    validation_scores = {}
    for name, model in models.items():
        model.fit(columns[train], labels[train])

        def score(x, fitted=model):
            return fitted.predict_proba(x)[:, 1]

        scores = score(columns[validation])
        selected = threshold(labels[validation], scores)
        validation_scores[name] = (f1_score(labels[validation], scores >= selected),
                                   average_precision_score(labels[validation], scores))
        predictors[name] = (score, selected)
    chosen = max(validation_scores, key=validation_scores.get)
    ai, ai_threshold = predictors[chosen]

    def hybrid(x):
        return np.maximum(rule(x), ai(x) / ai_threshold)

    predictors["Hybrid proxy"] = (hybrid, 1.0)
    results = {}
    for name, (score, bound) in predictors.items():
        prediction = score(test_x)
        results[name] = {**evaluate(test_y, prediction, prediction >= bound),
                         **measure(score, test_x), "threshold": float(bound)}
    with (out / "NIST_RUN_SPLIT.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["run_id", "scenario_type", "setup_group", "trial", "split",
                         "independent_run_label", "observed_window_rows", "file_sha256"])
        for run, condition, setup, trial, checksum, points in runs:
            writer.writerow([run, condition, setup, trial, SPLIT[setup], LABEL[condition], len(points), checksum])
    return {"scope": "EXTERNAL_ROOM_EXPERIMENT_CONDITION_CLASSIFICATION",
            "window_seconds_from_published_counter_zero": WINDOW_SECONDS,
            "split_counts": Counter(partitions.tolist()), "test_fire_runs": int(test_y.sum()),
            "test_nuisance_runs": int(len(test_y) - test_y.sum()), "selected_ai_for_hybrid": chosen,
            "missing_run_features_per_split": {name: int(np.isnan(columns[partitions == name]).sum())
                                               for name in ("train", "validation", "test")},
            "early_warning_seconds": None, "models": results}


def main(args):
    if sha(args.room) != ROOM_HASH or sha(args.summary) != SUMMARY_HASH:
        raise ValueError("NIST inputs differ from the reviewed release.")
    args.out.mkdir(parents=True, exist_ok=True)
    runs, rows = load_room(args.room)
    stats = experiment(runs, args.out)
    stats["normalized_data"] = write_clean(rows, args.out / "nist-tn1947-room.ndjson")
    stats["source"] = {"doi": "10.18434/T4530X", "room_sha256": ROOM_HASH,
                       "summary_sha256": SUMMARY_HASH, "license": "https://www.nist.gov/open/license"}
    (args.out / "NIST_BENCHMARK.json").write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--room", required=True, type=Path)
    parser.add_argument("--summary", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    main(parser.parse_args())
