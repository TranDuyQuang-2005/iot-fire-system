"""Render headless plots from frozen Phase 4 evidence tables."""

import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def table(path):
    with path.open(encoding="utf8",newline="") as f:
        return list(csv.DictReader(f))


def build(evaluation,queue,destination):
    metrics=table(evaluation/"ROBUSTNESS_BENCHMARK.csv")
    chosen={ (r["variant"],r["method"]):r for r in metrics if r["domain"]=="campaign_test" }
    conditions=("clean","missing_sensor","burst_loss","combined")
    legends=("RF","Hybrid V1 có gate","Hybrid V5","Hybrid V6")
    methods=("rf","v1_global_gate","hybrid_v5","hybrid_v6")
    colors=("#496677","#a08555","#37867a","#99657a")
    x=np.arange(len(conditions))
    fig,axes=plt.subplots(2,1,figsize=(9,6),sharex=True,layout="constrained")
    for j,(method,label,color) in enumerate(zip(methods,legends,colors)):
        for ax,metric in zip(axes,("f1","coverage")):
            ax.bar(x+(j-1.5)*.19,[float(chosen[(c,method)][metric]) for c in conditions],.17,color=color,label=label)
    for ax,name in zip(axes,("F1 trên toàn mẫu","Tỷ lệ lượt được chấm")):
        ax.set(ylabel=name,ylim=(0,1.16))
        ax.grid(axis="y",alpha=.2)
    axes[0].legend(loc="upper center",ncol=4,frameon=False)
    axes[-1].set(xticks=x,xticklabels=("Sạch","Thiếu CO","Mất cụm gói","Lỗi phối hợp"))
    fig.suptitle("EN-54 Large Scale 3 · 20 lượt đủ điều kiện",weight="bold")
    fig.savefig(destination/"hybrid-coverage.png",dpi=155)
    plt.close(fig)

    raw=table(queue)
    matched=[r for r in raw if (r["devices"],r["capacity_per_device"],r["outage_until_tick"])==("1","40","76")]
    fig,ax=plt.subplots(figsize=(9,4.9),layout="constrained")
    y=np.arange(len(matched))
    critical=[int(r["critical_lost"]) for r in matched]
    normal=[int(r["ordinary_lost"]) for r in matched]
    ax.barh(y,critical,color="#ac604d",label="Nghiêm trọng")
    ax.barh(y,normal,left=critical,color="#6a8b98",label="Thông thường")
    ax.set(yticks=y,yticklabels=[r["policy"].replace("_"," ") for r in matched],
           xlabel="Sự kiện mất trên 95 sự kiện")
    ax.invert_yaxis()
    ax.legend(loc="lower right",frameon=False)
    ax.grid(axis="x",alpha=.18)
    ax.set_title("Mô phỏng hàng đợi · 40 slot, gián đoạn 66 tick",weight="bold")
    fig.savefig(destination/"queue-pressure.png",dpi=155)
    plt.close(fig)

    delivery=[r for r in table(evaluation/"INTEGRATED_TRANSPORT_METRICS.csv")
              if r["domain"]=="campaign_test" and r["method"]=="hybrid_v5"
              and r["variant"] in ("clean/original","combined/send_once","combined/durable_fifo","combined/adaptive_reserved")]
    order=("clean/original","combined/send_once","combined/durable_fifo","combined/adaptive_reserved")
    delivery.sort(key=lambda r:order.index(r["variant"]))
    x=np.arange(len(delivery))
    fig,ax=plt.subplots(figsize=(9,4.6),layout="constrained")
    ax.bar(x-.19,[float(r["packets_at_120"])/float(r["packets_offered"]) for r in delivery],
           .36,color="#496677",label="Tỷ lệ gói nhận trước mốc chấm")
    ax.bar(x+.19,[float(r["f1"]) for r in delivery],.36,color="#37867a",label="F1 Hybrid V5")
    ax.set(xticks=x,xticklabels=("Chuỗi gốc sạch","Gửi một lần","Durable FIFO","Giữ chỗ thích nghi"),
           ylabel="Tỷ lệ",ylim=(0,1.16))
    ax.legend(loc="upper center",frameon=False,ncol=2)
    ax.grid(axis="y",alpha=.2)
    ax.set_title("Ảnh hưởng của transport đến tư vấn trên cùng chuỗi EN‑54",weight="bold")
    fig.savefig(destination/"integrated-transport.png",dpi=155)
    plt.close(fig)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--evaluation",type=Path,required=True)
    p.add_argument("--queue",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(exist_ok=True,parents=True)
    build(a.evaluation,a.queue,a.out)
