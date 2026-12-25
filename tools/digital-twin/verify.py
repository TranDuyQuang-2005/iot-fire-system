import argparse
from pathlib import Path
import json
import twin

def validate(host: Path):
    # Control, state, outage, reset, reboot and retained-event replay in one scenario.
    spec={"untilMs":53000,"ackEvents":False,"steps":[
        {"atMs":0,"temperature":31.9,"humidity":55,"adc":3000,"flame":False},
        {"atMs":2200,"temperature":32},
        {"atMs":4200,"temperature":30},
        {"atMs":4600,"flame":True},
        {"atMs":8200,"wifi":False},
        {"atMs":39200,"reboot":True,"wifi":False},
        {"atMs":42200,"wifi":True},
        {"atMs":44500,"flame":False},
        {"atMs":48400,"command":"RESET_ALARM","verifiedOnSite":False},
        {"atMs":50000,"command":"RESET_ALARM","verifiedOnSite":True},
    ]}
    one=twin.run(host,spec,"SIM-verify")
    two=twin.run(host,spec,"SIM-verify")
    assert one==two
    rows=one["timeline"]
    states={r["after"] for r in rows}
    assert {"NORMAL","HOT","FIRE","SUPPRESSING","POST_FIRE"}<=states,states
    assert any(r["output"].get("limitReason")=="PUMP_MAX_RUNTIME" for r in rows)
    assert any(r["output"].get("limitReason")=="PUMP_REBOOT_HOLD" and not r["output"]["pump"] for r in rows)
    assert any(r["epoch"]==2 for r in rows)
    wire=[f for row in rows for f in row["frames"]]
    assert all(f["topic"].startswith("sim/device/SIM-verify/") for f in wire)
    assert any(f["payload"].get("historical") for f in wire if f["channel"]=="event")
    assert any(f["channel"]=="command-response" and f["payload"].get("status")=="APPLIED" for f in wire)
    assert any(f["payload"].get("reason")=="RESET_VERIFICATION_REQUIRED" for f in wire)
    print("PASS TWIN replay deterministic, cooling/fire/cutoff/reboot/reset, namespaces")

    risk={"untilMs":15000,"steps":[{"atMs":0,"temperature":25,"adc":4095},
      {"atMs":2300,"adc":1700},{"atMs":4100,"adc":1290,"temperature":26},
      {"atMs":6000,"temperature":28},{"atMs":8000,"temperature":30},
      {"atMs":10000,"temperature":32},{"atMs":12000,"temperature":34},{"atMs":12500,"temperature":None}]}
    case=twin.run(host,risk)
    assert {"WARNING","HIGH_RISK","FIRE"}<={r["after"] for r in case["timeline"]}
    assert any(not r["sensor"]["dhtOk"] for r in case["timeline"])
    print("PASS TWIN warning/high-risk/fire and invalid DHT")

    stale=twin.run(host,{"untilMs":20000,"steps":[
        {"atMs":0,"temperature":26,"adc":3000},
        {"atMs":2500,"flame":True},
        {"atMs":6000,"flame":False},
        {"atMs":11250,"pauseEnvironmentalSampling":True},
        {"atMs":15200,"command":"RESET_ALARM","verifiedOnSite":True},
        {"atMs":16800,"flame":True},
    ]})
    assert any(r["sensor"].get("dhtFresh") is False and r["sensor"]["dhtOk"]
               for r in stale["timeline"])
    assert any(frame["payload"].get("reason")=="RESET_DHT_STALE"
               for row in stale["timeline"] for frame in row["frames"])
    assert any(row["before"]=="POST_FIRE" and row["after"]=="FIRE"
               for row in stale["timeline"])
    print("PASS TWIN stale environmental sample blocks RESET and fast flame can reignite")

    parity_spec={"untilMs":6000,"steps":[{"atMs":0,"temperature":25},{"atMs":2350,"temperature":32},{"atMs":4000,"temperature":30}]}
    scenario=twin.scenario_setup(parity_spec)
    native=twin.call_host(host,[{"atMs":max(1,p["atMs"]),**{k:v for k,v in p.items() if k!="atMs"}}
                                for p in scenario.steps],{},0,6000,"SIM-parity",True)
    rendered=twin.run(host,parity_spec,"SIM-parity")
    native_signatures=[(r["atMs"],r["before"],r["after"],r["output"]) for r in native["frames"]]
    twin_signatures=[(r["atMs"],r["before"],r["after"],r["output"]) for r in rendered["timeline"]]
    assert native_signatures==twin_signatures
    print(f"PASS TWIN adapter parity on {len(twin_signatures)} timestamps (state, timing, actuator)")
    try: twin.run(host,{"steps":[]},"ESP32_001")
    except ValueError: print("PASS TWIN real-device namespace denied")
    else: raise AssertionError("real-device identifier accepted")
    return one,case,rendered,stale

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--host",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    for name,trace in zip(("incident","risk","parity","stale"),validate(args.host.resolve())):
        twin.export(trace,args.out/(name+".json"))
        if name=="incident": twin.export(trace,args.out/(name+".csv"))
