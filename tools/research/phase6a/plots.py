"""Create Phase 6A scientific plots from retained-data evidence, without filling missing spans."""

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from benchmark import read_dataset


TEAL="#356f79"
RUST="#b86952"
BLUE="#58749d"
GREEN="#66875e"
PURPLE="#845b85"


def style_time(ax):
    ax.xaxis.set_major_locator(mdates.AutoDateLocator(minticks=4,maxticks=8))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d/%m %H:%M"))
    ax.set_xlabel("UTC")
    ax.grid(alpha=.20)


def full_history(d,dest):
    figure,axes=plt.subplots(2,1,figsize=(10,6.2),layout="constrained")
    ax=axes[0]
    ax.scatter(d.ReceivedAt,d.SmokeRaw,s=7,color=TEAL,alpha=.58,edgecolor="none")
    lows=d.loc[d.SmokeRaw.lt(4095)]
    ax.scatter(lows.ReceivedAt,lows.SmokeRaw,s=25,color=RUST,label="Mẫu khác 4095",zorder=3)
    ax.set(ylabel="MQ‑2 AO (ADC raw)",ylim=(0,4400))
    ax.legend(loc="lower left",frameon=False)
    style_time(ax)
    gas=d.loc[d.ReceivedAt.between(lows.ReceivedAt.min()-pd.Timedelta(seconds=25),
                                  lows.ReceivedAt.max()+pd.Timedelta(seconds=25))]
    ax=axes[1]
    offsets=gas.ReceivedAt.sub(lows.ReceivedAt.min()).dt.total_seconds()
    ax.scatter(offsets,gas.SmokeRaw,color=TEAL,s=28)
    low=gas.SmokeRaw.ne(4095)
    ax.scatter(offsets[low],gas.SmokeRaw[low],color=RUST,s=38,zorder=3)
    for x,y in zip(offsets[low],gas.SmokeRaw[low]):
        ax.annotate(str(y),(x,y),xytext=(3,9 if y!=153 else 23),textcoords="offset points",fontsize=9)
    ax.set(xlabel="Giây tương đối so với mẫu ADC thấp đầu tiên",ylabel="MQ‑2 AO (ADC raw)",ylim=(0,4400))
    ax.grid(alpha=.20)
    figure.suptitle("MQ‑2 toàn bộ lịch sử lưu được và phóng to lượt thử khí",weight="bold")
    figure.savefig(dest/"mq2-full-history.png",dpi=165)
    plt.close(figure)


def histogram(d,dest):
    counts=d.SmokeRaw.value_counts().sort_index()
    figure,ax=plt.subplots(figsize=(8,4.2),layout="constrained")
    bars=ax.bar(counts.index.astype(str),counts.values,color=[RUST if i!=4095 else TEAL for i in counts.index])
    ax.set_yscale("log")
    ax.bar_label(bars,labels=[f"{n:,}".replace(",",".") for n in counts.values],padding=4)
    ax.set(ylim=(.8,20000),ylabel="Số mẫu (thang log)",xlabel="Giá trị MQ‑2 AO")
    ax.grid(axis="y",alpha=.2)
    ax.set_title("Phân bố giá trị MQ‑2 AO trong Supabase",weight="bold")
    figure.savefig(dest/"mq2-distribution.png",dpi=165)
    plt.close(figure)


def signals(d,dest):
    figure,axes=plt.subplots(3,1,figsize=(10,7),sharex=True,layout="constrained")
    series=(("Temperature","Nhiệt độ (°C)",TEAL),("Humidity","Độ ẩm tương đối (%)",BLUE),
            ("SmokeRaw","MQ‑2 AO (ADC raw)",RUST))
    for ax,(key,title,color) in zip(axes,series):
        for _,group in d.groupby("research_session"):
            ax.plot(group.ReceivedAt,group[key],color=color,linewidth=.7,marker=".",markersize=1)
        ax.set_ylabel(title)
        ax.grid(alpha=.20)
    style_time(axes[-1])
    figure.suptitle("Ba kênh cảm biến trên các đoạn quan sát liên tục",weight="bold")
    figure.savefig(dest/"temperature-humidity-mq2.png",dpi=165)
    plt.close(figure)


def incidents(data,cat,dest):
    gas=cat.loc[cat.user_gas_confirmation].iloc[0]
    flame=cat.loc[cat.family.eq("safety_fire")&cat.window_30s_rows.ge(6)].iloc[0]
    figure,axes=plt.subplots(3,2,figsize=(11,7),layout="constrained")
    for col,(row,title) in enumerate(((gas,"Thử khí do chủ dự án xác nhận"),(flame,"Sự kiện FIRE do firmware ghi"))):
        start=pd.to_datetime(row.start_utc)
        end=pd.to_datetime(row.end_utc)
        window=data.loc[data.ReceivedAt.between(start-pd.Timedelta(seconds=35),end+pd.Timedelta(seconds=35))]
        x=window.ReceivedAt.sub(start).dt.total_seconds()
        duration=(end-start).total_seconds()
        for ax in axes[:,col]:
            ax.axvspan(0,duration,color=PURPLE,alpha=.12)
            ax.grid(alpha=.2)
        axes[0,col].scatter(x,window.SmokeRaw,s=17,color=RUST)
        axes[0,col].set(title=title,ylabel="MQ‑2 AO (ADC raw)",ylim=(0,4400))
        axes[1,col].plot(x,window.Temperature,marker=".",color=TEAL,linewidth=.85)
        twin_ax=axes[1,col].twinx()
        twin_ax.plot(x,window.Humidity,marker=".",color=BLUE,linewidth=.85)
        axes[1,col].set_ylabel("Nhiệt độ (°C)",color=TEAL)
        twin_ax.set_ylabel("Độ ẩm tương đối (%)",color=BLUE)
        for off,key,label,color in ((0,"FlameDetected","Flame",PURPLE),(1,"FanOn","Quạt",GREEN),
                                   (2,"PumpOn","Bơm",BLUE),(3,"BuzzerOn","Còi",RUST)):
            axes[2,col].scatter(x[window[key].eq(True)],np.full(window[key].eq(True).sum(),off),
                                 color=color,s=17,label=label)
        axes[2,col].set(yticks=[0,1,2,3],yticklabels=["Flame","Quạt","Bơm","Còi"],ylim=(-.4,3.4),
                        xlabel="Giây tương đối từ marker đầu")
    figure.suptitle("Cửa sổ sự kiện đo được · chấm trạng thái ON theo mẫu",weight="bold")
    figure.savefig(dest/"incident-windows.png",dpi=165)
    plt.close(figure)


def correlation(d,dest):
    labels=("Nhiệt độ","Độ ẩm","MQ‑2 AO")
    observed=d[["Temperature","Humidity","SmokeRaw"]].corr().to_numpy()
    figure,ax=plt.subplots(figsize=(6.5,5.4),layout="constrained")
    m=ax.imshow(observed,cmap="RdBu",vmin=-1,vmax=1)
    ax.set(xticks=range(3),yticks=range(3),xticklabels=labels,yticklabels=labels)
    for y in range(3):
        for x in range(3):
            val=observed[y,x]
            ax.text(x,y,f"{val:.3f}",ha="center",va="center",color="white" if abs(val)>.45 else "#252525")
    figure.colorbar(m,ax=ax,label="Pearson r")
    ax.set_title("Tương quan mô tả theo mẫu · 5.675 dòng",weight="bold")
    figure.savefig(dest/"sensor-correlation.png",dpi=165)
    plt.close(figure)


def benchmark_plot(table,dest):
    methods=["IF_temperature_humidity","IF_temperature_humidity_mq2","IF_multi_sensor_fusion",
             "ADC_TEMPORAL_NOVELTY","HYBRID_RELIABILITY","HYBRID_FULL"]
    labels=["IF nhiệt/ẩm","IF + AO","IF hợp nhất","ADC theo thời gian","Hybrid tin cậy","Hybrid đầy đủ"]
    clean=table.loc[table.variant.eq("clean")].set_index("method").loc[methods]
    missing=table.loc[table.variant.eq("mq2_missing")].set_index("method").loc[methods]
    figure,axes=plt.subplots(2,1,figsize=(10.6,6.4),sharex=True,layout="constrained")
    x=np.arange(len(methods))
    for ax,key,title in zip(axes,("tp","coverage"),("Mẫu WARNING chấm ALERT (tối đa 3)","Tỷ lệ mẫu có điểm")):
        ax.bar(x-.19,clean[key],.35,label="Dữ liệu gốc",color=TEAL)
        ax.bar(x+.19,missing[key],.35,label="Giả lập mất MQ‑2",color=RUST)
        ax.set_ylabel(title)
        ax.grid(axis="y",alpha=.2)
    axes[0].set_ylim(0,3.75)
    axes[1].set_ylim(0,1.12)
    axes[0].legend(loc="upper center",ncol=2,frameon=False)
    axes[1].set(xticks=x,xticklabels=labels)
    figure.suptitle("Ablation thăm dò trên cùng một phiên giữ riêng",weight="bold")
    figure.savefig(dest/"mq2-model-ablation.png",dpi=165)
    plt.close(figure)


def main(data,incidents_path,model_path,dest):
    d=read_dataset(data)
    catalog=pd.read_csv(incidents_path)
    benchmark=pd.read_csv(model_path)
    full_history(d,dest)
    histogram(d,dest)
    signals(d,dest)
    incidents(d,catalog,dest)
    correlation(d,dest)
    benchmark_plot(benchmark,dest)
    print("Rendered six figures")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dataset",type=Path,required=True)
    p.add_argument("--catalog",type=Path,required=True)
    p.add_argument("--benchmark",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(exist_ok=True,parents=True)
    main(a.dataset,a.catalog,a.benchmark,a.out)
