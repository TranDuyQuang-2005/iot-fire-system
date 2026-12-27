"""Passive An Tâm data profiling, cross-stream reconciliation and unlabeled MQ-2 ablation."""

import argparse
from collections import Counter
import json
from datetime import datetime
from pathlib import Path

import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from hybrid import csv_out


def read(path):
    return [json.loads(line) for line in path.read_text(encoding="utf8").splitlines() if line]


def timestamp(row):
    return datetime.fromisoformat(row["receive_timestamp"])


def annotate(rows):
    gas = [row["gas_adc"] for row in rows if row["gas_adc"] is not None]
    constant = len(gas) >= 10 and len(set(gas)) == 1
    counts = Counter()
    for row in rows:
        value = row["gas_adc"]
        flags = ["SENSOR_QUALITY_UNVERIFIED", "SENSOR_DRIFT_UNASSESSED", "NO_MQ2_DO"]
        if value in (0,4095):
            flags.extend(("ADC_ENDPOINT","SENSOR_ANOMALY_CANDIDATE"))
        if constant and value is not None:
            flags.append("CONSTANT_SENSOR_WINDOW")
        if value is None:
            flags.append("MISSING_GAS")
        if row["timestamp"] is None:
            flags.append("NO_SOURCE_TIME")
        if "STALE" in row["data_flags"]:
            flags.append("STALE_SOURCE")
        row["features"]["research_quality_flags"] = flags
        counts.update(flags)
    return dict(counts)


def anomaly(rows):
    # Chronological blocks. Windows use current and earlier readings, and are
    # built within each block so validation and test never share a source row.
    if len(rows)<150:
        return [], {"reason":"Need at least 150 ordered history observations"}
    intervals=np.diff([timestamp(r).timestamp() for r in rows])
    expected=float(np.median(intervals[intervals>0]))
    cut1,cut2=int(.60*len(rows)),int(.80*len(rows))
    blocks=(rows[:cut1],rows[cut1+4:cut2],rows[cut2+4:])

    def features(block, include_gas):
        result=[]
        for i in range(3,len(block)):
            segment=block[i-3:i+1]
            dif=np.diff([timestamp(r).timestamp() for r in segment])
            if np.any(dif<=0) or np.any(dif>3*expected):
                continue
            cols=("temperature","humidity","gas_adc") if include_gas else ("temperature","humidity")
            if any(r[col] is None for r in segment for col in cols):
                continue
            values=np.array([[r[col] for col in cols] for r in segment])
            result.append([*values[-1],*np.mean(values,axis=0),*np.std(values,axis=0),*(values[-1]-values[0])])
        return np.array(result,dtype=float)

    scores=[]
    predictions=[]
    report={}
    for name,include in (("with_mq2_raw",True),("without_mq2",False)):
        train,val,test=(features(block,include) for block in blocks)
        if min(len(train),len(val),len(test))<20:
            return [], {"reason":"Too few usable windows after temporal/gap checks"}
        model=make_pipeline(StandardScaler(),IsolationForest(n_estimators=64,random_state=2203,n_jobs=1))
        model.fit(train)
        limit=float(np.percentile(-model.score_samples(val),95))
        pred=-model.score_samples(test)
        alert=pred>limit
        scores.append(pred);predictions.append(alert)
        report[name]={"train":len(train),"validation":len(val),"test":len(test),
                      "input_dimensions":test.shape[1],"score_p95":float(np.percentile(pred,95)),
                      "unlabeled_advisories":int(alert.sum()),"threshold":limit}
    out=[{"evaluation_index":i+1,"score_with_mq2":a,"score_without_mq2":b,
          "advisory_with_mq2":int(c),"advisory_without_mq2":int(d)}
         for i,(a,b,c,d) in enumerate(zip(*scores,*predictions))]
    report["decision_disagreements"]=int(np.count_nonzero(predictions[0]!=predictions[1]))
    report["scope"]="unlabeled chronological single-device disagreement; no fire or false-alarm estimates"
    report["purge_before_validation_and_test"]=4
    return out,report


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--normalized",required=True,type=Path)
    p.add_argument("--out",required=True,type=Path)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    history=read(a.normalized/"antam-production-history.ndjson")
    realtime=read(a.normalized/"antam-production-live.ndjson")
    signals={}
    for name,rows in (("history",history),("realtime",realtime)):
        assert rows and all(row["source_type"]=="AN_TAM_REAL" and row["label"] is None for row in rows)
        signals[name]={"rows":len(rows),"flags":annotate(rows),
                       "missing":dict(Counter(field for row in rows for field in ("temperature","humidity",
                                         "gas_adc","timestamp","boot_id","sequence","flame_raw") if row[field] is None))}
        with (a.out/(name+"-quality.ndjson")).open("w",encoding="utf8") as out:
            out.writelines(json.dumps(row,ensure_ascii=False)+"\n" for row in rows)
    matched=len({timestamp(r) for r in history} & {timestamp(r) for r in realtime})
    signals["overlap"]={"exact_worker_receive_matches":matched,
                        "unique_if_union_by_receive_timestamp":len({timestamp(r) for r in history+realtime}),
                        "analysis":"kept separate; shared device and observations"}
    rows,report=anomaly(history)
    if rows:
        csv_out(a.out/"MQ2_ANOMALY_ABLATION.csv",rows)
    (a.out/"DATA_QUALITY_AND_ABLATION.json").write_text(json.dumps({"sources":signals,
                                                                  "exploration":report},indent=2)+"\n",encoding="utf8")
    print(len(history),"history;",len(realtime),"live;",matched,"exact overlaps;",len(rows),"anomaly evaluation windows")
