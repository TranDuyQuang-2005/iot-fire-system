"""Build a thermal-only transfer benchmark with independent FR4019 test members."""

import csv
from dataclasses import dataclass, replace
import hashlib
from pathlib import Path
import sys

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import RobustScaler

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools/research"))
from hybrid import load as nist_runs


SEED = 50127
DEADLINE = 120
CONDITIONS = ("clean", "missing_humidity", "invalid_temp", "constant_humidity", "combined")
METHODS = ("thermal_proxy", "thermal_rf", "thermal_v5_analog", "phase5_selected")
# Same manufactured-home series, distinct workbooks from the four Phase 4 sources.
FR_CONDITIONS = {
    "mhn07": ("toast_open_window", 0), "mhn15": ("cigarettes", 0),
    "mhn32": ("pizza", 0), "mhn36": ("bacon_electric", 0),
    "mhn42": ("pu_foam_fan_on", 1), "mhn43": ("pu_foam_fan_off", 1),
    "mhn44": ("wood_blocks_fan_off", 1), "mhn46": ("cotton_wicks_fan_off", 1),
}
THERMAL = ("temperature_deg_c", "relative_humidity_percent")
FAMILIES = ("channel_fallback", "calibrated_fallback", "calibrated_temporal")
THRESHOLDS = tuple(np.round(np.arange(.25, .76, .05), 2))


@dataclass(frozen=True)
class Packet:
    sequence: int
    source_s: int
    arrival_s: int
    readings: tuple


@dataclass
class Trial:
    source: str
    run: str
    group: int
    condition: str
    label: int
    packets: list


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def development(path):
    return [Trial("nist_tn1947", name, group, name.split("G",1)[0], label,
                  [Packet(t,t,t,(vals[0],vals[1])) for t,vals in data])
            for name,group,label,data in nist_runs(path)]


def workbook_packets(path):
    import xlrd

    sheet = xlrd.open_workbook(path, on_demand=True).sheet_by_name("Instruments")
    header = [str(v).strip() for v in sheet.row_values(0)]
    columns = [header.index(name) for name in ("Time (s)", "T (deg C)", "Rel Humidity (%)")]
    result = []
    prev = -np.inf
    seen = set()
    for row in range(1,sheet.nrows):
        raw = [sheet.cell_value(row,i) for i in columns]
        t = raw[0]
        if not isinstance(t,(int,float)) or not np.isfinite(t):
            continue
        if t < prev:
            raise ValueError(f"Instruments clock reversed in {path.name}")
        prev = t
        if not 0 <= t <= DEADLINE:
            continue
        tick = int(np.ceil(t))
        values = tuple(float(v) if isinstance(v,(float,int)) and np.isfinite(v) else np.nan for v in raw[1:])
        if tick not in seen:
            result.append(Packet(tick,tick,tick,values))
            seen.add(tick)
    return result


def independent(directory):
    return [Trial("fr4019", name, 0, condition, label, workbook_packets(directory/(name+".xls")))
            for name,(condition,label) in FR_CONDITIONS.items()]


def fault(packets, condition):
    result=[]
    for packet in packets:
        t = packet.sequence
        temperature, humidity = packet.readings
        if condition=="combined" and 72 <= t <= 97:
            continue
        if condition in ("missing_humidity","combined") and t>=62:
            humidity=np.nan
        if condition=="constant_humidity" and t>=70:
            humidity=45.
        if condition=="invalid_temp" and t>=65:
            temperature=4095.
        source = t+9 if condition=="combined" and t>=70 and t%5==0 else t
        delay = 8 if condition=="combined" and t%7==0 else 0
        transformed=Packet(t,source,t+delay,(temperature,humidity))
        result.append(transformed)
        if condition=="combined" and t%6==0:
            result.append(replace(transformed,arrival_s=transformed.arrival_s+3))
    return result


def representation(packets, deadline):
    values={}
    seen=set()
    for packet in sorted(packets,key=lambda item:item.arrival_s):
        source,arrival=packet.source_s,packet.arrival_s
        if arrival>deadline or not 0<=source<=deadline or source>arrival+2 or packet.sequence in seen:
            continue
        seen.add(packet.sequence)
        values[source]=packet.readings
    seconds=np.array(sorted(values))
    measurements=np.array([values[t] for t in seconds]).reshape((-1,2))
    features=np.full((2,5),np.nan)
    quality=np.zeros(2)
    for col,(lower,upper,step) in enumerate(((-20,100,2.),(0,100,5.))):
        signal=measurements[:,col]
        valid=np.isfinite(signal)&(signal>=lower)&(signal<=upper)
        baseline=signal[valid&(seconds<20)]
        active=valid&(seconds>deadline-35)
        recent=signal[active]
        current_time=seconds[active]
        if len(baseline)<8 or len(recent)<8 or deadline-current_time[-1]>12:
            continue
        change=(recent-np.median(baseline))/step
        trend=(change[-1]-change[0])*30/max(1,current_time[-1]-current_time[0])
        features[col]=[np.median(change),change[-1],np.std(change),trend,np.mean(abs(change)>.2)]
        # Repeated bin values may be real quantized observations. Reservations require
        # continuous nonvariation over at least 23 ticks before dropping the channel.
        if np.ptp(recent)==0 and current_time[-1]-current_time[0]>=23:
            continue
        quality[col]=min(1.,len(recent)/26,len(baseline)/16)*(1-(deadline-current_time[-1])/35)
    return np.clip(features,-25,25),quality


def classifier():
    return make_pipeline(RobustScaler(), LogisticRegression(C=.4,class_weight="balanced",
                                                               random_state=SEED,max_iter=1000))


def proba(model, data):
    return float(model.predict_proba(np.asarray(data).reshape(1,-1))[0,1])


def fit(trials):
    observations=[representation(t.packets,DEADLINE)[0] for t in trials]
    x=np.array(observations)
    y=np.array([t.label for t in trials])
    x_filled=np.nan_to_num(x,nan=0.)
    rf=RandomForestClassifier(n_estimators=64,max_depth=4,min_samples_leaf=2,random_state=SEED,
                              class_weight="balanced",n_jobs=1).fit(x_filled.reshape(len(y),-1),y)
    experts=[classifier().fit(x_filled[:,col],y) for col in range(2)]
    limits=np.maximum(.15,np.quantile(np.abs(x_filled[y==0,:,0]),.9,axis=0))
    return {"rf":rf,"experts":experts,"limits":limits}


def estimates(model,packets,deadline):
    features,quality=representation(packets,deadline)
    valid=np.isfinite(features).all(axis=1)
    active=valid & (quality>=.4)
    if not valid.any():
        return None,None,None,0.
    magnitudes=abs(features[:,0])/model["limits"]
    proxy_risk=float(np.max(magnitudes[valid]))
    proxy_score=proxy_risk/(1+proxy_risk)
    rf=proba(model["rf"],np.nan_to_num(features,nan=0.))
    if not active.any():
        return proxy_score,rf,None,0.
    experts=[proba(model["experts"][col],features[col]) for col in np.flatnonzero(active)]
    base_risk=float(np.max(magnitudes[active]))
    baseline=.82*float(np.average(experts,weights=quality[active]))+.18*base_risk/(1+base_risk)
    confidence=float(np.mean(quality[active]))*(.67 if sum(active)==1 else 1.)
    return proxy_score,rf,baseline,confidence


def raw_scores(model,packets,deadline=DEADLINE):
    proxy,rf,v5,confidence=estimates(model,packets,deadline)
    previous,previous_quality=estimates(model,packets,deadline-30)[2:]
    return {"thermal_proxy":(proxy,1. if proxy is not None else 0.),
            "thermal_rf":(rf,1. if rf is not None else 0.),
            "thermal_v5_analog":(v5,confidence),
            "channel_fallback":(v5,confidence),
            "previous":(previous,previous_quality)}


def candidates(model, raw):
    v5,quality=raw["channel_fallback"]
    earlier,earlier_quality=raw["previous"]
    calibrated=proba(model["calibrator"],[v5]) if v5 is not None else None
    smoothed=calibrated
    if calibrated is not None and earlier is not None and earlier_quality>=.35:
        smoothed=.65*calibrated+.35*proba(model["calibrator"],[earlier])
    return {**raw,"calibrated_fallback":(calibrated,quality),"calibrated_temporal":(smoothed,quality)}


def decision(score, threshold, confidence=1., floor=0.):
    if score is None or confidence<floor:
        return "UNKNOWN"
    return "ALERT" if score>=threshold else "NO_ALERT"


def choose(model,calibration,valid):
    cal=[(t.label,raw_scores(model,t.packets)["channel_fallback"][0]) for t in calibration]
    cal=[pair for pair in cal if pair[1] is not None]
    model["calibrator"]=LogisticRegression(C=4,random_state=SEED).fit(
        [[value] for _,value in cal],[label for label,_ in cal])
    scored=[(t.label,condition,candidates(model,raw_scores(model,fault(t.packets,condition))))
            for t in valid for condition in CONDITIONS]
    grid=[]
    for name in (*METHODS[:3],*FAMILIES):
        for threshold in THRESHOLDS:
            floors=(.0,.40,.55) if name in FAMILIES else (.0,)
            for floor in floors:
                costs, metrics=[],{}
                for condition in CONDITIONS:
                    counts=dict(tp=0,fp=0,fn=0,unknown=0)
                    for label,case,estimates_ in scored:
                        if case!=condition:
                            continue
                        score,quality=estimates_[name]
                        prediction=decision(score,threshold,quality,floor)
                        counts["tp"]+=label and prediction=="ALERT"
                        counts["fp"]+=not label and prediction=="ALERT"
                        counts["fn"]+=label and prediction!="ALERT"
                        counts["unknown"]+=prediction=="UNKNOWN"
                    cost=3*counts["fn"]+counts["fp"]+.5*counts["unknown"]
                    costs.append(cost*(.5 if condition=="clean" else .125))
                    metrics.update({f"{condition}_{key}":value for key,value in counts.items()})
                grid.append({"method":name,"threshold":float(threshold),"quality_floor":floor,
                             "weighted_cost":sum(costs),**metrics})
    def rank(row):
        choices=(*METHODS[:3],*FAMILIES)
        return (row["weighted_cost"],row["clean_fn"],row["clean_fp"],row["combined_unknown"],
                choices.index(row["method"]),-row["threshold"],row["quality_floor"])
    choices={name:min((row for row in grid if row["method"]==name),key=rank) for name in METHODS[:3]}
    choices["phase5_selected"]=min((row for row in grid if row["method"] in FAMILIES),key=rank)
    model["choices"]=choices
    return grid


def predictions(model,trial,variant,packets,deadline=DEADLINE):
    options=candidates(model,raw_scores(model,packets,deadline))
    for method,config in model["choices"].items():
        score,quality=options[config["method"]]
        status=decision(score,config["threshold"],quality,config["quality_floor"])
        yield {"domain":trial.source,"run":trial.run,"condition":trial.condition,"variant":variant,
               "method":method,"label":trial.label,"score":score,"confidence":quality,"decision":status}
