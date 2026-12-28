"""Offline projection of shared Mendeley T/RH channels onto the existing C++ Twin."""
import argparse
import json
from pathlib import Path
import sys

import pandas as pd

from audit import file_digest,dump
from benchmark import read_raw_subset,verify_source


HERE=Path(__file__).resolve()
sys.path.insert(0,str(HERE.parents[2]/"digital-twin"))
import twin


def replay(dataset,trials,host,out):
    out.mkdir(parents=True,exist_ok=True)
    records=json.loads(trials.read_text(encoding="utf-8"))
    examples=[]
    for item in (x for x in records if x["id"] in ("Wood-E2","Hairspray-E0")):
        ref=pd.Timestamp(item["reference_utc"])
        start,end=ref-pd.Timedelta(seconds=60),ref+pd.Timedelta(seconds=180)
        frame=read_raw_subset(verify_source(dataset),[(start,end,item["id"])]).reset_index()
        for node in ("0009","0012"):
            subset=frame.loc[frame.node.eq(node)&frame.ts.between(start,end)].dropna(
                subset=["Temperature_Room","Humidity_Room"])
            steps=[{"atMs":int((sample.ts-start).total_seconds()*1000),
                    "temperature":float(sample.Temperature_Room),"humidity":float(sample.Humidity_Room),
                    "adc":4095,"flame":False,"wifi":True} for sample in subset.itertuples()]
            if len(steps)<10:
                raise ValueError("Insufficient native thermal support for virtual replay")
            identifier=f"{item['id']}-{node}"
            plan={"steps":steps,"untilMs":242000,"ackEvents":False}
            sid=f"SIM-P7-{identifier}"
            first=twin.run(host,plan,sid)
            if first!=twin.run(host,plan,sid):
                raise ValueError("Twin replay should be deterministic")
            states=sorted({r["after"] for r in first["timeline"]})
            examples.append({"trial":item["id"],"node":node,"thermal_samples":len(steps),
                             "virtual_states":states,"host_frames":len(first["timeline"]),
                             "min_temperature_C":min(s["temperature"] for s in steps),
                             "max_temperature_C":max(s["temperature"] for s in steps)})
            dump(out/(identifier+"_INPUT.json"),plan)
            dump(out/(identifier+"_TRACE.json"),first)
    if len(examples)!=4:
        raise ValueError("Expected two trial conditions by two positions")
    dump(out/"MEND_TWIN_REPLAY.json",{"host_sha256":file_digest(host),
         "shared_firmware_fingerprint":twin.version(),"examples":examples,
         "scope":"Thermal-only projection; simulated neutral ADC and Flame; no physical actuation."})
    print(f"{len(examples)} deterministic thermal-only Twin projections")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("dataset","trials","host","out"):
        p.add_argument(f"--{name}",type=Path,required=True)
    a=p.parse_args()
    replay(a.dataset,a.trials,a.host.resolve(),a.out)
