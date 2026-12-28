"""Exercise previously uncovered guards with the existing firmware C++ Twin."""

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys

from evaluate import write_csv, write_json
from transport import Record, simulate

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/"tools/research"))
sys.path.insert(0,str(ROOT/"tools/digital-twin"))

import twin
from integrate import SafetyObservation, compose


BASE={"temperature":25.,"humidity":50.,"adc":4095,"flame":False,"wifi":True}
CASES = {
    "normal_risk_then_flame_with_stale_dht_and_packet_failure": {
        "untilMs":18000,
        "steps":[(0,{}),(1950,{"adc":1100,"temperature":27.}),
                 (2500,{"wifi":False,"pauseEnvironmentalSampling":True,"flame":True}),
                 (5700,{"publishSucceeds":False}),(8600,{"flame":False}),
                 (11000,{"pauseEnvironmentalSampling":False,"adc":4095,"temperature":26.}),
                 (14500,{"wifi":True,"publishSucceeds":True})],
        "expected":["T004","T018"],
    },
    "hot_to_risk_then_warning": {
        "untilMs":10000,
        "steps":[(0,{"temperature":33.}),(1950,{"adc":1100,"temperature":35.}),
                 (3950,{"adc":1750,"temperature":35.}),(6150,{"adc":4095,"temperature":30.})],
        "expected":["T009","T021"],
    },
    "risk_to_hot_when_adc_clears": {
        "untilMs":9000,
        "steps":[(0,{"temperature":30.}),(1950,{"temperature":33.,"adc":1050}),
                 (3950,{"temperature":33.,"adc":4095})],
        "expected":["T004","T022"],
    },
    "risk_timer_then_fire_without_flame_and_relapse": {
        "untilMs":23500,
        "steps":[(0,{}),(1950,{"temperature":27.,"adc":1100}),(3950,{"temperature":29.}),
                 (5950,{"temperature":31.}),(7950,{"temperature":33.}),(9950,{"adc":4095}),
                 (10950,{"flame":True}),(12200,{"command":"RESET_ALARM","verifiedOnSite":False}),
                 (16950,{"flame":False,"temperature":28.})],
        "expected":["T019","T026","T031"],
    },
    "cutoff_reboot_storage_and_transport": {
        "untilMs":46500,
        "steps":[(0,{}),(1350,{"flame":True,"wifi":False}),(5600,{"storageFault":True}),
                 (10500,{"storageFault":False,"pauseEnvironmentalSampling":True}),(30800,{"reboot":True}),
                 (36000,{"flame":False,"adc":4095,"pauseEnvironmentalSampling":False}),
                 (39575,{"wifi":True,"publishSucceeds":False}),(41425,{"publishSucceeds":True})],
        "expected":[],
    },
}


def canonical(result):
    return json.dumps(result,sort_keys=True,separators=(",",":"),ensure_ascii=False)


def advisory_invariance(timeline):
    outcomes=0
    for row in timeline:
        output = row["output"]
        safety = SafetyObservation(row["after"],output["fan"],output["pump"],output["buzzer"])
        for score,gate in ((None,False),(.1,True),(.9,True)):
            projection=compose(safety,score,gate,.5)
            assert projection["rule_state"]==row["after"]
            assert all(projection["rule_output"][k]==output[k] for k in ("fan","pump","buzzer"))
            outcomes+=1
    return outcomes


def twin_records(device,timeline):
    records=[]
    for row in timeline:
        tick=int(row["atMs"]//1000)
        if row["before"]!=row["after"]:
            critical = row["after"] in ("FIRE","SUPPRESSING")
            records.append(Record(device,len(records),tick,critical,row))
        records.append(Record(device,len(records),tick,False,row))
    return records


def run(host,out):
    catalogue=json.loads((ROOT/"docs/audit/phase-0c/RULE_BASELINE_V3.json").read_text(encoding="utf8"))
    transitions = catalogue["transitions"]
    observed=defaultdict(list)
    stats,queues = [],[]
    for name,case in CASES.items():
        scenario = {"steps":[{"atMs":at,**(BASE if at==0 else {}),**patch} for at,patch in case["steps"]],
                    "ackEvents":False,"untilMs":case["untilMs"]}
        device="SIM-PHASE4-"+name[:20]
        trace=twin.run(host,scenario,device)
        same=twin.run(host,scenario,device)
        assert canonical(trace)==canonical(same)
        frames=trace["timeline"]
        guards=Counter()
        for row in frames:
            transition=twin.transition_id(row,transitions)
            if transition is not None:
                guards[transition]+=1
                observed[transition].append(name)
        misses=sorted(set(case["expected"])-guards.keys())
        stats.append({"scenario":name,"frames":len(frames),"changed_edges":sum(guards.values()),
                      "states":"|".join(sorted({r["after"] for r in frames})),
                      "observed_guards":"|".join(sorted(guards)),"expected_guards":"|".join(case["expected"]),
                      "missing_guards":"|".join(misses),"trace_reproducible":True,
                      "advisory_invariant_checks":advisory_invariance(frames),
                      "trace_sha256":sha256(canonical(trace).encode()).hexdigest(),
                      "read_only_scope":"SIMULATED"})
        write_json(out/(name+".json"),trace)
        records=twin_records(device,frames)
        for policy in ("durable_fifo","adaptive_reserved"):
            replay=simulate(records,policy,12,(2,17))
            queues.append({"scenario":name,**replay.metrics})
    coverage=[]
    for row in transitions:
        cid=row["id"]
        coverage.append({"id":cid,"from":row["from"],"to":row["to"],"kind":row["kind"],"rule":row["rule_id"],
                         "matched_host_guard_observations":len(observed[cid]),
                         "new_scenarios":"|".join(sorted(set(observed[cid]))),
                         "status":"OBSERVED_GUARD" if observed[cid] else "NOT_OBSERVED_IN_PHASE_4"})
    write_csv(out/"TWIN_COVERAGE_UPDATE.csv",coverage)
    write_csv(out/"INTEGRATED_FAULT_SCENARIOS.csv",stats)
    write_csv(out/"TWIN_QUEUE_REPLAY.csv",queues)
    print([(r["scenario"],r["frames"],r["missing_guards"]) for r in stats])
    if any(row["missing_guards"] for row in stats):
        raise AssertionError("A targeted firmware guard did not appear in its Twin scenario")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--host",required=True,type=Path)
    p.add_argument("--out",required=True,type=Path)
    a=p.parse_args()
    a.out.mkdir(exist_ok=True,parents=True)
    run(a.host.resolve(),a.out)
