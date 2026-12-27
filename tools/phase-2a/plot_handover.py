"""Render technical evidence for the An Tam research handover."""

import argparse
from datetime import datetime
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def save(fig, path):
    fig.savefig(path, dpi=165, facecolor="white", bbox_inches="tight")
    plt.close(fig)


def live_plot(path, output):
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    stamps = [datetime.fromisoformat(row["receive_timestamp"]) for row in rows]
    seconds = [(stamp - stamps[0]).total_seconds() for stamp in stamps]
    fig, panels = plt.subplots(4, 1, figsize=(8, 7.6), sharex=True, layout="constrained")
    specs = [
        ("Nhiệt độ (°C)", [row["temperature"] for row in rows], "#cb5738"),
        ("Độ ẩm (%RH)", [row["humidity"] for row in rows], "#267b94"),
        ("MQ-2 (ADC)", [row["gas_adc"] for row in rows], "#457253"),
        ("Mẫu → Worker (giây)", [row["features"]["sample_to_worker_s"] for row in rows], "#765490"),
    ]
    for ax, (label, data, color) in zip(panels, specs):
        ax.plot(seconds, data, color=color, lw=1.4, marker="o", markersize=2.4)
        ax.set_ylabel(label)
        ax.grid(axis="y", alpha=.23)
    panels[2].set_ylim(0, 4300)
    panels[2].annotate("Biên ADC 12 bit (4.095)", (.015, .12), xycoords="axes fraction", fontsize=9)
    panels[-1].set_xlabel("Giây kể từ mẫu realtime đầu")
    fig.suptitle(f"Telemetry production thụ động · {len(rows)} mẫu", weight="bold")
    save(fig, output)


def nist_plot(path, output):
    results = json.loads(path.read_text(encoding="utf-8"))
    metrics = results["models"]
    names = list(metrics)
    colors = ["#5d716b", "#4d88a2", "#32648a", "#a05e40"]
    fig, panels = plt.subplots(2, 2, figsize=(9.2, 6.5), sharex=True, layout="constrained")
    for ax, field, label in zip(panels.flat,
                                ("f1", "pr_auc", "recall", "false_alarm_rate_per_nuisance_run"),
                                ("F1", "PR-AUC", "Recall", "Tỷ lệ báo nhầm theo lượt nuisance")):
        values = [metrics[name][field] for name in names]
        bars = ax.barh(np.arange(len(names)), values, color=colors)
        ax.bar_label(bars, labels=[f"{v:.2f}" for v in values], padding=4, fontsize=9)
        ax.set(yticks=np.arange(len(names)), yticklabels=names, xlim=(0, 1.14), title=label)
        ax.invert_yaxis()
        ax.grid(axis="x", alpha=.2)
    fig.suptitle("NIST TN 1947 · phân loại điều kiện thí nghiệm · holdout G5", weight="bold")
    save(fig, output)


def hybrid_plot(path, output):
    rows = json.loads(path.read_text(encoding="utf-8"))
    labels = [row["group"] for row in rows]
    fig, ax = plt.subplots(figsize=(8.5, 4.0), layout="constrained")
    axis = np.arange(len(rows))
    sets = [("SignalR E2E", "signalREndToEndMs", "#367a91"),
            ("ACK sự kiện", "eventAcknowledgementMs", "#b76542")]
    for index, (label, key, color) in enumerate(sets):
        values = [row[key]["p95"] for row in rows]
        offset = axis + (index - .5) * .34
        valid = [index for index, value in enumerate(values) if value is not None]
        bars = ax.bar(offset[valid], [values[index] for index in valid], width=.32, label=label, color=color)
        ax.bar_label(bars, fmt="%.0f", padding=3, fontsize=9)
    ax.set(xticks=axis, xticklabels=labels, ylabel="P95 (ms)", ylim=(0, 1100))
    ax.grid(axis="y", alpha=.23)
    ax.legend(frameon=False, loc="upper left")
    ax.set_title("Hybrid staging kế thừa · một ESP32 thật + thiết bị mô phỏng", weight="bold")
    ax.annotate("H1 không đo hai chỉ số này", (0, 0), xytext=(0, 42), textcoords="offset points", ha="center", fontsize=8)
    save(fig, output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", required=True, type=Path)
    parser.add_argument("--nist", required=True, type=Path)
    parser.add_argument("--hybrid", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    live_plot(args.live, args.out / "production-telemetry.png")
    nist_plot(args.nist, args.out / "nist-held-out-benchmark.png")
    hybrid_plot(args.hybrid, args.out / "hybrid-staging-p95.png")
