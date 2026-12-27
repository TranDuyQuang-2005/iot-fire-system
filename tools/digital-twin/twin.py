"""Offline Digital Twin runner. No network adapters or production configuration."""
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
import argparse
import csv
import hashlib
import json
import re
import subprocess
import time

ROOT = Path(__file__).resolve().parents[2]
DEVICE_ID = re.compile(r"SIM-[A-Za-z0-9][A-Za-z0-9_-]{0,48}")
FIRMWARE_FILES = ("firmware/src/main.cpp", "firmware/include/config.h",
                  "firmware/include/types.h", "firmware/include/durable_store.h")


def version():
    digest=hashlib.sha256()
    for name in FIRMWARE_FILES:
        digest.update((ROOT/name).read_bytes())
    return digest.hexdigest()


def as_scenario(raw):
    if isinstance(raw,list):
        return {"steps":raw}
    if "steps" not in raw and "input" in raw:
        return {"steps":raw["input"]}
    return raw


def read_scenario(path):
    content=path.read_text(encoding="utf-8-sig")
    if path.suffix.lower() in (".ndjson",".jsonl"):
        return {"steps":[json.loads(line) for line in content.splitlines() if line.strip()]}
    return as_scenario(json.loads(content))


@dataclass
class Scenario:
    steps: list = field(default_factory=list)
    end: int = 0
    sticky: dict = field(default_factory=dict)

    def append(self, item):
        item=dict(item)
        at=item.get("atMs")
        if not isinstance(at,int) or isinstance(at,bool) or at<0 or at>600_000:
            raise ValueError("atMs must be an integer from 0 to 600000")
        if self.steps and at<self.steps[-1]["atMs"]:
            raise ValueError("time must be nondecreasing")
        if "adc" in item and (not isinstance(item["adc"],int) or not 0<=item["adc"]<=4095):
            raise ValueError("ADC outside ESP32 range")
        if item.get("mqtt") is not None:
            item["wifi"]=item.pop("mqtt")
        if "stuck" in item:
            for sensor,value in item["stuck"].items():
                if sensor not in ("temperature","humidity","adc","flame"):
                    raise ValueError("unknown sensor")
                if value == "RELEASE":
                    self.sticky.pop(sensor,None)
                else:
                    self.sticky[sensor]=value
            item.pop("stuck")
        item.update(self.sticky)
        self.steps.append(item)
        self.end=max(at,self.end)


def scenario_setup(supplied):
    prepared=Scenario()
    for item in supplied["steps"]:
        prepared.append(item)
    prepared.end=max(prepared.end,int(supplied.get("untilMs",0)))
    if prepared.end>600_000:
        raise ValueError("scenario exceeds 10 minutes")
    return prepared


def call_host(executable,segment,nvs,offset,duration,device,ack):
    payload={"deviceId":device,"offsetMs":offset,"steps":segment,"untilMs":max(1,duration),
             "ackEvents":ack,"nvs":nvs}
    run=subprocess.run([str(executable)],input=json.dumps(payload,allow_nan=False),encoding="utf-8",
                       capture_output=True,check=False,timeout=35)
    if run.returncode:
        raise RuntimeError("firmware host failed: "+run.stderr.strip())
    return json.loads(run.stdout)


def transition_id(frame, transitions):
    if frame["before"]==frame["after"]:
        return None
    candidates=[t for t in transitions if t["from"]==frame["before"] and t["to"]==frame["after"]]
    if frame["after"]=="FIRE" and frame["guard"]["flameConfirmed"]:
        candidates=[t for t in candidates if "confirmed" in t["predicate_keys"]]
    if frame["after"]=="FIRE" and not frame["guard"]["flameConfirmed"]:
        if frame["guard"]["recoveredPumpFence"]:
            return "T034"
        candidates=[t for t in candidates if "risk_elapsed" in t["predicate_keys"]]
    return candidates[0]["id"] if len(candidates)==1 else None


def transitions_v2():
    with (ROOT/"docs/audit/phase-0b/RULE_BASELINE_V2.json").open(encoding="utf-8") as file:
        return json.load(file)["transitions"]


def run(executable, scenario, device="SIM-ESP32-001"):
    if not DEVICE_ID.fullmatch(device):
        raise ValueError("device identity must be SIM-<id>")
    prepared=scenario_setup(scenario)
    pending=[]
    segment_offset=0
    nvs={}
    rows=[]
    writes=0
    previous_inputs={}
    ack=bool(scenario.get("ackEvents",True))
    # Work in the simulated namespace. Native output cannot create a socket or send to MQTT.
    for change in [*prepared.steps,{"atMs":prepared.end,"finish":True}]:
        if change.get("reboot") or change.get("powerLoss") or change.get("finish"):
            block=call_host(executable,pending,nvs,segment_offset,change["atMs"]-segment_offset,device,ack)
            nvs=block["nvs"]; writes+=block["writes"]; rows.extend(block["frames"])
            segment_offset=change["atMs"]
            if change.get("finish"): break
            pending=[{"atMs":1,**previous_inputs}]
        incoming={k:v for k,v in change.items() if k not in ("reboot","powerLoss","atMs")}
        previous_inputs.update({k:v for k,v in incoming.items() if k in
                                ("temperature","humidity","adc","flame","wifi","publishSucceeds",
                                 "storageFault","pauseEnvironmentalSampling")})
        pending.append({"atMs":max(1,change["atMs"]-segment_offset),**incoming})
    seen=set()
    tally=Counter()
    transitions=transitions_v2()
    for row in rows:
        row["source"]="SIMULATED"
        row["deviceId"]=device
        row["ruleTraceId"]=transition_id(row,transitions)
        row["ruleId"]=next((r["rule_id"] for r in transitions if r["id"]==row["ruleTraceId"]),
                           "R137" if row["ruleTraceId"]=="T034" else None)
        row["sourceTimestampMs"]=row["atMs"]
        for frame in row["frames"]:
            datum=frame["payload"]
            datum["deviceId"]=device
            datum["source"]="SIMULATED"
            frame["topic"]="sim/device/"+device+"/"+frame["channel"]
            if "sourceEventId" in datum:
                # Explicit source ID in the journal is kept across simulated reboot.
                original=datum["sourceEventId"]
                occurrence=original.split(":",1)[-1]
                datum["sourceEventId"]=device+":"+occurrence
                if datum["sourceEventId"] in seen: tally["eventRetry"]+=1
                else: seen.add(datum["sourceEventId"])
    return {"schemaVersion":1,"source":"SIMULATED","ruleSourceSha256":version(),"deviceId":device,
            "logicalMs":prepared.end,"physicalOutputConfirmed":False,"nvsWrites":writes,
            "eventRetries":tally["eventRetry"],"timeline":rows}


def export(data, destination):
    destination.parent.mkdir(parents=True,exist_ok=True)
    if destination.suffix==".csv":
        keys=("source","deviceId","atMs","before","after","ruleTraceId","ruleId","mode","sensor","guard","timer","output","frames")
        with destination.open("w",encoding="utf-8",newline="") as f:
            writer=csv.DictWriter(f,fieldnames=keys,extrasaction="ignore")
            writer.writeheader()
            for row in data["timeline"]:
                writer.writerow({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(dict,list)) else v for k,v in row.items()})
    elif destination.suffix in (".ndjson",".jsonl"):
        destination.write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in data["timeline"]),encoding="utf-8")
    else:
        destination.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


def timeline(data,speed):
    previous=None
    for row in data["timeline"]:
        if previous is not None and speed>0:
            time.sleep(max(0,row["atMs"]-previous)/1000/speed)
        previous=row["atMs"]
        print(f'{row["atMs"]:7} {row["deviceId"]} {row["before"]:12} -> {row["after"]:12} '
              f'{row["ruleTraceId"] or "-":6} {row["ruleId"] or "-":6} {row["output"]}',flush=True)


def shell(executable,device):
    steps=[]; clock=0; speed=0; paused=False
    print("SIMULATED only. set <JSON> | step <ms> | run | pause | resume | reset | speed <x> | export <path> | quit")
    while True:
        try:
            command,_,arg=input("twin> ").strip().partition(" ")
            if command in ("quit","exit"): break
            if command=="set": steps.append({"atMs":clock,**json.loads(arg)})
            elif command=="step": clock+=int(arg)
            elif command=="speed": speed=max(0,float(arg))
            elif command=="pause": paused=True
            elif command=="resume": paused=False
            elif command=="reset": steps=[]; clock=0; paused=False
            elif command in ("run","export") and not paused:
                data=run(executable,{"steps":steps,"untilMs":clock},device)
                if command=="run": timeline(data,speed)
                else: export(data,Path(arg))
            elif paused: print("paused")
        except EOFError:
            break
        except (ValueError,RuntimeError,OSError) as error:
            print(error)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host",type=Path,required=True)
    parser.add_argument("--device",default="SIM-ESP32-001")
    parser.add_argument("--scenario",type=Path)
    parser.add_argument("--output",type=Path)
    parser.add_argument("--speed",type=float,default=0,help="0 means no playback delay")
    args=parser.parse_args()
    if args.scenario:
        result=run(args.host.resolve(),read_scenario(args.scenario),args.device)
        if args.output: export(result,args.output)
        else: timeline(result,args.speed)
    else:
        shell(args.host.resolve(),args.device)
