"""Render Phase 7's held-out trial and data reliability summaries."""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


NAMES={"rule_proxy":"Rule proxy","logistic":"Logistic","random_forest":"Random Forest","hybrid_v5":"Hybrid V5",
       "hybrid_temporal":"Hybrid temporal","hybrid_reliability_no_history":"Hybrid bỏ lịch sử",
       "thermal_only_logistic":"Chỉ nhiệt/ẩm"}
FAULT_NAMES={"clean":"Đủ kênh","without_pm":"Mất PM","without_combustion_gas":"Mất khí",
             "without_uv":"Mất UV","without_voc":"Mất VOC","near_node_removed":"Bỏ hai node gần",
             "single_far_node":"Một node xa","all_sensors_missing":"Mất toàn bộ",
             "burst_loss":"Mất gói theo cụm","duplicates":"Gói trùng","delayed_reordered":"Trễ / đảo thứ tự",
             "combined":"Lỗi kết hợp"}
COLORS=("#257a79","#a85a43","#506d9b")


def plot(metrics,timing,out):
    out.mkdir(parents=True,exist_ok=True)
    table=pd.read_csv(metrics)
    full=table.loc[table.variant.eq("clean")]
    fig,axes=plt.subplots(1,2,figsize=(10.8,5.1),layout="constrained")
    labels=[NAMES[k] for k in full.method]
    x=np.arange(len(labels))
    axes[0].barh(x-.19,full.recall,height=.35,label="Recall",color=COLORS[0])
    axes[0].barh(x+.19,full.f1,height=.35,label="F1",color=COLORS[1])
    axes[0].set_yticks(x,labels)
    axes[0].invert_yaxis()
    axes[0].set_xlim(0,1.1)
    axes[0].legend(loc="lower right")
    cases=table.loc[table.method.eq("hybrid_temporal")]
    x=np.arange(len(cases))
    axes[1].barh(x-.19,cases.coverage,height=.35,label="Coverage",color=COLORS[2])
    axes[1].barh(x+.19,cases.recall,height=.35,label="Recall",color=COLORS[0])
    axes[1].set_yticks(x,[FAULT_NAMES[k] for k in cases.variant])
    axes[1].invert_yaxis()
    axes[1].set_xlim(0,1.1)
    axes[1].legend(loc="lower right")
    for ax in axes:
        ax.grid(axis="x",alpha=.22)
        ax.set_axisbelow(True)
        ax.set_xlabel("Tỷ lệ qua các lượt thử")
    axes[0].set_title("So sánh ở điều kiện đủ kênh")
    axes[1].set_title("Hybrid temporal và lỗi mô phỏng")
    fig.suptitle("Mendeley • 7 lượt giữ riêng, mốc tham chiếu +120 giây",weight="bold")
    fig.savefig(out/"phase7_holdout_robustness.png",dpi=145)
    plt.close(fig)
    cases=pd.read_csv(timing)
    keep=cases.loc[cases.variant.eq("clean")&cases.condition.eq("fire")&
                   cases.method.isin(("rule_proxy","random_forest","hybrid_v5","hybrid_temporal"))]
    pivot=keep.pivot(index="trial",columns="method",values="first_confirmed_active_after_reference_s")
    fig,ax=plt.subplots(figsize=(8.8,4.1),layout="constrained")
    methods=["rule_proxy","random_forest","hybrid_v5","hybrid_temporal"]
    offsets=(-.27,-.09,.09,.27)
    x=np.arange(len(pivot))
    for method,offset,color in zip(methods,offsets,(*COLORS,"#755b83")):
        ax.bar(x+offset,pivot[method],width=.17,color=color,label=NAMES[method])
    ax.set_xticks(x,pivot.index)
    ax.set_ylabel("Giây sau mốc gắn nhãn của dataset")
    ax.set_title("Thời gian đến hai quyết định ALERT liên tiếp")
    ax.grid(axis="y",alpha=.2)
    ax.set_axisbelow(True)
    ax.legend(ncols=2)
    fig.savefig(out/"phase7_reference_delays.png",dpi=145)
    plt.close(fig)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("metrics","timing","out"):
        parser.add_argument(f"--{name}",type=Path,required=True)
    a=parser.parse_args()
    plot(a.metrics,a.timing,a.out)
