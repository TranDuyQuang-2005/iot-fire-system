"""An Tâm native research advisory. Never emits commands or mutates Rule V3."""
import argparse
from collections import deque
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
import pandas as pd


NATIVE_INPUT_SHA="52396767ff0a7d7276cc8754f04b5684d566fb2e2e55fc649e443f6c9aafb02d"
INPUTS=("Temperature","Humidity","SmokeRaw","FlameDetected")
HISTORY_S=90
MAX_HISTORY=96
GAP_S=35.
DROP_FLOOR=1000
LOW_ADC=2000


def observation(history,current):
    good_dht=(current["DhtOk"] is True and current["DhtQuality"] not in ("INVALID","MISSING","STALE")
               and np.isfinite(current["Temperature"]) and 0<=current["Humidity"]<=100)
    ao=current["SmokeRaw"]
    ao_ok=np.isfinite(ao) and 0<=ao<=4095 and not current.get("explicit_adc_fault",False)
    prior=list(history)
    baseline=[r["SmokeRaw"] for r in prior
              if np.isfinite(r["SmokeRaw"]) and 0<=r["SmokeRaw"]<=4095 and not r.get("explicit_adc_fault",False)]
    base=float(np.median(baseline)) if len(baseline)>=3 else None
    gas_evidence=ao_ok and base is not None
    near=prior[-1] if prior else None
    dt=(current["t"]-near["t"]) if near is not None else 0.
    short=0<dt<=GAP_S
    prev_ao=near["SmokeRaw"] if near else np.nan
    prior_low=[]
    for row in reversed(prior):
        x=row["SmokeRaw"]
        if not np.isfinite(x) or not 0<=x<=LOW_ADC or row.get("explicit_adc_fault",False):
            break
        if prior_low and prior_low[-1]["t"]-row["t"]>GAP_S or not prior_low and current["t"]-row["t"]>GAP_S:
            break
        prior_low.append(row)
    flame=current["FlameDetected"]
    flame_known=isinstance(flame,(bool,np.bool_))
    rate_ok=short and near["DhtOk"] is True and near["DhtQuality"] not in ("INVALID","MISSING","STALE")
    both_temp=rate_ok and good_dht and np.isfinite(near["Temperature"]) and np.isfinite(near["Humidity"])
    event=bool(gas_evidence and ao<=LOW_ADC and base-ao>=DROP_FLOOR)
    temp_slope=(current["Temperature"]-near["Temperature"])/dt if both_temp else None
    humidity_slope=(current["Humidity"]-near["Humidity"])/dt if both_temp else None
    return {"advisory":"SENSOR_RESPONSE" if event or flame is True else
            "OBSERVATION_AVAILABLE" if good_dht and gas_evidence and flame_known else "UNKNOWN",
            "gas_response":bool(event),"gas_evaluable":bool(gas_evidence),
            "adc_drop":base-ao if gas_evidence else None,
            "adc_slope_per_s":float((ao-prev_ao)/dt) if short and ao_ok and np.isfinite(prev_ao) else None,
            "adc_low_persistence_s":float(current["t"]-prior_low[-1]["t"]) if prior_low and ao_ok and ao<=LOW_ADC else 0.,
            "adc_at_high_rail":bool(ao_ok and ao==4095),"flame_flag":bool(flame) if flame_known else None,
            "temperature_rate":temp_slope,"humidity_rate":humidity_slope,
            "dht_usable":bool(good_dht),"missing_mask":[not good_dht,not good_dht,not bool(ao_ok),not flame_known],
            "seconds_since_previous_receipt":float(dt) if near else None}


def stream(rows):
    history=deque(maxlen=MAX_HISTORY)
    for row in rows:
        if history and (row["t"]<=history[-1]["t"] or row["t"]-history[-1]["t"]>GAP_S
                        or row["session"]!=history[-1]["session"]):
            history.clear()
        while history and row["t"]-history[0]["t"]>HISTORY_S:
            history.popleft()
        yield observation(history,row)
        history.append(row)


def run(source,out):
    digest=sha256(source.read_bytes()).hexdigest()
    if digest!=NATIVE_INPUT_SHA:
        raise ValueError("Inherited native snapshot changed")
    d=pd.read_csv(source)
    if any(c in d for c in ("SmokeDigital","MQ2_DO","Mq2Digital")):
        raise ValueError("Unexpected historical schema")
    ticks=pd.to_datetime(d.ReceivedAt,utc=True,format="ISO8601")
    epoch=ticks.iloc[0]
    records=[]
    for tick,row in zip(ticks,d.to_dict(orient="records")):
        records.append({k:row[k] for k in (*INPUTS,"DhtOk","DhtQuality")} |
                       {"session":row["research_session"],"t":(tick-epoch).total_seconds()})
    gt=d.SystemState.eq("WARNING").to_numpy()
    cases={"retained":{},"temperature_missing":{"Temperature":np.nan},"humidity_missing":{"Humidity":np.nan},
           "ao_missing":{"SmokeRaw":np.nan},"flame_missing":{"FlameDetected":None},
           "adc_stuck_high_unmarked":{"SmokeRaw":4095},
           "adc_rail_explicitly_invalid":{"SmokeRaw":4095,"explicit_adc_fault":True},
           "combined_missing":{"SmokeRaw":np.nan,"Humidity":np.nan,"FlameDetected":None}}
    summary=[]
    for label,patch in cases.items():
        scored=list(stream([row|patch for row in records]))
        gas=np.array([r["gas_response"] for r in scored])
        possible=np.array([r["gas_evaluable"] for r in scored])
        summary.append({"variant":label,"frames":len(d),"weak_warning_frames":int(gt.sum()),
                        "gas_responses":int(gas.sum()),"gas_agree_warning":int((gas&gt).sum()),
                        "gas_outside_warning":int((gas&~gt).sum()),"gas_abstentions":int((~possible).sum()),
                        "advisory_unknown":sum(r["advisory"]=="UNKNOWN" for r in scored),
                        "system_flame_flag_count":sum(r["flame_flag"] is True for r in scored),
                        "rail_rows":sum(r["adc_at_high_rail"] for r in scored)})
    pd.DataFrame(summary).to_csv(out/"NATIVE_DIAGNOSTIC_BENCHMARK.csv",index=False,lineterminator="\n")
    definitions={"hardware_slots":list(INPUTS),"capacity_records":MAX_HISTORY,"causal_history_s":HISTORY_S,
                 "reset_history_gap_s":GAP_S,"drop_threshold_counts":DROP_FLOOR,"low_signal_adc_threshold":LOW_ADC,
                 "training":"none","claim":"sensor response only; historical firmware labels are reference for agreement"}
    (out/"NATIVE_ADVISORY_POLICY.json").write_text(json.dumps(definitions,indent=2)+"\n",encoding="utf-8")
    print(f"Native snapshot: {len(d)} frames, {len(cases)} diagnostic perturbations")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    run(a.source,a.out)
