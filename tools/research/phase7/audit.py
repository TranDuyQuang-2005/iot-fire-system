"""Verify and audit both publisher CSVs without exposing data to external services."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
import pandas as pd


FILES = {
    "source": ("Indoor Fire Dataset with Distributed Multi-Sensor Nodes.csv", 44149547,
               "65a568cf84bf17c0e7d25fe89f3547c93a097a18c65b9f357eab3c7104c97c1a"),
    "curated": ("indoor_fire_detection_multisensornodes_dataset.csv", 52891092,
                "091db2c5754f432ce71bdaecb95aa4f55ab805085b5c2b73083a112320614e06"),
}
FIRE_TYPES = {"Cable", "Candles", "Lunts", "Wood"}
NUISANCE_TYPES = {"Ethanol", "Deodorant", "Hairspray"}
COMMON = ["CO2_Room","CO_Room","H2_Room","Humidity_Room","PM05_Room","PM100_Room",
          "PM10_Room","PM25_Room","PM40_Room","PM_Room_Typical_Size","PM_Total_Room",
          "Temperature_Room","UV_Room","VOC_Room_RAW"]
CURATED_LABELS = ["experiment_number","scenario_label","progress_label","anomaly_label",
                  "ternary_label","fire_label","fire_label_control"]
NODES = tuple(f"{i:04}" for i in range(8, 17))
STEP = pd.Timedelta(seconds=10)


def file_digest(path):
    with path.open("rb") as source:
        return sha256(source.read()).hexdigest()


def dump(path, value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")


def load(root, version, labels_only=False):
    name, size, digest = FILES[version]
    path = root/name
    if path.stat().st_size != size or file_digest(path) != digest:
        raise ValueError(f"Dataset provenance check failed for {name}")
    clock = "Date" if version=="source" else "Unnamed: 0"
    labels = ["scenario_label","anomaly_label","ternary_label"] if version=="source" else CURATED_LABELS
    columns = [clock,"Sensor_ID",*labels]
    if not labels_only:
        columns.extend(COMMON if version=="source" else [*COMMON,"VOC_Room"])
    data=pd.read_csv(path,usecols=columns).rename(columns={clock:"ts","Sensor_ID":"node"})
    data["ts"]=pd.to_datetime(data.ts,format="ISO8601",utc=True)
    data["node"]=data.node.str.extract(r"(\d{4})$",expand=False)
    if set(data.node)!=set(NODES) or data.duplicated(["node","ts"]).any():
        raise ValueError(f"Undocumented key issue for {name}")
    return data.sort_values(["ts","node"],kind="stable").reset_index(drop=True)


def majority(frame, value, group="ts"):
    counts=frame.groupby([group,value],sort=True,observed=True).size().unstack(fill_value=0)
    leader=counts.idxmax(axis=1)
    return leader.where(counts.max(axis=1)>=5,"AMBIGUOUS")


def runs(curated):
    """An experiment ID is a repetition code; consecutive fleet-active ticks define trials."""
    clock=curated.groupby("ts").experiment_number.agg(lambda c:c.ne("Background").any())
    if not clock.index.to_series().diff().iloc[1:].eq(STEP).all():
        raise ValueError("Curated fleet grid is not regular")
    block=clock.ne(clock.shift(fill_value=False)).cumsum()
    resolved=[]
    for _, times in clock[clock].groupby(block[clock]):
        a,b=times.index[[0,-1]]
        frame=curated[curated.ts.between(a,b)]
        labels=frame.loc[frame.scenario_label.ne("Background"),"scenario_label"].unique()
        rep=frame.loc[frame.experiment_number.ne("Background"),"experiment_number"].unique()
        if len(labels)!=1 or len(rep)!=1:
            raise ValueError("Conflicting scenario or repetition identity in one contiguous interval")
        scenario=labels[0]
        if scenario not in FIRE_TYPES|NUISANCE_TYPES:
            raise ValueError(f"Unexpected scenario {scenario}")
        fire=scenario in FIRE_TYPES
        fire_clock=majority(frame,"fire_label")
        phases=majority(frame,"progress_label")
        explicitly_fire=fire_clock.eq("Fire")
        phases_active=~phases.isin({"Ventilating","End_of_Experiment","Unknown","AMBIGUOUS"})
        if bool(explicitly_fire.any()) != fire:
            raise ValueError("Run class and majority curated label disagree")
        reference=(explicitly_fire & phases_active) if fire else majority(frame,"scenario_label").eq(scenario)
        if not reference.any():
            raise ValueError("Run lacks phase-supported reference")
        t_ref=reference.index[reference][0]
        flaming=phases.index[phases.eq("Flaming")]
        key=f"{scenario}-{rep[0]}"
        resolved.append({"id":key,"site":"EN54_ROOM_1","scenario":scenario,"publisher_rep":rep[0],
                         "condition":"fire" if fire else "nuisance","start_utc":a.isoformat(),"end_utc":b.isoformat(),
                         "reference_utc":t_ref.isoformat(),"reference_basis":"majority curated Fire plus active phase"
                         if fire else "majority nuisance scenario", "flaming_marker_utc":flaming[0].isoformat() if len(flaming) else None,
                         "nodes":int(frame.node.nunique()),"ticks":len(times),
                         "phase_ticks":{str(k):int(v) for k,v in phases.value_counts().items()},
                         "mixed_fire_label_ticks":int(frame.groupby("ts").fire_label.nunique().gt(1).sum()),
                         "supplied_fire_ticks":int(explicitly_fire.sum()),
                         "fire_ticks_with_active_phase":int((explicitly_fire & phases_active).sum())})
    if len({x["id"] for x in resolved})!=len(resolved):
        raise ValueError("Collision in reconstructed run ID")
    return resolved


def original_intervals(raw):
    work=raw.assign(tick=raw.ts.dt.ceil("10s"))
    timeline=work.groupby("tick").scenario_label.agg(lambda c:c.ne("Background").any())
    block=timeline.ne(timeline.shift(fill_value=False)).cumsum()
    result=[]
    for _,s in timeline[timeline].groupby(block[timeline]):
        a,b=s.index[[0,-1]]
        subset=work[work.tick.between(a,b) & work.scenario_label.ne("Background")]
        labels=subset.scenario_label.unique()
        if len(labels)!=1:
            raise ValueError("Conflicting original CSV scenario clock")
        result.append({"scenario":labels[0],"start_utc":a.isoformat(),"end_utc":b.isoformat(),"ticks":len(s)})
    return result


def compare_runs(original, curated):
    pairs=[]
    for old in original:
        a,b=(pd.Timestamp(old[k]) for k in ("start_utc","end_utc"))
        matches=[]
        for new in curated:
            c,d=(pd.Timestamp(new[k]) for k in ("start_utc","end_utc"))
            seconds=(min(b,d)-max(a,c)).total_seconds()
            if new["scenario"]==old["scenario"] and seconds>0:
                matches.append((new,c,d,seconds))
        if len(matches)==1:
            new,c,d,seconds=matches[0]
            pairs.append({"curated_id":new["id"],"scenario":old["scenario"],"overlap_seconds":seconds,
                          "original_start_utc":old["start_utc"],"curated_start_utc":new["start_utc"],
                          "original_end_utc":old["end_utc"],"curated_end_utc":new["end_utc"],
                          "start_shift_s":(c-a).total_seconds(),"end_shift_s":(d-b).total_seconds()})
    return pairs


def quality(data):
    gap=data.groupby("node").ts.diff().dt.total_seconds().dropna()
    results={}
    for key in (c for c in [*COMMON,"VOC_Room"] if c in data):
        s=data[key]
        finite=s[np.isfinite(s)]
        grouped=data.groupby("node")[key]
        at_max=finite.eq(finite.max()).sum() if len(finite) else 0
        results[key]={"missing":int(s.isna().sum()),"infinite":int(np.isinf(s).sum()),
                      "min":float(finite.min()),"max":float(finite.max()),"negative":int(finite.lt(0).sum()),
                      "at_global_observed_max":int(at_max),"zero":int(finite.eq(0).sum()),
                      "unchanged_after_previous":int(s.eq(grouped.shift()).sum()),
                      "physically_outside":int((~s.between(0,100)&s.notna()).sum()) if key=="Humidity_Room"
                         else int(finite.lt(0).sum()) if key.startswith("PM") or key=="UV_Room" else None}
    labels=["scenario_label","anomaly_label","ternary_label","fire_label","fire_label_control","progress_label"]
    return {"rows":len(data),"columns_in_source":len(data.columns),"nodes":data.node.value_counts().sort_index().to_dict(),
            "start_utc":data.ts.min().isoformat(),"end_utc":data.ts.max().isoformat(),
            "gaps_s":{"min":float(gap.min()),"median":float(gap.median()),"p99":float(gap.quantile(.99)),
                      "max":float(gap.max()),"above_20s":int(gap.gt(20).sum())},
            "missing_cells_all":int(data.isna().sum().sum()),"duplicate_rows":int(data.duplicated().sum()),
            "duplicate_device_ticks":int(data.duplicated(["node","ts"]).sum()),
            "label_counts":{k:data[k].value_counts().to_dict() for k in labels if k in data},
            "sensors":results}


def compare_nodes(raw,curated):
    tallies={k:{"exact_nearest":0,"abs_diff_sum":0.0} for k in COMMON}
    temporal={"matched_node_ticks_within_15s":0,"same_exact_clock_ticks":0,
              "curated_ticks_nearest_raw_is_later":0,"matched_all_common_sensor_values":0,
              "matches_both_versions_scenario":0}
    for node in NODES:
        r=raw.loc[raw.node.eq(node),["ts","scenario_label",*COMMON]].rename(columns={"ts":"raw_tick"})
        c=curated.loc[curated.node.eq(node),["ts","scenario_label",*COMMON]]
        j=pd.merge_asof(c,r,left_on="ts",right_on="raw_tick",direction="nearest",
                        tolerance=pd.Timedelta(seconds=15),suffixes=("_c","_r")).dropna(subset=["raw_tick"])
        temporal["matched_node_ticks_within_15s"]+=len(j)
        temporal["same_exact_clock_ticks"]+=int(j.ts.eq(j.raw_tick).sum())
        temporal["curated_ticks_nearest_raw_is_later"]+=int(j.ts.lt(j.raw_tick).sum())
        temporal["matches_both_versions_scenario"]+=int(j.scenario_label_c.eq(j.scenario_label_r).sum())
        exact_all=np.ones(len(j),dtype=bool)
        for k,tally in tallies.items():
            delta=np.abs(j[k+"_c"].to_numpy()-j[k+"_r"].to_numpy())
            equal=delta<=1.e-7
            exact_all &= equal
            tally["exact_nearest"]+=int(equal.sum())
            tally["abs_diff_sum"]+=float(np.nansum(delta))
        temporal["matched_all_common_sensor_values"]+=int(exact_all.sum())
    return {**temporal,"by_sensor":tallies}


def audit(root,out):
    source,curated=(load(root,key) for key in FILES)
    trial_list=runs(curated)
    original=original_intervals(source)
    overlap=compare_runs(original,trial_list)
    quality_report={k:quality(d) for k,d in (("source",source),("curated",curated))}
    quality_report["curated"]["mixed_fleet_labels"]={
        k:int(curated.groupby("ts")[k].nunique().gt(1).sum()) for k in CURATED_LABELS}
    quality_report["curated"]["binary_fire_control_mismatch_rows"]=int(curated.fire_label.ne(curated.fire_label_control).sum())
    quality_report["curated"]["fire_in_ventilation_rows"]=int((curated.fire_label.eq("Fire") &
                                                               curated.progress_label.eq("Ventilating")).sum())
    quality_report["curated"]["fire_after_end_phase_rows"]=int((curated.fire_label.eq("Fire") &
                                                               curated.progress_label.eq("End_of_Experiment")).sum())
    state=curated.groupby("ts").experiment_number.agg(lambda c:c.eq("Background").all())
    quality_report["curated"]["unassigned_background_blocks"]=int((state&~state.shift(fill_value=False)).sum())
    out.mkdir(parents=True,exist_ok=True)
    dump(out/"TRIALS.json",trial_list)
    dump(out/"AUDIT_SUMMARY.json",{
        "sources":{k:dict(zip(("file","bytes","sha256"),v)) for k,v in FILES.items()},
        "quality":quality_report,"sites_documented":1,"independent_scheduled_trial_candidates":len(trial_list),
        "condition_counts":dict(Counter(x["condition"] for x in trial_list)),
        "scenario_counts":dict(Counter(x["scenario"] for x in trial_list)),
        "raw_contiguous_nonbackground_blocks":len(original),"one_to_one_trial_matches":len(overlap),
        "distinct_curated_ids_cross_version":len({x["curated_id"] for x in overlap}),
        "version_clock_overlap":compare_nodes(source,curated),
    })
    pd.DataFrame(overlap).to_csv(out/"VERSION_TRIAL_MATCHES.csv",index=False,lineterminator="\n")
    print(f"{len(source)}/{len(curated)} rows, {len(trial_list)} curated trials, {len(overlap)} raw trial matches")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    audit(args.dataset,args.out)
