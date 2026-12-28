"""Generate a private incident review and a versioned annotation overlay for Phase 6A frames."""

import argparse
import base64
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import re
from shutil import copyfile

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent
VERSION = "AN_TAM_REAL_V3"
TIMEZONE = "Asia/Ho_Chi_Minh"
LABELS = {
    "GAS_SENSOR_TEST":"Thử cảm biến khí gas", "SMOKE_SENSOR_TEST":"Thử cảm biến khói",
    "FLAME_SENSOR_TEST":"Thử cảm biến Flame", "TEMPERATURE_TEST":"Thử nhiệt độ",
    "ALERT_FUNCTION_TEST":"Thử chức năng cảnh báo", "MANUAL_PUMP":"Điều khiển bơm thủ công",
    "MANUAL_FAN":"Điều khiển quạt thủ công", "BUZZER_TEST":"Kiểm thử còi",
    "RESET_TEST":"Kiểm thử RESET", "WIFI_MQTT_TEST":"Kiểm thử Wi-Fi/MQTT",
    "BOOT_OR_FIRMWARE_UPDATE":"Khởi động hoặc cập nhật firmware",
    "NORMAL_OPERATION":"Hoạt động bình thường", "SENSOR_FAULT":"Sự cố cảm biến",
    "OTHER_REAL_EVENT":"Sự kiện thực tế khác", "ACTUAL_FIRE":"Cháy thực tế được xác nhận",
    "UNKNOWN":"Không nhớ hoặc không xác định",
}
FAMILIES = {
    "actuator_command":"Lệnh / ngõ ra", "connectivity":"Kết nối", "gas_smoke":"Gas / khói",
    "mode_command":"Chuyển chế độ", "reset":"RESET", "safety_fire":"Firmware FIRE / Flame",
    "telemetry_gap":"Khoảng trống telemetry", "temperature":"Nhiệt", "sensor_quality":"Chất lượng cảm biến",
}
HINTS = {
    "actuator_command":"Có lệnh hoặc thay đổi ngõ ra. Hãy đối chiếu với thao tác vận hành của bạn.",
    "connectivity":"Backend ghi nhận marker kết nối. Chưa xác định nguyên nhân hoặc toàn bộ thời gian mất mạng.",
    "gas_smoke":"Firmware hoặc backend ghi dấu gas/khói. Hãy phân biệt thử gas, khói và hoạt động khác.",
    "mode_command":"Có lệnh chế độ. Chưa xác định đây là kiểm thử hay vận hành.",
    "reset":"Có lệnh RESET liên quan. Trạng thái thực hiện nằm trong log lệnh.",
    "safety_fire":"Firmware báo FIRE hoặc Flame. Hiện tượng thực tế cần xác nhận riêng.",
    "telemetry_gap":"Có khoảng trống trong lịch sử mẫu. Chưa xác định nguyên nhân.",
}
ANNOTATION_COLUMNS = ("incident_id","labels","confidence","notes","reference","same_trial_as","updated_at_utc","provenance")
CHANNELS = ("Temperature","Humidity","SmokeRaw","FlameDetected","SystemState")
BASE = "5d802a5323c81bf8c068b4a71140ada1909900dc"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def dump(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf8")


def stamp(value):
    return value.isoformat() if pd.notna(value) else None


def timestamps(frame,names):
    for name in names:
        frame[name]=pd.to_datetime(frame[name],format="ISO8601",utc=True)
    return frame


def write_csv(path,rows,columns=None):
    with path.open("w",encoding="utf-8-sig",newline="") as output:
        writer=csv.DictWriter(output,fieldnames=columns or list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def read_csv(path):
    with path.open(encoding="utf-8-sig",newline="") as input_file:
        return list(csv.DictReader(input_file))


def verify(prior):
    v2=prior/"analysis/AN_TAM_REAL_V2.csv.gz"
    evidence=prior/"handover/MANIFEST.sha256"
    hashes=dict((name,h) for h,name in (line.split("  ",1) for line in evidence.read_text(encoding="utf8").splitlines()))
    for name in ("AN_TAM_REAL_V2.csv.gz","INCIDENT_CATALOG_PRIVATE.csv","INCIDENT_WINDOWS_PRIVATE.csv.gz"):
        if sha(prior/"analysis"/name)!=hashes["evidence/analysis/"+name]:
            raise ValueError(f"Phase 6A evidence changed: {name}")
    snap=read_json(prior/"raw/SNAPSHOT_MANIFEST.json")
    for entry in snap["tables"]:
        if sha(prior/"raw"/(entry["table"]+".csv"))!=entry["sha256"]:
            raise ValueError("Phase 6A raw export changed")
    return v2


def stats(frame,name):
    valid=frame[name].dropna()
    if valid.empty:
        return None
    low,high=float(valid.min()),float(valid.max())
    return {"min":low,"max":high,"range":round(high-low,6),"first_to_last":round(float(valid.iloc[-1]-valid.iloc[0]),6)}


def state_values(frame,name):
    return list(dict.fromkeys(str(x) for x in frame[name].dropna()))


def flag_stats(frame,name):
    v=frame[name].dropna().astype(bool)
    return {"on":int(v.sum()),"off":int((~v).sum()),"changes":int(v.ne(v.shift()).iloc[1:].sum())}


def seconds(a,b):
    return round((a-b).total_seconds(),6)


def context(raw,incident):
    start,end=incident.start_utc,incident.end_utc
    near=lambda times: (times.sub(start).abs().dt.total_seconds().le(300)|
                        times.sub(end).abs().dt.total_seconds().le(300))
    events=raw["Events"]
    event_time=events.OccurredAt.fillna(events.CreatedAt)
    logs=[{"type":str(row.EventType),"state":str(row.State),"database_receive_utc":stamp(row.CreatedAt),
           "device_occurred_utc":stamp(row.OccurredAt),"device_sent_utc":stamp(row.SentAt),
           "plot_offset_s":seconds(row.OccurredAt if pd.notna(row.OccurredAt) else row.CreatedAt,start),
           "clock_basis":"occurred" if pd.notna(row.OccurredAt) else "database_receive"}
          for row in events.loc[near(event_time)].itertuples()]
    alerts=[{"type":str(row.Type),"database_receive_utc":stamp(row.CreatedAt)}
            for row in raw["Alerts"].loc[near(raw["Alerts"].CreatedAt)].itertuples()]
    commands=[{"type":str(row.CommandType),"status":str(row.Status),"requested_utc":stamp(row.RequestedAt),
               "executed_utc":stamp(row.ExecutedAt),"plot_offset_s":seconds(row.RequestedAt,start)}
              for row in raw["Commands"].loc[near(raw["Commands"].RequestedAt)].itertuples()]
    return logs,alerts,commands


def figure(window,incident,logs,commands,dest):
    colors=("#287d78","#5271a2","#ab5840","#72598d","#366e77")
    ph=window.offset_s.to_numpy()
    fig,axes=plt.subplots(5,1,figsize=(10.4,7.5),sharex=True,layout="constrained")
    for ax,name,color,ylabel in zip(axes,CHANNELS,colors,("Nhiệt (°C)","RH (%)","MQ-2 AO","Flame","Firmware")):
        values=window[name]
        if name=="SystemState":
            states=list(dict.fromkeys(values.dropna().astype(str)))
            index={state:i for i,state in enumerate(states)}
            ax.scatter(ph,values.astype(str).map(index),s=13,color=color)
            ax.set_yticks(range(len(states)),states,fontsize=7)
        else:
            ax.scatter(ph,values.astype(float),s=13,color=color)
        ax.set_ylabel(ylabel)
        ax.grid(alpha=.19)
        ax.axvline(0,color="#172726",lw=.85,alpha=.75)
        if incident.end_utc>incident.start_utc:
            ax.axvspan(0,seconds(incident.end_utc,incident.start_utc),color="#638084",alpha=.1)
    left,right=axes[-1].get_xlim()
    labels=set(incident.tags.split("|"))
    for entry in logs+commands:
        x=entry["plot_offset_s"]
        if left<=x<=right:
            for ax in axes:
                ax.axvline(x,color="#a66b42" if "database_receive_utc" in entry else "#536797",
                           alpha=.62 if entry["type"] in labels else .25,lw=.7,ls="--")
    axes[-1].set_xlabel("Giây theo giờ nhận, tương đối với marker đầu")
    fig.suptitle(f"{incident.incident} · {FAMILIES.get(incident.family,incident.family)}",weight="bold")
    fig.savefig(dest,dpi=105)
    plt.close(fig)


def components(memberships):
    groups=[]
    for incident,keys in memberships.items():
        if not keys:
            continue
        hits=[i for i,(_,existing) in enumerate(groups) if existing&keys]
        ids={incident}
        total=set(keys)
        for i in reversed(hits):
            previous,rows=groups.pop(i)
            ids|=previous
            total|=rows
        groups.append((ids,total))
    return {incident:f"W{group:02d}" for group,(ids,_) in enumerate(sorted(groups,key=lambda p:min(p[0])),1)
            for incident in ids}


def produce_review(prior,review_dir):
    v2=verify(prior)
    analysis=prior/"analysis"
    cc=timestamps(pd.read_csv(analysis/"INCIDENT_CATALOG_PRIVATE.csv"),("start_utc","end_utc"))
    picked=cc.loc[cc.window_300s_rows.gt(0)]
    if len(cc)!=124 or len(picked)!=34 or not picked.incident.is_unique:
        raise ValueError("Phase 6A cohort counts changed")
    windows=timestamps(pd.read_csv(analysis/"INCIDENT_WINDOWS_PRIVATE.csv.gz"),("ReceivedAt",))
    raw={name:timestamps(pd.read_csv(prior/"raw"/(name+".csv")),dates) for name,dates in (
        ("Events",("CreatedAt","OccurredAt","SentAt")),("Alerts",("CreatedAt",)),("Commands",("RequestedAt","ExecutedAt")))}
    memberships={i:set(g.ReceivedAt) for i,g in windows.groupby("incident")}
    blocks=components(memberships)
    figures=review_dir/"figures"
    figures.mkdir(exist_ok=True)
    evidence=[]
    for item in picked.itertuples():
        win=windows.loc[windows.incident.eq(item.incident)].sort_values("ReceivedAt")
        if len(win)!=item.window_300s_rows:
            raise ValueError(f"Window count mismatch: {item.incident}")
        parts={part:win.loc[win.phase.eq(part)] for part in ("before","during","after")}
        logs,alerts,commands=context(raw,item)
        figure(win,item,logs,commands,figures/(item.incident+".png"))
        row={"incident_id":item.incident,"family":item.family,"family_vi":FAMILIES.get(item.family,item.family),
             "start_utc":stamp(item.start_utc),"end_utc":stamp(item.end_utc),
             "start_ict":stamp(item.start_utc.tz_convert(TIMEZONE)),"end_ict":stamp(item.end_utc.tz_convert(TIMEZONE)),
             "marker_span_s":seconds(item.end_utc,item.start_utc),"tags":item.tags,"sources":item.provenance,
             "overlap_block":blocks[item.incident],"sample_counts":{p:len(d) for p,d in parts.items()},
             "states":{p:state_values(d,"SystemState") for p,d in parts.items()},
             "quality":"Đủ đối chiếu diễn biến" if len(win)>=6 and all(len(d)>0 for d in parts.values()) else
                        "Thiếu mẫu trong hoặc quanh marker",
             "temperature":stats(win,"Temperature"),"humidity":stats(win,"Humidity"),"mq2":stats(win,"SmokeRaw"),
             "flags":{col:flag_stats(win,col) for col in ("FlameDetected","FanOn","PumpOn","BuzzerOn")},
             "events":logs,"alerts":alerts,"commands":commands,
             "hypothesis":("Chủ dự án đã xác nhận một lượt thử gas ở Phase 6A." if item.user_gas_confirmation else
                           HINTS.get(item.family,"Cần đối chiếu thực tế."))}
        evidence.append(row)
    identity=hashlib.sha256((sha(v2)+sha(analysis/"INCIDENT_CATALOG_PRIVATE.csv")).encode()).hexdigest()
    header={"version":VERSION,"cohort_sha256":identity,"source_v2_sha256":sha(v2),
            "incident_count":len(evidence),"labels":LABELS,"incidents":evidence}
    dump(review_dir/"INCIDENT_REVIEW_PRIVATE.json",header)
    flat=[]
    nested={"sample_counts","states","temperature","humidity","mq2","flags","events","alerts","commands"}
    for r in evidence:
        flat.append({k:json.dumps(v,ensure_ascii=False,separators=(",",":")) if k in nested else v for k,v in r.items()})
    write_csv(review_dir/"INCIDENT_REVIEW_CATALOG.csv",flat)
    write_csv(review_dir/"INCIDENT_ANNOTATION_TEMPLATE.csv",
              [{k:i["incident_id"] if k=="incident_id" else "" for k in ANNOTATION_COLUMNS} for i in evidence],
              ANNOTATION_COLUMNS)
    return header


def inherited():
    return {"incident_id":"I123","labels":["GAS_SENSOR_TEST"],"confidence":"HIGH",
            "notes":"Kế thừa Phase 6A. Một lượt thử khí được chủ dự án xác nhận, gồm hai nhịp giảm AO.",
            "reference":"","same_trial_as":"","updated_at_utc":"","provenance":"USER_CONFIRMED"}


def validate_export(path,cohort):
    if path is None:
        return []
    identifiers={r["incident_id"] for r in cohort["incidents"]}
    if path.suffix.lower()==".json":
        data=read_json(path)
        if data.get("version")!=VERSION or data.get("cohort_sha256")!=cohort["cohort_sha256"]:
            raise ValueError("Annotation export belongs to a different cohort")
        rows=data["annotations"]
    elif path.suffix.lower()==".csv":
        rows=read_csv(path)
        if not rows or any(r.get("cohort_sha256")!=cohort["cohort_sha256"] for r in rows):
            raise ValueError("Use the cohort-bound CSV from the review tool")
    else:
        raise ValueError("Expected a JSON or CSV export")
    accepted=[]
    seen=set()
    for row in rows:
        key=row["incident_id"]
        if key not in identifiers or key in seen:
            raise ValueError("Annotation ID is unknown or duplicated")
        seen.add(key)
        if key=="I123":
            continue
        labels=row["labels"].split("|") if isinstance(row["labels"],str) else row["labels"]
        if not isinstance(labels,list) or not labels or set(labels)-LABELS.keys() or len(set(labels))!=len(labels):
            raise ValueError(f"Invalid labels for {key}")
        if "UNKNOWN" in labels and len(labels)>1:
            raise ValueError(f"UNKNOWN must be exclusive: {key}")
        confidence=row.get("confidence") or ("UNKNOWN" if labels==["UNKNOWN"] else "")
        if confidence not in ("LOW","MEDIUM","HIGH","UNKNOWN") or (labels!=["UNKNOWN"] and confidence=="UNKNOWN"):
            raise ValueError(f"Invalid confidence for {key}")
        linked=row.get("same_trial_as","").strip()
        if linked and (linked not in identifiers or linked==key):
            raise ValueError("Invalid same-trial link")
        reference=row.get("reference","").strip()
        accepted.append({"incident_id":key,"labels":labels,"confidence":confidence,
                         "notes":row.get("notes","").strip(),"reference":reference,"same_trial_as":linked,
                         "updated_at_utc":row.get("updated_at_utc",""),
                         "provenance":"UNKNOWN" if labels==["UNKNOWN"] else "USER_CONFIRMED_WITH_REFERENCE"
                                      if reference else "USER_CONFIRMED"})
    return accepted


def spreadsheet_safe(value):
    if isinstance(value,str) and value.lstrip().startswith(("=","+","-","@")):
        return "'"+value
    return value


def assemble(prior,out,cohort,export,previous=None):
    v3=out/"AN_TAM_REAL_V3"
    v3.mkdir(exist_ok=True)
    imported=validate_export(export,cohort)
    saved={} if previous is None else {r["incident_id"]:r for r in validate_export(previous,cohort)}
    saved.update({row["incident_id"]:row for row in imported})
    saved["I123"]=inherited()
    rows=[]
    for item in cohort["incidents"]:
        key=item["incident_id"]
        empty={"incident_id":key,"labels":["UNKNOWN"],"confidence":"UNKNOWN","notes":"","reference":"",
               "same_trial_as":"","updated_at_utc":"","provenance":"UNVERIFIED"}
        rows.append({**saved.get(key,empty),"review_status":"REVIEWED" if key in saved else "PENDING",
                     "overlap_block":item["overlap_block"],"independent_ground_truth":False,
                     "physical_onset_utc":"","physical_onset_status":"UNKNOWN"})
    confirmed=[r for r in rows if r["provenance"].startswith("USER_CONFIRMED")]
    per_label=Counter(l for r in confirmed for l in r["labels"])
    parent={r["incident_id"]:r["incident_id"] for r in rows}
    def find(x):
        while parent[x]!=x:
            x=parent[x]
        return x
    for row in rows:
        if row["same_trial_as"]:
            parent[find(row["incident_id"])]=find(row["same_trial_as"])
    for row in rows:
        row["user_declared_trial_group"]=find(row["incident_id"])
    for name in ("USER_ANNOTATION_RESULTS.csv","INCIDENT_ANNOTATIONS.csv"):
        where=out if name.startswith("USER_") else v3
        write_csv(where/name,[{k:spreadsheet_safe("|".join(v) if isinstance(v,list) else v)
                               for k,v in row.items()} for row in rows])
    dump(v3/"annotation_overlay.json",{"version":VERSION,"cohort_sha256":cohort["cohort_sha256"],"annotations":rows})
    dump(out/"ANNOTATION_RESUME.json",{"version":VERSION,"cohort_sha256":cohort["cohort_sha256"],
                                      "annotations":list(saved.values())})
    copyfile(prior/"analysis/AN_TAM_REAL_V2.csv.gz",v3/"FRAMES_INHERITED_V2.csv.gz")
    progress={"total":len(rows),"reviewed":len(saved),"confirmed":len(confirmed),"pending":len(rows)-len(saved),
              "explicit_unknown":sum(r["provenance"]=="UNKNOWN" for r in rows),
              "unknown_including_pending":sum(r["labels"]==["UNKNOWN"] for r in rows),
              "confirmed_trial_groups_after_user_links":len({find(r["incident_id"]) for r in confirmed}),
              "independent_ground_truth":0,"independent_fire":0,"verified_negative_exposure":0,
              "labels_confirmed":dict(per_label),"leakage_overlap_blocks":len({r["overlap_block"] for r in rows}),
              "supervised_an_tam_train_eligible":0,"supervised_an_tam_test_eligible":0,
              "cohort_sha256":cohort["cohort_sha256"],"owner_export_imported":export is not None}
    dump(out/"INCIDENT_ANNOTATION_PROGRESS.json",progress)
    return progress


def render(cohort,out):
    payload={**cohort,"inherited":inherited(),"resume":read_json(out/"ANNOTATION_RESUME.json")["annotations"]}
    for item in payload["incidents"]:
        picture=(out/"figures"/(item["incident_id"]+".png")).read_bytes()
        item["image"]="data:image/png;base64,"+base64.b64encode(picture).decode("ascii")
    blob=json.dumps(payload,ensure_ascii=False,separators=(",",":")).replace("<","\\u003c")
    template=(ROOT/"review_template.html").read_text(encoding="utf8")
    (out/"INCIDENT_34_REVIEW.html").write_text(template.replace("__PHASE6B_PAYLOAD__",blob),encoding="utf8")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prior",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--import-annotations",type=Path)
    parser.add_argument("--resume-annotations",type=Path)
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    cache=args.out/"INCIDENT_REVIEW_PRIVATE.json"
    cohort=read_json(cache) if cache.exists() else produce_review(args.prior,args.out)
    if cache.exists() and sha(verify(args.prior))!=cohort["source_v2_sha256"]:
        raise ValueError("Cached cohort references a different source")
    resume=args.resume_annotations or (args.out/"ANNOTATION_RESUME.json" if
              (args.out/"ANNOTATION_RESUME.json").exists() else None)
    progress=assemble(args.prior,args.out,cohort,args.import_annotations,resume)
    render(cohort,args.out)
    print(json.dumps(progress,ensure_ascii=False))
