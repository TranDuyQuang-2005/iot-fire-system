"""Offline sensor reliability probe with inherited research thresholds and explicit abstention."""
import argparse
import csv
import json
import math
from pathlib import Path
from statistics import median
from time import perf_counter, process_time
import tracemalloc

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, auc, precision_recall_curve, roc_auc_score

from incidents import GAS_ADC_LIMIT, RAIL, write_json


THRESHOLD = RAIL - GAS_ADC_LIMIT
IN_WINDOW_S = 30
METHODS = ("adc_single", "adc_two_samples")


def policies(adc, gaps):
    single, persistent = [], []
    previous = None
    for reading, gap in zip(adc, gaps):
        score = RAIL - reading if math.isfinite(reading) and 0 <= reading <= RAIL else None
        single.append(score)
        persistent.append(min(previous, score)
                          if previous is not None and score is not None and 0 < gap <= IN_WINDOW_S else None)
        previous = score
    return dict(zip(METHODS, (single, persistent)))


def perturbations(adc, gaps, reference):
    # Deterministic isolated low samples with valid, separated neighbors; purely simulated.
    inject = [i for i in range(1, len(adc)-1) if i % 173 == 14
              and not any(reference[i-1:i+2]) and np.all(adc[i-1:i+2] == RAIL)
              and gaps[i] <= IN_WINDOW_S and gaps[i+1] <= IN_WINDOW_S]
    spiked = adc.copy()
    spiked[inject] = 153
    rail = np.full(len(adc), RAIL, dtype=float)
    unavailable = np.full(len(adc), np.nan)
    return {"retained": (adc, []), "simulated_isolated_adc_spikes": (spiked, inject),
            "simulated_all_mq2_missing": (unavailable, []), "simulated_stuck_high_rail": (rail, [])}


def report(reference, scores, injected):
    known = [i for i, s in enumerate(scores) if s is not None]
    truth = np.asarray(reference, dtype=bool)
    scored_truth = truth[known]
    calls = {i for i in known if scores[i] >= THRESHOLD}
    tp = sum(truth[i] for i in calls)
    fp = len(calls)-tp
    observed_fn = int(scored_truth.sum())-tp
    tn = len(known)-len(calls)-observed_fn
    unscored_positive = int(truth.sum())-int(scored_truth.sum())
    fn = observed_fn + unscored_positive
    negatives = len(truth)-sum(truth)
    result = {
        "frames": len(scores), "scored": len(known), "abstention": len(scores)-len(known),
        "coverage": len(known)/len(scores), "weak_tp":int(tp), "weak_fp":int(fp), "weak_fn_scored":observed_fn,
        "weak_tn_scored":tn, "unscored_weak_positive":unscored_positive,
        "precision_weak":tp/len(calls) if calls else None, "recall_weak_including_abstention":tp/(tp+fn) if tp+fn else None,
        "f1_weak_including_abstention":2*tp/(2*tp+fn+fp) if 2*tp+fn+fp else None,
        "weak_outside_warning_rate":fp/int(negatives) if negatives else None,
        "weak_not_detected_rate_including_abstention":fn/(tp+fn) if tp+fn else None,
        "injected_spikes":len(injected), "calls_at_injected_spikes":len(set(injected)&calls),
        "ap_on_scored_weak":None, "pr_auc_on_scored_weak":None, "roc_auc_on_scored_weak":None,
    }
    if len(set(scored_truth)) == 2:
        values = [scores[i] for i in known]
        pr, re, _ = precision_recall_curve(scored_truth, values)
        result.update(ap_on_scored_weak=float(average_precision_score(scored_truth,values)),
                      pr_auc_on_scored_weak=float(auc(re,pr)),
                      roc_auc_on_scored_weak=float(roc_auc_score(scored_truth,values)))
    return result


def performance(adc, gaps):
    samples = []
    cpu_samples = []
    for _ in range(25):
        t0, c0 = perf_counter(), process_time()
        policies(adc, gaps)
        samples.append((perf_counter()-t0)*1000)
        cpu_samples.append((process_time()-c0)*1000)
    tracemalloc.start()
    policies(adc, gaps)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return {"paired_policies_frames":len(adc), "runs":len(samples),
            "median_wall_ms_batch":median(samples), "p95_wall_ms_batch":float(np.quantile(samples,.95)),
            "median_cpu_ms_batch":median(cpu_samples), "mean_cpu_ms_batch":float(np.mean(cpu_samples)),
            "traced_python_peak_bytes":peak, "scope":"Host batch latency; Python allocations only, not device RSS"}


def run(frames, out):
    out.mkdir(parents=True, exist_ok=True)
    d = pd.read_csv(frames)
    t = pd.to_datetime(d.ReceivedAt, utc=True, format="ISO8601")
    if not t.is_monotonic_increasing:
        raise ValueError("Input ordering changed")
    adc = d.SmokeRaw.to_numpy(dtype=float)
    gaps = t.diff().dt.total_seconds().to_numpy()
    ref = d.SystemState.eq("WARNING").to_numpy()
    rows = []
    series = {}
    for case, (sample, injected) in perturbations(adc, gaps, ref).items():
        for method, scores in policies(sample, gaps).items():
            row = {"source":"AN_TAM_REAL_V4_WEAK_AGREEMENT", "variant": case, "method":method,
                   **report(ref,scores,injected)}
            rows.append(row)
            series[case,method] = row
    with (out/"AN_TAM_MQ2_WEAK_METRICS.csv").open("w",encoding="utf-8",newline="") as file:
        writer=csv.DictWriter(file,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    write_json(out/"HOST_RESOURCE_PROFILE.json",performance(adc,gaps))
    write_json(out/"ADVISORY_POLICY_CONFIG.json",{"instrument":"observed ADC raw", "ceiling":RAIL,
                 "adc_threshold_inherited":GAS_ADC_LIMIT,"max_causal_gap_s":IN_WINDOW_S,
                 "missing_or_invalid":"abstain", "methods":list(METHODS), "fitted":False,
                 "reference":"weak agreement with firmware WARNING; no independent negative labels"})
    labels = ("Lịch sử", "Chèn xung ADC lẻ", "Mất MQ-2", "Kẹt trần ADC")
    fig, axes = plt.subplots(1, 2, figsize=(10.5,4.3), layout="constrained")
    colors = ("#387b7a", "#ba704b")
    x = np.arange(len(labels))
    for offset, method, color in zip((-0.17,0.17), METHODS,colors):
        result = [series[case,method] for case in perturbations(adc,gaps,ref)]
        axes[0].bar(x+offset,[r["weak_tp"] for r in result],width=.34,color=color,label=method)
        axes[1].bar(x+offset,[r["coverage"]*100 for r in result],width=.34,color=color,label=method)
    for ax, title, limit in zip(axes,("Khớp mẫu WARNING","Coverage (%)"),(3.3,106)):
        ax.set_ylim(0,limit)
        ax.set_xticks(x,labels,rotation=20,ha="right")
        ax.set_title(title)
        ax.grid(axis="y",alpha=.2)
    axes[0].legend(loc="upper right")
    fig.suptitle("An Tâm • Đối chiếu nhãn firmware và thử lỗi cảm biến ngoại tuyến")
    fig.savefig(out/"sensor_reliability.png",dpi=135)
    plt.close(fig)
    print(f"{len(rows)} weak-agreement metric rows, {int(ref.sum())} firmware WARNING frames")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frames",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    run(args.frames,args.out)
