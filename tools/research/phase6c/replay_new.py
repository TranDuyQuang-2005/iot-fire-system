"""Project a new archived AUTO flame episode into the existing offline firmware host."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys

import pandas as pd

from incidents import dht_bad, sha, write_json

HERE = Path(__file__).resolve()
sys.path.insert(0,str(HERE.parents[1]/"phase6a"))
from replay import scenario, summarize, twin


def run(frames, annotations, host, out):
    out.mkdir(parents=True,exist_ok=True)
    items=json.loads(annotations.read_text(encoding="utf-8"))["incidents"]
    identified=next(r for r in items if r["incident_id"]=="I098")
    all_rows=pd.read_csv(frames)
    all_rows.ReceivedAt=pd.to_datetime(all_rows.ReceivedAt,utc=True,format="ISO8601")
    pad=pd.Timedelta(seconds=20)
    left=pd.Timestamp(identified["start"]["utc"])-pad
    right=pd.Timestamp(identified["end"]["utc"])+pad
    d=all_rows.loc[all_rows.ReceivedAt.between(left,right)].copy()
    d["dht_unusable"]=dht_bad(d)
    if (len(d)<6 or not d.Mode.eq("AUTO").all() or d.SystemState.iloc[0]!="NORMAL"
            or not d.FlameDetected.eq(True).any() or d.ReceivedAt.diff().dt.total_seconds().gt(30).any()):
        raise ValueError("Archived AUTO suppression episode failed replay prerequisites")
    baseline, offsets=scenario(d)
    no_dht, no_flame=deepcopy(baseline),deepcopy(baseline)
    for step in no_dht["steps"]:
        step.update(temperature=None,humidity=None)
    for step in no_flame["steps"]:
        step["flame"]=False
    results=[]
    for i,(key,fixture) in enumerate((("retained_auto_suppression",baseline),("simulated_missing_dht",no_dht),
                                      ("simulated_flame_stuck_false",no_flame))):
        name=f"SIM-P6C-AUTO-{i+1}"
        trace=twin.run(host,fixture,name)
        if trace!=twin.run(host,fixture,name):
            raise RuntimeError("Offline replay was not deterministic")
        report=summarize(key,"I098",d,trace,offsets)
        report["scope"]="Offline projection using receive timestamps and zero-order hold; virtual outputs only"
        report["simulated"]=True
        results.append(report)
        write_json(out/(key+"_INPUT_PRIVATE.json"),fixture)
        write_json(out/(key+"_TRACE_PRIVATE.json"),trace)
    write_json(out/"TWIN_REPLAY_METRICS.json",{"host_sha256":sha(host),
               "shared_firmware_fingerprint":twin.version(),"results":results})
    print(f"{len(results)} reproducible virtual scenarios on an archived AUTO suppression episode")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("frames","annotations","host","out"):
        parser.add_argument(f"--{name}",type=Path,required=True)
    args=parser.parse_args()
    run(args.frames,args.annotations,args.host.resolve(),args.out)
