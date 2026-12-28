"""Generate figures from the Phase 5 experiment tables."""

import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def rows(path):
    with path.open(encoding="utf8",newline="") as table:
        return list(csv.DictReader(table))


def cross_domain(data,out):
    methods=("thermal_proxy","thermal_rf","thermal_v5_analog","phase5_selected")
    display=("Proxy","Random Forest","Kiểu V5","Phase 5")
    matrix={(r["variant"],r["method"]):r for r in data}
    x=np.arange(len(methods))
    fig,axes=plt.subplots(2,1,sharex=True,figsize=(9,6),layout="constrained")
    for ax,metric,label in zip(axes,("f1","coverage"),("F1 toàn bộ lượt","Tỷ lệ lượt được chấm")):
        ax.bar(x-.18,[float(matrix["clean",m][metric]) for m in methods],.34,label="Dữ liệu sạch",color="#417f8b")
        ax.bar(x+.18,[float(matrix["combined",m][metric]) for m in methods],.34,label="Lỗi phối hợp",color="#ae6751")
        ax.set(ylabel=label,ylim=(0,1.18))
        ax.grid(axis="y",alpha=.22)
    axes[0].legend(loc="upper center",ncol=2,frameon=False)
    axes[-1].set(xticks=x,xticklabels=display)
    fig.suptitle("Kiểm định chuyển nguồn FR4019 · 8 lượt",weight="bold")
    fig.savefig(out/"cross-domain-f1-coverage.png",dpi=160)
    plt.close(fig)


def queue(data,out):
    cases=("critical_burst","ordinary_burst","long_outage","delayed_and_lost_ack","reboot_between_commit_and_ack")
    display=("Burst nghiêm trọng","Burst thông thường","Mất mạng dài","Trễ/mất ACK","Reboot giữa commit/ACK")
    matrix={(r["workload"],r["policy"]):r for r in data if r["capacity"]=="32"}
    policies=("durable_fifo","static_reserve","adaptive_reserve","age_bounded_reserve")
    x=np.arange(len(cases))
    fig,axes=plt.subplots(2,1,sharex=True,figsize=(10,6.4),layout="constrained")
    names=("FIFO","Giữ chỗ tĩnh","Giữ chỗ thích nghi","Giới hạn chờ")
    for j,(policy,name,color) in enumerate(zip(policies,names,("#4e7583","#527f5f","#a06a45","#80668b"))):
        for ax,key in zip(axes,("critical_lost","total_lost")):
            ax.bar(x+(j-1.5)*.19,[int(matrix[c,policy][key]) for c in cases],.18,label=name,color=color)
    axes[0].legend(loc="upper center",bbox_to_anchor=(.5,1.14),ncol=4,frameon=False)
    axes[0].set_ylabel("Mất nghiêm trọng")
    axes[1].set_ylabel("Tổng mất")
    for ax in axes:
        ax.grid(axis="y",alpha=.19)
    axes[1].set(xticks=x,xticklabels=display)
    fig.suptitle("Mô phỏng hàng đợi · 32 slot cùng budget",weight="bold")
    fig.savefig(out/"queue-32slots-tradeoff.png",dpi=160)
    plt.close(fig)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--evaluation",type=Path,required=True)
    p.add_argument("--queue",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    cross_domain(rows(args.evaluation/"CROSS_DOMAIN_BENCHMARK.csv"),args.out)
    queue(rows(args.queue),args.out)
