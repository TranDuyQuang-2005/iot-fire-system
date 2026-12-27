"""Controlled transition coverage and host-to-Twin parity on the current firmware."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
from time import perf_counter

from hybrid import csv_out

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"tools/digital-twin"))
import twin

BASE={"temperature":25,"humidity":50,"adc":4095,"flame":False,"wifi":True}
SCENARIOS={
    "hot_lower_boundary": (11000,[(0,{"temperature":31.99}),(2300,{"temperature":32}),
        (4500,{"temperature":30.01}),(6800,{"temperature":30})]),
    "hot_and_gas_priority": (13500,[(0,{"temperature":32.0}),(2350,{"adc":1900}),
        (4550,{"adc":2900}),(6750,{"adc":1900}),(8950,{"adc":2900,"temperature":29})]),
    "flame_over_hot_and_invalid_dht": (17000,[(0,{"temperature":33.}),(2400,{"flame":True,"temperature":None}),
        (8500,{"flame":False,"temperature":25}),(14000,{"command":"RESET_ALARM","verifiedOnSite":True})]),
    "warning_then_flame": (11000,[(0,{"adc":1800}),(4200,{"flame":True})]),
    "risk_clear_then_attack_free_replay": (16000,[(0,{}),(2100,{"adc":1750}),
        (4200,{"adc":1200,"temperature":29}),(6400,{"adc":1200,"temperature":31}),
        (8600,{"adc":3600,"temperature":31}),(10800,{"adc":4095,"temperature":28})]),
    "reboot_during_network_outage": (49000,[(0,{}),(2400,{"flame":True}),
        (5200,{"wifi":False}),(37000,{"reboot":True,"wifi":False}),
        (42200,{"wifi":True}),(44500,{"flame":False})]),
}


def steps(items):
    return [{"atMs":at,**(BASE if at==0 else {}),**values} for at,values in items]


def canonical(data):
    return json.dumps(data,sort_keys=True,separators=(",",":"),ensure_ascii=False)


def edge(row):
    return row["before"],row["after"]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--host",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    source=json.loads((ROOT/"docs/audit/phase-0c/RULE_BASELINE_V3.json").read_text(encoding="utf-8"))
    catalog=source["transitions"]
    checks=[]
    observed=Counter()
    for name,(horizon,changes) in SCENARIOS.items():
        scenario={"steps":steps(changes),"untilMs":horizon,"ackEvents":False}
        device="SIM-"+name[:26]
        started=perf_counter()
        result=twin.run(args.host.resolve(),scenario,device)
        elapsed=perf_counter()-started
        repeat=twin.run(args.host.resolve(),scenario,device)
        assert canonical(result)==canonical(repeat)
        timeline=result["timeline"]
        for row in timeline:
            if row["before"]!=row["after"]:
                observed[edge(row)]+=1
        direct=None
        # Compare the adapter to direct host only where direct execution has identical segmentation.
        if not any(x.get("reboot") for x in scenario["steps"]):
            prepared=twin.scenario_setup(scenario)
            native=[{**x,"atMs":max(1,x["atMs"])} for x in prepared.steps]
            baseline=twin.call_host(args.host.resolve(),native,{},0,horizon,device,False)["frames"]
            fields=("atMs","before","after","output")
            direct=sum(all(a[k]==b[k] for k in fields) for a,b in zip(baseline,timeline))
            assert direct==len(timeline)==len(baseline)
        checks.append({"case":name,"virtual_ms":horizon,"timeline_rows":len(timeline),
                       "states":"/".join(sorted({r["after"] for r in timeline})),
                       "transition_count":sum(r["before"]!=r["after"] for r in timeline),
                       "direct_host_matches":direct,"repeat_deterministic":True,
                       "host_elapsed_ms":elapsed*1000,"virtual_seconds_per_host_second":horizon/1000/elapsed,
                       "trace_sha256":hashlib.sha256(canonical(result).encode()).hexdigest()})
        (args.out/(name+".json")).write_text(canonical(result)+"\n",encoding="utf-8")
    coverage=[]
    for entry in catalog:
        pair=(entry["from"],entry["to"])
        duplicate=sum((item["from"],item["to"])==pair for item in catalog)>1
        change=pair[0] not in (pair[1],"BOOT")
        hit=observed[pair]>0 and change
        coverage.append({"id":entry["id"],"from":pair[0],"to":pair[1],"edge_instances":observed[pair],
                         "result":("AMBIGUOUS_GUARD" if duplicate else "EDGE_OBSERVED") if hit else
                         ("NOT_COUNTED_HOLD_OR_BOOT" if not change else "NOT_OBSERVED")})
    csv_out(args.out/"TWIN_METRICS.csv",checks)
    csv_out(args.out/"TWIN_COVERAGE_MATRIX.csv",coverage)
    print(len(checks),"new deterministic scenarios",len(observed),"unique changed edges")


if __name__=="__main__":
    main()
