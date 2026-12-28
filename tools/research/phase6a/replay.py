"""Replay two recovered sensor conditions through unmodified firmware C++ on a host."""

import argparse
from bisect import bisect_right
import json
from pathlib import Path
import sys

import pandas as pd

from benchmark import read_dataset
from export_history import json_write


ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/"tools/digital-twin"))
import twin

OUTPUT={"FanOn":"fan","PumpOn":"pump","BuzzerOn":"buzzer"}
DELAYS=(50,2100)


def recover_windows(data,incident_catalog):
    gas=incident_catalog.loc[incident_catalog.user_gas_confirmation]
    flame=incident_catalog.loc[incident_catalog.family.eq("safety_fire")&incident_catalog.window_30s_rows.ge(6)]
    selections=[]
    for kind,pool in (("owner_gas",gas),("historical_flame_flag",flame)):
        for incident in pool.itertuples():
            left=incident.start_utc-pd.Timedelta(seconds=35)
            right=incident.end_utc+pd.Timedelta(seconds=35)
            sample=data.loc[data.ReceivedAt.between(left,right)].copy()
            if (len(sample)<6 or sample.research_session.nunique()!=1 or not sample.Mode.eq("AUTO").all()
                    or not sample.iloc[0].SystemState=="NORMAL" or sample.receive_gap_s.iloc[1:].gt(30).any()
                    or sample[["Temperature","Humidity","SmokeRaw","FlameDetected"]].isna().any().any()):
                continue
            if kind=="historical_flame_flag" and not sample.FlameDetected.eq(True).any():
                continue
            selections.append((kind,incident.incident,sample))
            break
    return selections


def scenario(frame):
    offsets=(frame.ReceivedAt-frame.ReceivedAt.iloc[0]).dt.total_seconds()*1000
    steps=[]
    for offset,row in zip(offsets,frame.itertuples()):
        if row.dht_unusable:
            temperature=humidity=None
        else:
            temperature,humidity=float(row.Temperature),float(row.Humidity)
        steps.append({"atMs":round(offset),"temperature":temperature,"humidity":humidity,
                      "adc":int(row.SmokeRaw),"flame":bool(row.FlameDetected),"wifi":True})
    return {"steps":steps,"untilMs":steps[-1]["atMs"]+2300,"ackEvents":False},list(offsets.round().astype(int))


def summarize(kind,identifier,original,replay,offsets):
    stamps=[row["atMs"] for row in replay["timeline"]]
    result={"scenario":kind,"incident":identifier,"retained_frames":len(original),
            "host_frames":len(stamps),"virtual_input":"received times and zero-order hold between retained samples",
            "host_states":sorted({row["after"] for row in replay["timeline"]}),
            "observed_states":sorted(set(original.SystemState)),"alignments":[]}
    for tolerance in DELAYS:
        selected=[]
        for at, row in zip(offsets,original.itertuples()):
            idx=bisect_right(stamps,at+tolerance)-1
            if idx>=0:
                selected.append((row,replay["timeline"][idx]))
        result["alignments"].append({"read_at_plus_ms":tolerance,"compared":len(selected),
                    "state_matches":sum(row.SystemState==step["after"] for row,step in selected),
                    **{f"{key}_matches":sum(bool(getattr(row,key))==step["output"][field] for row,step in selected)
                       for key,field in OUTPUT.items()}})
    return result


def run(dataset,catalog,host,output):
    data=read_dataset(dataset)
    incidents=pd.read_csv(catalog)
    for attr in ("start_utc","end_utc"):
        incidents[attr]=pd.to_datetime(incidents[attr],format="ISO8601",utc=True)
    choices=recover_windows(data,incidents)
    if len(choices)!=2:
        raise ValueError("Expected one isolated gas and one AUTO flame-observed replay candidate")
    reports=[]
    for i,(kind,identifier,frame) in enumerate(choices,1):
        fixture,offsets=scenario(frame)
        result=twin.run(host,fixture,f"SIM-P6A-{i}")
        repeated=twin.run(host,fixture,f"SIM-P6A-{i}")
        if result!=repeated:
            raise ValueError("Non-deterministic host replay")
        report=summarize(kind,identifier,frame,result,offsets)
        if kind=="owner_gas" and "WARNING" not in report["host_states"]:
            raise AssertionError("Host replay did not exercise the gas warning condition")
        report["simulated"]=True
        report["scope"]="Host projection only: no device sampling clock, exact prehistory or command acknowledgements"
        json_write(output/(kind+"_INPUT_PRIVATE.json"),fixture)
        json_write(output/(kind+"_TRACE_PRIVATE.json"),result)
        reports.append(report)
    json_write(output/"TWIN_REPLAY_METRICS.json",reports)
    print("Replayed",len(reports),"private historical traces on host")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dataset",type=Path,required=True)
    p.add_argument("--catalog",type=Path,required=True)
    p.add_argument("--host",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(exist_ok=True,parents=True)
    run(a.dataset,a.catalog,a.host.resolve(),a.out)
