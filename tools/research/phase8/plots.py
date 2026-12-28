"""Plot exploratory robustness, and profile small native offline inference."""
import argparse
from pathlib import Path
import time
import tracemalloc

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import psutil

from robust import dump
from native import stream


def charts(evaluation,transport,out):
    metrics=pd.read_csv(evaluation/"ROBUSTNESS_BENCHMARK.csv")
    names=("clean","burst_loss","delayed_reordered","random_loss","combined","all_sensors_missing")
    fig,ax=plt.subplots(1,2,figsize=(11,4.2),layout="constrained")
    marks={"phase7_full":"Phase 7 Hybrid", "adaptive_full":"Phase 8 full",
           "adaptive_common":"Phase 8 T/RH", "adaptive_hybrid":"Phase 8 hybrid"}
    x=np.arange(len(names))
    for offset,(method,caption) in zip((-.27,-.09,.09,.27),marks.items()):
        view=metrics.loc[metrics.method.eq(method)].set_index("variant").reindex(names)
        for panel,key in zip(ax,("coverage","recall")):
            panel.bar(x+offset,view[key],width=.17,label=caption)
    labels=("Sạch","Mất cụm","Trễ","Mất ngẫu nhiên","Lỗi kết hợp","Mất toàn bộ")
    for panel,title in zip(ax,("Coverage","Recall gồm abstention")):
        panel.set_xticks(x,labels,rotation=20,ha="right")
        panel.set_ylim(0,1.08)
        panel.set_title(title)
        panel.grid(axis="y",alpha=.2)
    ax[0].legend(loc="lower left",fontsize=8)
    fig.suptitle("So sánh thăm dò • Bảy lượt Mendeley đã mở từ Phase 7")
    fig.savefig(out/"phase8_robustness.png",dpi=135)
    plt.close(fig)
    tr=pd.read_csv(transport/"TRANSPORT_AI_EXPERIMENT.csv")
    tr=tr.loc[tr.method.eq("adaptive_hybrid")]
    fig,ax=plt.subplots(1,2,figsize=(9,3.9),layout="constrained")
    x=np.arange(3)
    for off,name,label in ((-.18,"send_once","Send-once"),(.18,"durable_fifo","Durable FIFO")):
        vals=tr.loc[tr.policy.eq(name)].set_index("scenario").reindex(["clean","interruption_25s","interruption_60s"])
        ax[0].bar(x+off,vals.committed_by_deadline,width=.34,label=label)
        ax[1].bar(x+off,vals.coverage,width=.34,label=label)
    for panel,title in zip(ax,("Gói commit trước deadline","Coverage advisory tại deadline")):
        panel.set_xticks(x,["Sạch","Ngắt 25 s","Ngắt 60 s"])
        panel.set_title(title)
        panel.grid(axis="y",alpha=.2)
        panel.legend(loc="lower left")
    ax[1].set_ylim(0,1.1)
    fig.suptitle("Cùng tải mô phỏng • Commit lịch sử và quyết định đúng hạn")
    fig.savefig(out/"phase8_transport.png",dpi=135)
    plt.close(fig)

def native_profile(out):
    fixture=[{"t":i*10.,"session":0,"Temperature":25.+.05*(i%9),"Humidity":50.+.1*(i%5),
              "SmokeRaw":4095.,"FlameDetected":False,"DhtOk":True,"DhtQuality":"OK"} for i in range(2000)]
    elapsed=[]
    cpu=[]
    process=psutil.Process()
    for _ in range(10):
        c,t=time.process_time(),time.perf_counter()
        for _result in stream(fixture):
            pass
        elapsed.append((time.perf_counter()-t)*1000/len(fixture))
        cpu.append((time.process_time()-c)*1000/len(fixture))
    tracemalloc.start()
    for _result in stream(fixture):
        pass
    _,peak=tracemalloc.get_traced_memory()
    tracemalloc.stop()
    dump(out/"NATIVE_PROFILE.json",{"synthetic_batch_frames":len(fixture),"runs":10,
        **{f"p{q}_ms_per_frame_batch_average":float(np.percentile(elapsed,q)) for q in (50,95,99)},
        "mean_cpu_ms_per_frame":float(np.mean(cpu)),"traced_python_peak_bytes":peak,
        "process_rss_snapshot_bytes":process.memory_info().rss,"scope":"host; bounded detector only; no device timing"})


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("evaluation","transport","out"):
        p.add_argument(f"--{name}",type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    charts(a.evaluation,a.transport,a.out)
    native_profile(a.out)
