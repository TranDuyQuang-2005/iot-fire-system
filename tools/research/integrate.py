"""Join research outputs and render an offline advisory view of a Twin replay."""

import argparse
import csv
from dataclasses import dataclass
import json
from pathlib import Path

import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from hybrid import csv_out
from quality import read


@dataclass(frozen=True)
class SafetyObservation:
    state: str
    fan: bool
    pump: bool
    buzzer: bool


def compose(observation, score, gate, cutoff):
    return {"rule_state":observation.state,"rule_output":{"fan":observation.fan,"pump":observation.pump,
            "buzzer":observation.buzzer},"anomaly_score":score if gate else None,
            "advisory":"UNAVAILABLE" if not gate else "REVIEW" if score>cutoff else "NONE"}


def correlation(rows):
    return np.array([(t,h) for t,h in rows if t is not None and h is not None],dtype=float)


def replay_advisory(history_path, trace_path):
    rows=read(history_path)
    history=correlation((r["temperature"],r["humidity"]) for r in rows)
    index=int(.65*len(history))
    train,val=history[:index],history[index:]
    model=make_pipeline(StandardScaler(),IsolationForest(n_estimators=64,random_state=2203,n_jobs=1))
    model.fit(train)
    cutoff=float(np.percentile(-model.score_samples(val),95))
    trace=json.loads(trace_path.read_text(encoding="utf8"))
    out=[]
    for frame in trace["timeline"]:
        signal=frame["sensor"]
        quality=bool(signal.get("dhtOk") and signal.get("dhtFresh",False) and
                     signal.get("temperature") is not None and signal.get("humidity") is not None)
        score= -float(model.score_samples(np.array([[signal["temperature"],signal["humidity"]]]))[0]) if quality else None
        outputs=frame["output"]
        observation=SafetyObservation(frame["after"],outputs["fan"],outputs["pump"],outputs["buzzer"])
        report=compose(observation,score,quality,cutoff)
        assert report["rule_state"]==frame["after"] and all(report["rule_output"][k]==outputs[k] for k in ("fan","pump","buzzer"))
        out.append({"at_ms":frame["atMs"],"source":"SIMULATED","sensor_eligible":quality,**report})
    return out,cutoff


def join_robustness(path):
    with path.open(encoding="utf8",newline="") as stream:
        rows=list(csv.DictReader(stream))
    table={(r["variant"],r["method"]):r for r in rows if r["window_s"]=="120"}
    pairs=[]
    for fault in ("clean","burst_loss","duplicate","delay_reorder","clock_skew","sensor_fault","combined"):
        for model in ("proxy_rule","random_forest","hybrid_temporal","hybrid_reliability","hybrid_full"):
            observed,baseline=table[(fault,model)],table[("clean",model)]
            pairs.append({"disturbance":fault,"method":model,"f1":observed["f1"],
                          "delta_f1_from_same_model_clean":float(observed["f1"])-float(baseline["f1"]),
                          "coverage":observed["coverage"],"fp":observed["fp"],"fn_including_abstained":observed["fn"]})
    return pairs


def plots(robustness, transport, destination):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    subset=("clean","burst_loss","clock_skew","sensor_fault","combined")
    methods=("proxy_rule","random_forest","hybrid_temporal","hybrid_full")
    palette=("#527278","#347c98","#bd7143","#724e80")
    labels={"proxy_rule":"Proxy rule","random_forest":"Random Forest",
            "hybrid_temporal":"Hybrid temporal","hybrid_full":"Hybrid đầy đủ"}
    lookup={(r["disturbance"],r["method"]):r for r in robustness}
    fig,axes=plt.subplots(2,1,figsize=(9.2,6.3),sharex=True,layout="constrained")
    axis=np.arange(len(subset))
    for i,(model,color) in enumerate(zip(methods,palette)):
        x=axis+(i-1.5)*.2
        for ax,key in zip(axes,("f1","coverage")):
            ax.bar(x,[float(lookup[(f,model)][key]) for f in subset],width=.18,color=color,label=labels[model])
    for ax,key in zip(axes,("F1 · tính cả lượt từ chối","Tỷ lệ lượt có tư vấn")):
        ax.set(ylabel=key,ylim=(0,1.08))
        ax.grid(axis="y",alpha=.2)
    axes[0].legend(ncol=2,frameon=False,loc="lower left")
    axes[-1].set(xticks=axis,xticklabels=("Sạch","Mất chuỗi","Lệch giờ","Lỗi cảm biến","Kết hợp"))
    fig.suptitle("NIST G1–G4 · đánh giá chéo thăm dò ở cửa sổ 120 giây",weight="bold")
    fig.savefig(destination/"hybrid-fault-ablation.png",dpi=165)
    plt.close(fig)

    with transport.open(encoding="utf8",newline="") as stream:
        scenario=list(csv.DictReader(stream))
    policies=("send_once","retry_without_dedupe","durable_idempotent")
    cases=("mqtt_disconnect","lost_ack","database_restart","storage_pressure")
    values={(r["workload"],r["policy"]):r for r in scenario}
    fig,axes=plt.subplots(2,1,figsize=(8.6,5.9),sharex=True,layout="constrained")
    axis=np.arange(len(cases))
    for i,(policy,color,label) in enumerate(zip(policies,palette,("Gửi một lần","Retry","Retry + dedupe"))):
        for ax,key in zip(axes,("loss_rate","duplicate_per_offer")):
            ax.bar(axis+(i-1)*.24,[float(values[(case,policy)][key]) for case in cases],width=.21,color=color,label=label)
    axes[0].legend(frameon=False,loc="upper left",ncol=3)
    for ax,y in zip(axes,("Tỷ lệ mất event","Bản trùng / event tạo")):
        ax.set(ylabel=y);ax.grid(axis="y",alpha=.2)
    axes[-1].set(xticks=axis,xticklabels=("Mất MQTT","Mất ACK","DB restart","Đầy hàng đợi"))
    fig.suptitle("Mô hình vận chuyển cục bộ · không đo dịch vụ production",weight="bold")
    fig.savefig(destination/"durability-ablation.png",dpi=165)
    plt.close(fig)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("history","trace","hybrid","fault","out"):
        parser.add_argument("--"+name,required=True,type=Path)
    a=parser.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    values,cutoff=replay_advisory(a.history,a.trace)
    pairs=join_robustness(a.hybrid)
    csv_out(a.out/"INTEGRATED_ABLATION.csv",pairs)
    (a.out/"OFFLINE_ADVISORY_TRACE.json").write_text(json.dumps(
        {"scope":"thermal anomaly only, Twin inputs, no fire prediction",
         "threshold":cutoff,"unchanged_rule_outputs":len(values),"timeline":values},indent=2)+"\n",encoding="utf8")
    plots(pairs,a.fault,a.out)
    print(len(values),"Twin frames retained state and all V3 output flags;",len(pairs),"robustness comparisons")
