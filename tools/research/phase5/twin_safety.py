"""Phase 5 reset and cutoff invariants measured on the unmodified C++ host."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

from cross_domain import ROOT, decision
from evaluate_legacy import legacy

sys.path.insert(0,str(ROOT/"tools/digital-twin"))
import twin


BASE = {"temperature":25.,"humidity":48.,"adc":4095,"flame":False,"wifi":True}
SCENARIOS = {
    "cutoff_during_held_flame_and_wan_loss": (
        42000, [(0,{}),(1100,{"flame":True}),(7300,{"wifi":False}),
                (9400,{"pauseEnvironmentalSampling":True}),(28700,{"storageFault":True}),
                (32000,{"storageFault":False}),(36100,{"wifi":True,"publishSucceeds":False}),
                (39000,{"publishSucceeds":True})]),
    "reset_interlock_stale_then_unverified_then_verified": (
        25500, [(0,{}),(1000,{"flame":True}),(5400,{"flame":False}),
                (10750,{"pauseEnvironmentalSampling":True}),
                (19050,{"command":"RESET_ALARM","commandId":"p5-stale","verifiedOnSite":True}),
                (20500,{"pauseEnvironmentalSampling":False}),
                (22650,{"command":"RESET_ALARM","commandId":"p5-unverified","verifiedOnSite":False}),
                (23050,{"command":"RESET_ALARM","commandId":"p5-verified","verifiedOnSite":True})])
}


def canonical(obj):
    return json.dumps(obj,ensure_ascii=False,separators=(",",":"),sort_keys=True)


def fingerprint(obj):
    return hashlib.sha256(canonical(obj).encode()).hexdigest()


def project(frame,score,confidence):
    advisory=decision(score,.5,confidence,.35)
    return {"frame":frame,"advisory":advisory}


def invariant_checks(timeline):
    count=0
    for frame in timeline:
        reference=fingerprint(frame)
        for score,confidence,expected in ((None,0.,"UNKNOWN"),(.1,1.,"NO_ALERT"),
                                         (.9,1.,"ALERT"),(.9,.2,"UNKNOWN")):
            view=project(frame,score,confidence)
            assert view["advisory"]==expected and fingerprint(view["frame"])==reference
            count+=1
    return count


def cutoff(timeline):
    started=next(r for r in timeline if r["output"]["pump"])
    stopped=next(r for r in timeline if r["atMs"]>started["atMs"] and not r["output"]["pump"])
    span=stopped["atMs"]-started["atMs"]
    assert 30000 <= span <= 30020 and stopped["guard"]["flameConfirmed"]
    assert stopped["output"]["pumpLimited"] and all(not r["output"]["pump"]
             for r in timeline if r["atMs"]>=stopped["atMs"])
    return {"pump_on_at_ms":started["atMs"],"pump_off_at_ms":stopped["atMs"],
            "virtual_on_duration_ms":span,"still_flame_confirmed":True,
            "host_limit_reason":stopped["output"].get("limitReason")}


def reset_interlock(timeline):
    def after(ms):
        return next(r for r in timeline if r["atMs"]>=ms)
    stale,unverified,verified=[after(t) for t in (19050,22650,23050)]
    assert stale["after"]=="POST_FIRE" and stale["sensor"]["dhtFresh"] is False and not stale["guard"]["canReset"]
    assert unverified["after"]=="POST_FIRE" and unverified["guard"]["canReset"] and not unverified["guard"]["resetPending"]
    result=next(r for r in timeline if r["after"]=="NORMAL" and r["before"]=="POST_FIRE")
    assert result["atMs"]>=verified["atMs"] and result["guard"]["canReset"]
    replies={item["payload"]["commandId"]:item["payload"] for row in timeline for item in row["frames"]
             if item["channel"]=="command-response" and "commandId" in item["payload"]}
    assert replies["p5-stale"]["reason"]=="RESET_DHT_STALE"
    assert replies["p5-unverified"]["reason"]=="RESET_VERIFICATION_REQUIRED"
    assert not replies["p5-verified"].get("reason")
    return {"stale_state":stale["after"],"stale_dht_age_ms":stale["sensor"]["dhtAgeMs"],
            "unverified_state":unverified["after"],"verified_reset_state":result["after"],
            "verified_transition_ms":result["atMs"],"after_verified_outputs":result["output"],
            "command_responses":replies}


def main(host,out):
    results=[]
    catalogue=json.loads((ROOT/"docs/audit/phase-0c/RULE_BASELINE_V3.json").read_text(encoding="utf8"))["transitions"]
    by_scenario={}
    for i,(name,(until,steps)) in enumerate(SCENARIOS.items()):
        script={"untilMs":until,"ackEvents":False,
                "steps":[{"atMs":at,**(BASE if at==0 else {}),**patch} for at,patch in steps]}
        device="SIM-P5-"+str(i+1)
        trace=twin.run(host,script,device)
        assert fingerprint(trace)==fingerprint(twin.run(host,script,device))
        frames=trace["timeline"]
        check=cutoff(frames) if i==0 else reset_interlock(frames)
        by_scenario[name]=Counter(twin.transition_id(r,catalogue) for r in frames)
        results.append({"scenario":name,"trace_sha256":fingerprint(trace),"frames":len(frames),
                        "advisory_invariance_checks":invariant_checks(frames),"guard_assertions":check,
                        "scope":"C++ host, virtual I/O and clock"})
        legacy.write_json(out/(name+".json"),trace)
    legacy.write_json(out/"TWIN_SAFETY_RESULTS.json",results)
    coverage=[{"id":entry["id"],"from":entry["from"],"to":entry["to"],"rule":entry["rule_id"],
               "matched_in_phase5":sum(counts[entry["id"]] for counts in by_scenario.values()),
               "scenarios":"|".join(name for name,counts in by_scenario.items() if counts[entry["id"]]),
               "physical_validation":"BLOCKED"} for entry in catalogue]
    legacy.write_csv(out/"TWIN_COVERAGE_UPDATE.csv",coverage)
    print([(r["scenario"],r["frames"],r["advisory_invariance_checks"]) for r in results])


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    main(args.host.resolve(),args.out)
