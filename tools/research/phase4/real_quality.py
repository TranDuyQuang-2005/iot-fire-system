"""Inspect read-only production snapshots and flag coverage without training on them."""

import argparse
from collections import Counter
from datetime import datetime
import json
from pathlib import Path

import numpy as np

from evaluate import write_json


def utc(value):
    return datetime.fromisoformat(value.replace("Z","+00:00"))


def read(path):
    return [json.loads(line) for line in path.read_text(encoding="utf8").splitlines() if line]


def profile(rows,kind,annotations):
    assert all(r["source_type"]=="AN_TAM_REAL" and r["label"] is None for r in rows)
    sorted_rows=sorted(rows,key=lambda r:utc(r["receive_timestamp"]))
    received = [utc(r["receive_timestamp"]) for r in sorted_rows]
    cadence = np.diff([stamp.timestamp() for stamp in received])
    positive=cadence[cadence>0]
    center=float(np.median(positive)) if len(positive) else None
    sessions=1+int((cadence>3*center).sum()) if center else (int(bool(rows)))
    values=[r["gas_adc"] for r in rows if r["gas_adc"] is not None]
    ages=[abs((utc(r["receive_timestamp"])-utc(r["timestamp"])).total_seconds()) for r in rows if r["timestamp"]]
    sample_flags=Counter()
    same=len(set(values))==1 and len(values)>=10
    for row in sorted_rows:
        flags=[]
        if row["gas_adc"] in (0,4095):
            flags.append("ADC_ENDPOINT")
        if same and row["gas_adc"] is not None:
            flags.append("CONSTANT_ADC_IN_CAPTURE")
        if not row["timestamp"]:
            flags.append("STALE_UNASSESSABLE_NO_SOURCE_TIME")
        elif abs((utc(row["receive_timestamp"])-utc(row["timestamp"])).total_seconds())>20:
            flags.append("CLOCK_DELTA_OVER_20S")
        if "STALE" in row["data_flags"] or row["sensor_quality"]=="STALE":
            flags.append("STALE_DHT_REPORTED")
        for field in ("gas_adc","temperature","humidity","flame_raw","boot_id","sequence"):
            if row[field] is None:
                flags.append("MISSING_"+field.upper())
        sample_flags.update(flags)
        annotations.append({"stream":kind,"receive_timestamp":row["receive_timestamp"],"quality_flags":flags})
    return {"stream":kind,"rows":len(rows),"first_receive":received[0].isoformat(),
            "last_receive":received[-1].isoformat(),"same_receive_within_stream":len(received)-len(set(received)),
            "cadence_p50_s":center,"cadence_p95_s":float(np.quantile(positive,.95)) if len(positive) else None,
            "sessions_by_gap":sessions,"distinct_boots_observable":len({r["boot_id"] for r in rows if r["boot_id"] is not None}),
            "source_receive_abs_p95_s":float(np.quantile(ages,.95)) if ages else None,
            "missing":{k:sum(r[k] is None for r in rows) for k in
                       ("timestamp","boot_id","sequence","gas_adc","temperature","humidity","flame_raw")},
            "flags":dict(sample_flags),"states":dict(Counter(r["device_state"] for r in rows)),
            "modes":dict(Counter(r["operation_mode"] for r in rows)),
            "gas_adc_values":sorted(set(values)),"labels":0}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--history",required=True,type=Path)
    parser.add_argument("--live",required=True,type=Path)
    parser.add_argument("--out",required=True,type=Path)
    parser.add_argument("--flags-out",required=True,type=Path)
    args=parser.parse_args()
    history,live=read(args.history),read(args.live)
    ids=lambda rows: {utc(row["receive_timestamp"]) for row in rows}
    annotations=[]
    write_json(args.out,{"history":profile(history,"history",annotations),
                        "realtime":profile(live,"websocket",annotations),
                        "cross_stream_exact_receive_matches":len(ids(history)&ids(live)),
                        "unique_receive":len(ids(history)|ids(live)),
                        "scope":"separate capture windows; no firmware state used as a fire label",
                        "mq2_fallback":"same constant endpoint limitation as Phase 3; inherited ablation only",
                        "drift":"not identifiable from constant ADC or uncalibrated seasonal/environment changes"})
    args.flags_out.write_text("".join(json.dumps(row)+"\n" for row in annotations),encoding="utf8")
