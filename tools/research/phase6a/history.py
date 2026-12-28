"""Recover retained, source-separated history and provenance for AN_TAM_REAL_V2."""

import argparse
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from dataclasses import dataclass
import json
from pathlib import Path

import numpy as np
import pandas as pd

from export_history import json_write, sha


FIRE_STATES={"FIRE","SUPPRESSING","POST_FIRE"}
RISK_STATES={"WARNING","HIGH_RISK"}
OUTPUTS=("FanOn","PumpOn","BuzzerOn")
WINDOWS=(30,60,120,300)
CLUSTER_GAP={"safety_fire":45,"gas_smoke":90,"temperature":90,
             "sensor_quality":90,"actuator_command":90,"reset":90,"mode_command":90}
GAS_LEVEL=2000
RAIL=4095


@dataclass
class Anchor:
    at: pd.Timestamp
    family: str
    tag: str
    source: str
    until: pd.Timestamp|None=None
    reference: str|None=None


def time_column(values):
    return pd.to_datetime(values,format="ISO8601",utc=True,errors="raise")


def scalar(value):
    if pd.isna(value):
        return None
    if isinstance(value,pd.Timestamp):
        return value.isoformat()
    if isinstance(value,np.generic):
        return value.item()
    return value


def records(frame):
    return [{key:scalar(value) for key,value in data.items()} for data in frame.to_dict("records")]


def read_snapshot(root):
    manifest=json.loads((root/"SNAPSHOT_MANIFEST.json").read_text(encoding="utf8"))
    output={}
    for checked in manifest["tables"]:
        path=root/(checked["table"]+".csv")
        if sha(path)!=checked["sha256"]:
            raise ValueError(f"Snapshot checksum failed for {path.name}")
        frame=pd.read_csv(path,low_memory=False)
        keys=frame["Id"]
        if (len(frame)!=checked["rows"] or not keys.is_unique or not keys.is_monotonic_increasing
                or not checked["exact_server_count_before"]==len(frame)==checked["exact_server_count_after"]):
            raise ValueError(f"Snapshot rows or primary keys failed for {path.name}")
        for name in ("ReceivedAt","CreatedAt","OccurredAt","SentAt","RequestedAt","ExecutedAt","AcknowledgedAt"):
            if name in frame:
                frame[name]=time_column(frame[name])
        output[checked["table"]]=frame
    return manifest,output


def organize(readings):
    d=readings.sort_values(["ReceivedAt","Id"]).reset_index(drop=True).copy()
    d["receive_gap_s"]=d.ReceivedAt.diff().dt.total_seconds()
    typical=float(d.receive_gap_s[d.receive_gap_s>0].median())
    d["gap_gt_3x_cadence"]=d.receive_gap_s>3*typical
    d["uptime_drop_candidate"]=d.UptimeMs.diff()<-10000
    d["uptime_segment"]=(d.uptime_drop_candidate|d.receive_gap_s.gt(300)).cumsum()+1
    d["research_session"]=(d.uptime_drop_candidate|d.receive_gap_s.gt(60)).cumsum()+1
    d["adc_endpoint"]=d.SmokeRaw.eq(RAIL)
    d["adc_invalid"]=d.SmokeRaw.isna() | ~d.SmokeRaw.between(0,RAIL)
    d["dht_stale_flag"]=d.DhtQuality.fillna("").str.upper().eq("STALE")
    d["dht_unusable"]=d.dht_stale_flag|d.DhtQuality.fillna("").str.upper().isin(["INVALID","MISSING"])|d.DhtOk.eq(False)
    d["timestamp_duplicate"]=d.ReceivedAt.duplicated(keep=False)
    d["label_provenance"]=np.where(d.SystemState.notna(),"FIRMWARE_RULE_LABEL","UNLABELED")
    return d,typical


def load_optional(tables,name):
    empty=pd.DataFrame()
    return tables.get(name,empty)


def event_category(tag):
    if tag=="DEPLOYMENT_SMOKE":
        return "deployment_marker"   # Infrastructure smoke test.
    if tag in {"DEVICE_OFFLINE","DEVICE_ONLINE"}:
        return "connectivity"
    if tag in {"FIRE_DETECTED","FIRE_SUPPRESSING","FIRE_CLEARED","FIRE","FLAME","FLAME_DETECTED","SUPPRESSING","POST_FIRE"}:
        return "safety_fire"
    if tag in {"SMOKE_WARNING","GAS_WARNING","GAS_DETECTED","GAS","SMOKE","HIGH_RISK","WARNING"}:
        return "gas_smoke"
    if tag in {"HOT","HIGH_TEMPERATURE"}:
        return "temperature"
    if tag in {"SENSOR_ERROR","DHT_FAULT","SENSOR_FAULT","SENSOR_RECOVERED"}:
        return "sensor_quality"
    if tag in {"RESET","RESET_ALARM"}:
        return "reset"
    if tag.startswith(("FAN_","PUMP_","BUZZER_")):
        return "actuator_command"
    return "other_log"


def gas_episodes(d,typical):
    episodes=[]
    active=False
    for index,row in d.iterrows():
        raw=row.SmokeRaw
        low=pd.notna(raw) and 0<=raw<=GAS_LEVEL
        if index and (row.research_session!=d.at[index-1,"research_session"] or row.receive_gap_s>3*typical):
            active=False
        if low:
            if not active:
                episodes.append({"start":index,"finish":index,"recovered":None})
            else:
                episodes[-1]["finish"]=index
        elif active and pd.notna(raw) and GAS_LEVEL<raw<=RAIL:
            episodes[-1]["recovered"]=index
        active=low
    return episodes


def collect(tables,d,typical):
    anchors=[]
    logs=load_optional(tables,"Events")
    alerts=load_optional(tables,"Alerts")
    commands=load_optional(tables,"Commands")
    near_log=defaultdict(list)
    last_offline=None
    for item in logs.sort_values("CreatedAt").itertuples() if not logs.empty else ():
        tag=str(item.EventType)
        stamp=item.OccurredAt if pd.notna(item.OccurredAt) else item.CreatedAt
        source="EVENT_LOG_LABEL"
        family=event_category(tag)
        near_log[tag].append(item.CreatedAt.value)
        if tag=="DEVICE_OFFLINE":
            if last_offline is None:
                last_offline=item.CreatedAt
        elif tag=="DEVICE_ONLINE":
            including="DEVICE_OFFLINE|DEVICE_ONLINE" if last_offline is not None else tag
            anchors.append(Anchor(last_offline if last_offline is not None else item.CreatedAt,
                                  family,including,source,item.CreatedAt,reference="event_log"))
            last_offline=None
        elif family!="deployment_marker":
            anchors.append(Anchor(stamp,family,tag,source,reference="event_log"))
    if last_offline is not None:
        anchors.append(Anchor(last_offline,"connectivity","DEVICE_OFFLINE",source,reference="right_censored"))
    # Alerts paired with an event of the same semantic type and receipt time are corroboration, not repeated episodes.
    linked=0
    match_ns=2*1_000_000_000
    for item in alerts.itertuples() if not alerts.empty else ():
        name=str(item.Type)
        candidate=near_log[name]
        pos=bisect_left(candidate,item.CreatedAt.value-match_ns)
        if pos<len(candidate) and candidate[pos]<=item.CreatedAt.value+match_ns:
            linked+=1
        else:
            anchors.append(Anchor(item.CreatedAt,event_category(name),name,"EVENT_LOG_LABEL",reference="alert_log"))
    for item in commands.itertuples() if not commands.empty else ():
        cmd=str(item.CommandType)
        family="reset" if cmd=="RESET_ALARM" else "mode_command" if cmd.startswith("SET_") else "actuator_command"
        anchors.append(Anchor(item.RequestedAt,family,cmd+" ["+str(item.Status)+"]","COMMAND_LOG",
                              item.ExecutedAt if pd.notna(item.ExecutedAt) and item.ExecutedAt>=item.RequestedAt else None))
    states=d.SystemState
    changed=states.ne(states.shift())
    for row in d[changed & states.isin(FIRE_STATES|RISK_STATES|{"HOT"})].itertuples():
        family="safety_fire" if row.SystemState in FIRE_STATES else "temperature" if row.SystemState=="HOT" else "gas_smoke"
        anchors.append(Anchor(row.ReceivedAt,family,str(row.SystemState),"FIRMWARE_RULE_LABEL",reference="reading"))
    for row in d[d.FlameDetected.eq(True)&~d.FlameDetected.shift(fill_value=False).eq(True)].itertuples():
        anchors.append(Anchor(row.ReceivedAt,"safety_fire","FlameDetected","FIRMWARE_RULE_LABEL",reference="reading"))
    for row in d[d.dht_unusable&~d.dht_unusable.shift(fill_value=False)].itertuples():
        anchors.append(Anchor(row.ReceivedAt,"sensor_quality","DHT_QUALITY_FLAG","SENSOR_OBSERVATION"))
    for col in OUTPUTS:
        toggled=d[col].ne(d[col].shift()) & d.research_session.eq(d.research_session.shift())
        for row in d.loc[toggled,["ReceivedAt",col]].itertuples(index=False,name=None):
            anchors.append(Anchor(row[0],"actuator_command",col+"="+str(row[1]),"FIRMWARE_RULE_LABEL"))
    for row in d[d.receive_gap_s>3*typical].itertuples():
        anchors.append(Anchor(d.at[row.Index-1,"ReceivedAt"],"telemetry_gap","RECEIVE_GAP_GT_3X_MEDIAN",
                              "SENSOR_OBSERVATION",row.ReceivedAt))
    episodes=gas_episodes(d,typical)
    for item in episodes:
        start,last=d.iloc[item["start"]],d.iloc[item["finish"]]
        anchors.append(Anchor(start.ReceivedAt,"gas_smoke","ADC_RAW_LE_2000","SENSOR_OBSERVATION",last.ReceivedAt))
    return anchors,episodes,linked


def cluster(anchors):
    families=defaultdict(list)
    for item in anchors:
        families[item.family].append(item)
    clusters=[]
    for family,markers in families.items():
        gap=CLUSTER_GAP.get(family,0)
        current=[]
        for mark in sorted(markers,key=lambda x:x.at):
            if current and (mark.at-current[-1].at).total_seconds()>gap:
                clusters.append(current)
                current=[]
            current.append(mark)
        if current:
            clusters.append(current)
    return sorted(clusters,key=lambda group:(group[0].at,group[0].family))


def timed_window(d,time_ns,start,end,seconds):
    pad=pd.Timedelta(seconds=seconds)
    left=bisect_left(time_ns,(start-pad).value)
    right=bisect_right(time_ns,(end+pad).value)
    return d.iloc[left:right]


def build_incidents(d,groups,owner,output):
    timestamps=d.ReceivedAt.astype("int64").tolist()
    summaries=[]
    private_windows=[]
    tags=defaultdict(list)
    labels=defaultdict(list)
    assigned=False
    for i,group in enumerate(groups,1):
        start=group[0].at
        end=max((m.until if m.until is not None else m.at) for m in group)
        code=f"I{i:03}"
        family=group[0].family
        provenance=set(m.source for m in group)
        if owner and family=="gas_smoke" and any(m.tag=="ADC_RAW_LE_2000" for m in group):
            confirm_start=pd.Timestamp(owner["start_utc"])
            confirm_end=pd.Timestamp(owner["end_utc"])
            if end>=confirm_start and start<=confirm_end:
                if assigned:
                    raise ValueError("Owner confirmation spans more than one incident group")
                assigned=True
                provenance.add("USER_CONFIRMED_GAS_EXPOSURE")
        row={"incident":code,"family":family,"start_utc":start,"end_utc":end,
             "markers":len(group),"tags":"|".join(sorted({m.tag for m in group})),
             "provenance":"|".join(sorted(provenance)),
             "independent_fire_onset":False,"user_gas_confirmation":"USER_CONFIRMED_GAS_EXPOSURE" in provenance}
        for width in WINDOWS:
            window=timed_window(d,timestamps,start,end,width)
            if family in {"connectivity","telemetry_gap"}:
                # Long empty spans are represented by the start/end anchors and edge windows.
                near=(window.ReceivedAt.sub(start).abs().dt.total_seconds().le(width)
                      | window.ReceivedAt.sub(end).abs().dt.total_seconds().le(width))
                window=window.loc[near]
            row[f"window_{width}s_rows"]=len(window)
            phases=np.select([window.ReceivedAt.lt(start),window.ReceivedAt.gt(end)],["before","after"],default="during")
            row[f"window_{width}s_before"]=int(sum(phases=="before"))
            row[f"window_{width}s_during"]=int(sum(phases=="during"))
            row[f"window_{width}s_after"]=int(sum(phases=="after"))
            if width==300:
                for ix,item in window.iterrows():
                    tags[ix].append(code)
                    if start<=item.ReceivedAt<=end and provenance & {"EVENT_LOG_LABEL","COMMAND_LOG"}:
                        for value in sorted(provenance & {"EVENT_LOG_LABEL","COMMAND_LOG"}):
                            labels[ix].append(value)
                selected=window[["ReceivedAt","Temperature","Humidity","SmokeRaw","FlameDetected",
                                 "FlameConfirmed","SystemState","Mode",*OUTPUTS,"DhtQuality","receive_gap_s","research_session"]].copy()
                selected.insert(0,"incident",code)
                selected.insert(1,"phase",phases)
                selected.insert(2,"offset_s",selected.ReceivedAt.sub(start).dt.total_seconds())
                private_windows.append(selected)
        row["observed_mq2_min"]=(int(window.SmokeRaw.min()) if not window.empty and window.SmokeRaw.notna().any() else None)
        row["observed_states"]="|".join(sorted(str(x) for x in window.SystemState.dropna().unique()))
        row["observed_flame_rows"]=int(window.FlameDetected.eq(True).sum())
        summaries.append(row)
    if owner and not assigned:
        raise ValueError("The owner confirmation did not match a recovered gas incident")
    frame=pd.DataFrame(summaries)
    frame.to_csv(output/"INCIDENT_CATALOG_PRIVATE.csv",index=False)
    pd.concat(private_windows,ignore_index=True).to_csv(output/"INCIDENT_WINDOWS_PRIVATE.csv.gz",
             index=False,compression={"method":"gzip","mtime":0})
    # Public catalogue uses elapsed-day bins, no timestamps, event IDs or owner-identifying text.
    relative=frame.drop(columns=["start_utc","end_utc"]).copy()
    relative.insert(2,"day_from_first_event",(frame.start_utc.dt.floor("D")-frame.start_utc.min().floor("D")).dt.days)
    relative.insert(3,"observed_span_s",frame.end_utc.sub(frame.start_utc).dt.total_seconds().round())
    relative.to_csv(output/"INCIDENT_CATALOG.csv",index=False)
    return frame,tags,labels


def flat_runs(d):
    boundaries=d.SmokeRaw.ne(d.SmokeRaw.shift())|d.research_session.ne(d.research_session.shift())
    runs=d.groupby(boundaries.cumsum(),sort=False).agg(
        start=("ReceivedAt","first"),end=("ReceivedAt","last"),adc=("SmokeRaw","first"),n=("Id","size"),
        session=("research_session","first"),
    ).reset_index(drop=True)
    runs["span_s"]=runs.end.sub(runs.start).dt.total_seconds()
    return runs


def partition_stats(d,output):
    periods={"day":d.ReceivedAt.dt.strftime("%Y-%m-%d"),
             "week_utc":d.ReceivedAt.dt.strftime("%G-W%V"),"month_utc":d.ReceivedAt.dt.strftime("%Y-%m"),
             "uptime_segment":d.uptime_segment,"research_session":d.research_session}
    frames=[]
    for name,keys in periods.items():
        parts=d.groupby(keys).agg(rows=("ReceivedAt","size"),endpoint_rows=("adc_endpoint","sum"),
                                  distinct_mq2=("SmokeRaw","nunique"),minimum=("SmokeRaw","min"),
                                  maximum=("SmokeRaw","max"),median=("SmokeRaw","median"),
                                  first=("ReceivedAt","min"),last=("ReceivedAt","max")).reset_index(names="period")
        parts.insert(0,"grouping",name)
        frames.append(parts)
    pd.concat(frames,ignore_index=True).to_csv(output/"MQ2_PERIODS_PRIVATE.csv",index=False)


def profile(tables,d,typical,incidents,episodes,linked,manifest,output):
    gas=d.SmokeRaw
    occupied=d.ReceivedAt.dt.floor("D").unique().size
    calendar_days=(d.ReceivedAt.max().floor("D")-d.ReceivedAt.min().floor("D")).days+1
    day_index=pd.date_range(d.ReceivedAt.min().floor("D"),d.ReceivedAt.max().floor("D"),freq="D")
    daily=d.groupby(d.ReceivedAt.dt.floor("D")).size().reindex(day_index,fill_value=0)
    iso=lambda column:{k:int(v) for k,v in column.value_counts(dropna=False).rename(index=lambda name:
                     "MISSING" if pd.isna(name) else str(name)).items()}
    gap=d.loc[d.gap_gt_3x_cadence,["ReceivedAt","receive_gap_s","research_session"]].copy()
    gap["previous_receive"]=gap.ReceivedAt-pd.to_timedelta(gap.receive_gap_s,unit="s")
    gap.to_csv(output/"RECEIVE_GAPS_PRIVATE.csv",index=False)
    flat=flat_runs(d)
    flat.to_csv(output/"MQ2_CONSTANT_RUNS_PRIVATE.csv",index=False)
    summaries=[]
    for e in episodes:
        s,f=d.iloc[e["start"]],d.iloc[e["finish"]]
        recovered=d.iloc[e["recovered"]] if e["recovered"] is not None else None
        pre=d.iloc[e["start"]-1] if e["start"]>0 else None
        segment=d.iloc[e["start"]:e["finish"]+1]
        summaries.append({"first_low_utc":s.ReceivedAt.isoformat(),"last_low_utc":f.ReceivedAt.isoformat(),
                          "observed_low_rows":len(segment),"lowest_adc":int(segment.SmokeRaw.min()),
                          "last_before_adc":int(pre.SmokeRaw) if pre is not None and pd.notna(pre.SmokeRaw) else None,
                          "first_recovery_utc":recovered.ReceivedAt.isoformat() if recovered is not None else None,
                          "first_recovery_adc":int(recovered.SmokeRaw) if recovered is not None else None,
                          "temperature_range":[float(segment.Temperature.min()),float(segment.Temperature.max())],
                          "humidity_range":[float(segment.Humidity.min()),float(segment.Humidity.max())],
                          "state_counts":iso(segment.SystemState),"flame_rows":int(segment.FlameDetected.eq(True).sum()),
                          "output_rows":{col:int(segment[col].eq(True).sum()) for col in OUTPUTS}})
    summary={
        "snapshot_utc":manifest["snapshot_cutoff_utc"],"sensor_rows":len(d),"distinct_days_with_rows":int(occupied),
        "calendar_days_including_gaps":calendar_days,
        "daily_rows_utc":{t.date().isoformat():int(n) for t,n in daily.items()},
        "median_cadence_s":typical,
        "gap_counts":{str(v):int(d.receive_gap_s.gt(v).sum()) for v in (3*typical,60,300,3600,86400)},
        "largest_gaps":records(gap.nlargest(5,"receive_gap_s")),
        "duplicate_receive_timestamp_rows":int(d.timestamp_duplicate.sum()),
        "uptime_reset_candidates":int(d.uptime_drop_candidate.sum()),"uptime_segments":int(d.uptime_segment.nunique()),
        "research_sessions":int(d.research_session.nunique()),
        "mq2":{"count":int(gas.notna().sum()),"min":scalar(gas.min()),"max":scalar(gas.max()),
               "mean":scalar(gas.mean()),"median":scalar(gas.median()),"values":iso(gas),
               "endpoint_count":int(d.adc_endpoint.sum()),"non_endpoint_count":int(gas.notna().sum()-d.adc_endpoint.sum()),
               "percentiles":{str(q):float(gas.quantile(q/100)) for q in (1,5,25,50,75,95,99)},
               "invalid_rows":int(d.adc_invalid.sum()),"longest_constant_span":records(flat.nlargest(1,"span_s"))[0],
               "low_episodes":summaries},
        "states":iso(d.SystemState),"modes":iso(d.Mode),"dht_quality":iso(d.DhtQuality),
        "dht_stale":int(d.dht_stale_flag.sum()),"dht_unusable":int(d.dht_unusable.sum()),
        "source_event_occurred_at":int(tables["Events"].OccurredAt.notna().sum()) if "Events" in tables else 0,
        "flame_rows":int(d.FlameDetected.eq(True).sum()),"flame_confirmed_rows":int(d.FlameConfirmed.eq(True).sum()),
        "missing":{key:int(d[key].isna().sum()) for key in
                   ("SmokeRaw","Temperature","Humidity","FlameDetected","FlameConfirmed","UptimeMs","DhtQuality",*OUTPUTS)},
        "events":iso(tables["Events"].EventType) if "Events" in tables else {},
        "alerts":iso(tables["Alerts"].Type) if "Alerts" in tables else {},
        "commands":iso(tables["Commands"].CommandType) if "Commands" in tables else {},
        "alerts_corroborating_event":linked,"incident_count":len(incidents),
        "incident_families":iso(incidents.family),
        "incident_no_telemetry_300s":int(incidents.window_300s_rows.eq(0).sum()),
        "confirmed_gas_incidents":int(incidents.user_gas_confirmation.sum()),
        "independent_fire_onset_incidents":0,
        "hazard_families_rows":records(incidents.loc[incidents.family.isin(["gas_smoke","safety_fire"]),
                       ["incident","family","start_utc","end_utc","window_300s_rows","user_gas_confirmation","tags"]])
    }
    corr=d[["Temperature","Humidity","SmokeRaw"]].corr()
    summary["pearson_full"]={row:{col:scalar(value) for col,value in series.items()} for row,series in corr.iterrows()}
    json_write(output/"HISTORY_PROFILE_PRIVATE.json",summary)
    return summary


def run(raw,output,owner):
    manifest,tables=read_snapshot(raw)
    d,typical=organize(tables["SensorReadings"])
    anchors,episodes,linked=collect(tables,d,typical)
    incidents,links,labels=build_incidents(d,cluster(anchors),owner,output)
    # Source timestamps, boot ID, sequence and MQ2 DO are not inferred from uptime or row IDs.
    d=d.drop(columns=["Id"])
    d.insert(0,"source_type","AN_TAM_REAL")
    d.insert(1,"device_alias","AN-TAM-01")
    d["incident_context_ids"]=["|".join(links[i]) for i in d.index]
    d["concurrent_log_provenance"]=["|".join(sorted(set(labels[i]))) for i in d.index]
    d["cohort_normal"]=d.SystemState.eq("NORMAL")&~d.dht_unusable
    delta=d.SmokeRaw.diff().abs().where(d.research_session.eq(d.research_session.shift()))
    d["cohort_variation"]=d.SmokeRaw.ne(RAIL)|delta.ge(100)|d.FlameDetected.eq(True)
    d["cohort_event_context"]=d.incident_context_ids.ne("")
    d["cohort_fault_or_gap"]=d.gap_gt_3x_cadence|d.dht_unusable|d.timestamp_duplicate|d.adc_invalid
    snapshot_path=output/"AN_TAM_REAL_V2.csv.gz"
    d.to_csv(snapshot_path,index=False,compression={"method":"gzip","mtime":0})
    partition_stats(d,output)
    summary=profile(tables,d.assign(Id=np.arange(len(d))),typical,incidents,episodes,linked,manifest,output)
    print(f'{summary["sensor_rows"]} retained rows, {summary["incident_count"]} catalogued episodes, '
          f'{summary["confirmed_gas_incidents"]} user-confirmed exposure events')
    return summary


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--raw",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--owner-confirmation",type=Path)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    owner=json.loads(a.owner_confirmation.read_text(encoding="utf8")) if a.owner_confirmation else None
    run(a.raw,a.out,owner)
