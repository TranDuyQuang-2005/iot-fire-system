"""Verify research advisory isolation with simulated Rule V3 traces."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

from native import observation

HERE=Path(__file__).resolve()
sys.path.insert(0,str(HERE.parents[2]/"digital-twin"))
import twin


def signature(value):
    return sha256(json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()


def annotate(trace,advice):
    # Independent sidecar; the original serialized control trace is never mutated.
    return {"control_trace":trace,"advisory":advice}


def run(host,prior,out):
    prior_records=json.loads((prior/"TWIN_SAFETY_RESULTS.json").read_text(encoding="utf-8"))
    checks=0
    summary=[]
    inputs=[
        {"t":1.,"Temperature":np.nan,"Humidity":np.nan,"SmokeRaw":np.nan,"FlameDetected":None,
         "DhtOk":False,"DhtQuality":"STALE"},
        {"t":1.,"Temperature":27.,"Humidity":49.,"SmokeRaw":4095.,"FlameDetected":False,
         "DhtOk":True,"DhtQuality":"OK"},
        {"t":1.,"Temperature":26.,"Humidity":49.,"SmokeRaw":155.,"FlameDetected":True,
         "DhtOk":True,"DhtQuality":"OK"},
    ]
    advice=[observation([],row) for row in inputs]
    assert {a["advisory"] for a in advice}=={"UNKNOWN","SENSOR_RESPONSE"}
    # Inherited cutoff/RESET traces are checked by existing fingerprints without rerunning those scenarios.
    for record in prior_records:
        original=json.loads((prior/(record["scenario"]+".json")).read_text(encoding="utf-8"))
        assert signature(original)==record["trace_sha256"]
        for frame in original["timeline"]:
            for a in advice:
                assert signature(annotate(frame,a)["control_trace"])==signature(frame)
                checks+=1
        summary.append({"scenario":record["scenario"],"frames":len(original["timeline"]),
                        "control_trace_sha256":signature(original),"mode":"inherited Phase 5 host trace plus new advisory"})
    script={"steps":[{"atMs":0,"temperature":27.,"humidity":49.,"adc":4095,"flame":False,"wifi":True},
                     {"atMs":8000,"pauseEnvironmentalSampling":True,"wifi":False},
                     {"atMs":24000,"pauseEnvironmentalSampling":False},
                     {"atMs":32000,"wifi":True}],"untilMs":36000,"ackEvents":False}
    first=twin.run(host,script,"SIM-P8-STALE")
    scope=annotate(first,advice)
    second=twin.run(host,script,"SIM-P8-STALE")
    assert signature(scope["control_trace"])==signature(second)
    frames=first["timeline"]
    assert any(row["sensor"]["dhtFresh"] is False for row in frames)
    assert all(not row["output"]["pump"] for row in frames)
    summary.append({"scenario":"thermal_sensor_pause_plus_transport_failure","frames":len(frames),
                    "control_trace_sha256":signature(first),"mode":"new deterministic Phase 8 host simulation"})
    out.mkdir(parents=True,exist_ok=True)
    (out/"TWIN_ISOLATION.json").write_text(json.dumps({"advisory_checks_on_cutoff_and_reset":checks,
      "host_sha256":sha256(host.read_bytes()).hexdigest(),"shared_firmware_fingerprint":twin.version(),
      "results":summary,"parity":"host virtual clocks, sensor inputs and outputs only"},indent=2)+"\n",encoding="utf-8")
    (out/"NEW_HOST_TRACE.json").write_text(json.dumps(first,indent=2)+"\n",encoding="utf-8")
    print(f"Twin deterministic; {checks} inherited frame/advisory combinations verified")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("host","prior","out"):
        p.add_argument(f"--{name}",type=Path,required=True)
    a=p.parse_args()
    run(a.host.resolve(),a.prior,a.out)
