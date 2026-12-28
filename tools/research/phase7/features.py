"""Causal native-sensor research features. No production connections or device control."""
from dataclasses import dataclass

import numpy as np
import pandas as pd

from audit import NODES, STEP, majority

CHANNELS = ("Temperature_Room","Humidity_Room","CO_Room","CO2_Room","H2_Room",
            "PM05_Room","PM10_Room","PM25_Room","UV_Room","VOC_Room_RAW")
GROUPS = ((0,1),(2,3,4),(5,6,7),(8,),(9,))
FLOORS = np.array([.1,.2,.025,10.,.02,1.,1.,1.,1.,.1])
FEATURES = ("median_delta","last_delta","spread","slope_per_tick","persistence")
VARIANTS = ("clean","without_pm","without_combustion_gas","without_uv","without_voc",
            "near_node_removed","single_far_node","all_sensors_missing",
            "burst_loss","duplicates","delayed_reordered","combined")


@dataclass
class Record:
    group: str
    tick: int
    label: int
    primary: bool
    fit_window: bool
    scope: str
    values: np.ndarray
    q: np.ndarray
    enhanced_q: np.ndarray


def grid(raw):
    data=raw.loc[:,["ts","node",*CHANNELS]].copy()
    data["ts"]=data.ts.dt.ceil("10s")
    # Ties are right-closed by receipt time, and the last packet for a node is used.
    data=data.drop_duplicates(["ts","node"],keep="last")
    for ch in ("PM05_Room","PM10_Room","PM25_Room","UV_Room"):
        data.loc[data[ch].lt(0),ch]=np.nan
    data.loc[~data.Humidity_Room.between(0,100),"Humidity_Room"]=np.nan
    return data.set_index(["ts","node"]).sort_index()


def quality_features(block,baseline,delay):
    """Summarize trailing causal nodes/channels. A stale value cannot be used as fresh."""
    dims=(len(NODES),len(CHANNELS))
    n=np.isfinite(block).sum(axis=0)
    base_n=np.isfinite(baseline).sum(axis=0)
    available=(n>=3)&(base_n>=4)
    dv=np.full((*dims,len(FEATURES)),np.nan)
    q=np.zeros(dims)
    r=np.zeros(dims)
    for i,j in zip(*np.where(available)):
        valid=np.flatnonzero(np.isfinite(block[:,i,j]))
        age=len(block)-1-valid[-1]
        if age>2:
            continue
        past=baseline[:,i,j]
        past=past[np.isfinite(past)]
        origin=float(np.median(past))
        recent=block[valid,i,j]-origin
        noise=max(FLOORS[j],2.*float(np.median(np.abs(past-origin))))
        dv[i,j]=(np.median(recent),recent[-1],np.ptp(recent),
                 (recent[-1]-recent[0])/max(1,valid[-1]-valid[0]),
                 np.mean(np.abs(recent)>noise))
        q[i,j]=min(1.,n[i,j]/5.,base_n[i,j]/7.)
        r[i,j]=q[i,j]*(1.-.18*age)*(1.-.1*min(delay[valid[-1],i],3))
    merged=np.full((len(CHANNELS),len(FEATURES)),np.nan)
    ordinary=np.zeros(len(CHANNELS))
    weighted=np.zeros(len(CHANNELS))
    for j in range(len(CHANNELS)):
        supported=q[:,j]>0
        if supported.any():
            merged[j]=np.median(dv[supported,j],axis=0)
            ordinary[j]=float(np.median(q[supported,j]))
            weighted[j]=float(np.median(r[supported,j]))*min(1.,np.count_nonzero(supported)/3.)
    return merged,ordinary,weighted


def variant_packets(values,clock,reference,variant):
    """Apply a deterministic simulation to node packets before their arrival gate."""
    values=values.copy()
    t=((clock-reference).total_seconds()/10).astype(int).to_numpy()
    arrival=np.broadcast_to(np.arange(len(t))[:,None],(len(t),len(NODES))).copy()
    if variant in ("without_pm","combined"):
        values[:,:,[5,6,7]]=np.nan
    if variant=="without_combustion_gas":
        values[:,:,[2,3,4]]=np.nan
    if variant=="without_uv":
        values[:,:,8]=np.nan
    if variant=="without_voc":
        values[:,:,9]=np.nan
    if variant=="near_node_removed":
        values[:,0:2,:]=np.nan
    if variant=="single_far_node":
        values[:,[i for i in range(len(NODES)) if NODES[i]!="0012"],:]=np.nan
    if variant=="all_sensors_missing":
        values[:]=np.nan
    if variant in ("burst_loss","combined"):
        values[(t>=8)&(t<=12)]=np.nan
    if variant in ("delayed_reordered","combined"):
        arrival[(t>=5)&(t<=22),:]+=3
        arrival[(t>=10)&(t<=27)&(t%2==0),1::2]+=2
    if variant in ("duplicates","combined"):
        indices=np.flatnonzero((t>=5)&(t<=25)&(t%3==0))
        # The retransmission carries the same (source tick,node); keep first arrival.
        retry_arrival=arrival[indices]+2
        np.minimum.at(arrival,indices,retry_arrival)
    return values,arrival


def packet_duplicates(clock,reference):
    """Declare eligible source ticks for retransmission diagnostics."""
    steps=((clock-reference).total_seconds()/10).astype(int).to_numpy()
    return int(np.count_nonzero((steps>=5)&(steps<=25)&(steps%3==0)))*len(NODES)


def prepare_trial(data,labels,trial,variant):
    a=pd.Timestamp(trial["start_utc"])
    end=pd.Timestamp(trial["end_utc"])
    ref=pd.Timestamp(trial["reference_utc"])
    fire=trial["condition"]=="fire"
    # Defined from metadata only. Each trial owns all nodes and its full reserved raw interval.
    clock=pd.date_range(a-pd.Timedelta(seconds=180),min(end,ref+pd.Timedelta(seconds=300)),freq="10s")
    index=pd.MultiIndex.from_product([clock,NODES],names=["ts","node"])
    values=data.reindex(index).to_numpy(dtype=float).reshape((len(clock),len(NODES),len(CHANNELS)))
    values,arrival=variant_packets(values,clock,ref,variant)
    delay=arrival-np.arange(len(clock))[:,None]
    past_mask=(clock>=a-pd.Timedelta(seconds=180))&(clock<=a-pd.Timedelta(seconds=70))
    samples=labels.loc[labels.ts.between(a,end)]
    vote=majority(samples,"fire_label")
    phase=majority(samples,"progress_label")
    active=vote.eq("Fire") & ~phase.isin({"Ventilating","End_of_Experiment","Unknown","AMBIGUOUS"})
    specs=[]
    for i,stamp in enumerate(clock):
        if stamp<a-pd.Timedelta(seconds=50):
            continue
        bg=stamp<a
        target=(stamp-ref).total_seconds()
        if bg:
            scope="background"
            y=0
        elif not fire:
            scope="nuisance"
            y=0
        elif bool(active.get(stamp,False)):
            scope="curated_active"
            y=1
        else:
            scope="unverified_pre_or_post"
            y=-1
        primary=target==120 and y==int(fire)
        fit_window=(bg and (stamp-a).total_seconds() in (-40,-10)
                    or y==int(fire) and not bg and 30<=target<=180 and target%30==0)
        left=max(0,i-6)
        present=arrival[left:i+1]<=i
        recent=np.where(present[:,:,None],values[left:i+1],np.nan)
        past=np.where((arrival[past_mask]<=i)[:,:,None],values[past_mask],np.nan)
        features,q,enhanced=quality_features(recent,past,delay[left:i+1])
        specs.append(Record(trial["id"],int(target),y,primary,fit_window,scope,features,q,enhanced))
    if sum(r.primary for r in specs)!=1:
        raise ValueError(f"Locked trial endpoint is not supported for {trial['id']}")
    retry_count=packet_duplicates(clock,ref) if variant in ("duplicates","combined") else 0
    return specs,retry_count


def assert_no_footprint_overlap(trials):
    order=sorted(trials,key=lambda r:r["start_utc"])
    footprints=[]
    for trial in order:
        start=pd.Timestamp(trial["start_utc"])-pd.Timedelta(seconds=180)
        end=min(pd.Timestamp(trial["end_utc"]),pd.Timestamp(trial["reference_utc"])+pd.Timedelta(seconds=300))
        if footprints and start-STEP<=footprints[-1][1]:
            raise ValueError("Trial feature footprints share raw timestamps")
        footprints.append((start,end,trial["id"]))
    return footprints
