"""Derive auditable, incident-level research annotations from the preserved snapshot."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from shutil import copyfile
from zipfile import ZipFile

import pandas as pd


CORE = ("Temperature", "Humidity", "SmokeRaw", "FlameDetected", "FlameConfirmed",
        "SystemState", "Mode", "FanOn", "PumpOn", "BuzzerOn", "DhtQuality", "DhtOk",
        "WifiRssi", "UptimeMs")
OUTPUTS = ("FanOn", "PumpOn", "BuzzerOn")
FIRE = {"FIRE", "SUPPRESSING", "POST_FIRE"}
DONE = {"APPLIED", "ACKNOWLEDGED"}
TAGS = {
    "DEVICE_OFFLINE": "NETWORK_DISCONNECT", "DEVICE_ONLINE": "NETWORK_RECOVERY",
    "SMOKE_WARNING": "FIRMWARE_SMOKE_WARNING", "FIRE_DETECTED": "RULE_REPORTED_FIRE",
    "FIRE_CLEARED": "RULE_FIRE_CLEARED", "FIRE_SUPPRESSING": "RULE_REPORTED_FIRE",
}
GAS_ADC_LIMIT = 2000             # Inherited Phase 6A research marker, separate from firmware thresholds.
RAIL = 4095
TZ = "Asia/Ho_Chi_Minh"


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def verified_handover(root, name):
    path = root / name
    if sha(path) != path.with_suffix(".zip.sha256").read_text().split()[0]:
        raise ValueError(f"Checksum failed for {path.name}")
    with ZipFile(path) as archive:
        index = dict(line.split("  ", 1)[::-1] for line in archive.read("MANIFEST.sha256").decode().splitlines())
        if len(archive.namelist()) != len(index) + 1 or set(archive.namelist()) != set(index) | {"MANIFEST.sha256"}:
            raise ValueError("Unexpected handover inventory")
        if archive.testzip() or any(sha256(archive.read(n)).hexdigest() != h for n, h in index.items()):
            raise ValueError("Handover member integrity failed")
    return index


def evidence_inputs(a, b):
    zip_a = verified_handover(a, "An-Tam-Phase-6A-Historical-Data-AI-Handover.zip")
    zip_b = verified_handover(b, "An-Tam-Phase-6B-Incident-Annotation-Dataset-Handover.zip")
    review = b / "review"
    sub = "docs/research/phase-6b/"
    for filename in ("INCIDENT_REVIEW_PRIVATE.json", "AN_TAM_REAL_V3/annotation_overlay.json",
                     "AN_TAM_REAL_V3/FRAMES_INHERITED_V2.csv.gz"):
        if sha(review / filename) != zip_b[sub + filename]:
            raise ValueError(f"Local Phase 6B input changed: {filename}")
    frames = review / "AN_TAM_REAL_V3/FRAMES_INHERITED_V2.csv.gz"
    if sha(frames) != zip_a["evidence/analysis/AN_TAM_REAL_V2.csv.gz"]:
        raise ValueError("V2 and V3 frame snapshots differ")
    raw = a / "raw"
    for entry in read_json(raw / "SNAPSHOT_MANIFEST.json")["tables"]:
        if sha(raw / (entry["table"] + ".csv")) != entry["sha256"]:
            raise ValueError("Raw snapshot digest differs")
    return frames, raw, read_json(review / "INCIDENT_REVIEW_PRIVATE.json"), read_json(
        review / "AN_TAM_REAL_V3/annotation_overlay.json")


def load_csv(raw, name, times):
    df = pd.read_csv(raw / f"{name}.csv")
    for time in times:
        df[time] = pd.to_datetime(df[time], format="ISO8601", utc=True)
    df = df.sort_values(times[0], kind="stable").reset_index(drop=True)
    df["key"] = [f"{name[0]}{i+1:05d}" for i in range(len(df))]
    return df


def stamps(value):
    return {"utc": value.isoformat(), "ict": value.tz_convert(TZ).isoformat()} if pd.notna(value) else None


def bounds(df, clock, start, end):
    return df.loc[df[clock].between(start, end)]


def values(s):
    return list(dict.fromkeys(s.dropna().astype(str)))


def dht_bad(df):
    return (df.DhtOk.ne(True) | df.DhtQuality.fillna("").str.upper().isin({"INVALID", "MISSING", "STALE"})
            | df.Temperature.isna() | df.Humidity.isna())


def phase_profile(df):
    good = df.loc[~dht_bad(df)]
    def channel(rows, field):
        s = rows[field].dropna()
        if s.empty:
            return None
        return {"min": float(s.min()), "max": float(s.max()),
                "first_to_last": round(float(s.iloc[-1] - s.iloc[0]), 6)}
    return {
        "rows": len(df), "state_path": values(df.SystemState), "modes": values(df.Mode),
        "temperature_dht_valid": channel(good, "Temperature"),
        "humidity_dht_valid": channel(good, "Humidity"), "mq2": channel(df, "SmokeRaw"),
        "wifi_rssi": channel(df, "WifiRssi"), "uptime_ms": channel(df, "UptimeMs"),
        "flame_positive": int(df.FlameDetected.eq(True).sum()),
        "flame_confirmed_positive": int(df.FlameConfirmed.eq(True).sum()),
        "outputs_on_counts": {key: int(df[key].eq(True).sum()) for key in OUTPUTS},
        "dht_unusable": int(dht_bad(df).sum()), "adc_rail_rows": int(df.SmokeRaw.eq(RAIL).sum()),
        "adc_out_of_range": int((df.SmokeRaw.notna() & ~df.SmokeRaw.between(0, RAIL)).sum()),
        "adc_missing": int(df.SmokeRaw.isna().sum()),
        "duplicate_receive_rows": int(df.ReceivedAt.duplicated(keep=False).sum()),
    }


def mark_frames(telemetry):
    f = telemetry.copy()
    f["receive_gap_s"] = f.ReceivedAt.diff().dt.total_seconds()
    before = f.UptimeMs.shift()
    # The absence of this signature does not rule out a reboot during an unobserved interval.
    f["uptime_collapse"] = (before.sub(f.UptimeMs).ge(60_000) & f.UptimeMs.between(0, 120_000)
                            & before.lt(4_294_967_296 - 120_000) & f.receive_gap_s.gt(0))
    f["boot_segment"] = f.uptime_collapse.cumsum()
    for field in ("SystemState", "Mode", *OUTPUTS):
        f[f"edge_{field}"] = (f[field].notna() & f[field].shift().notna() & f[field].ne(f[field].shift())
                               & ~f.uptime_collapse & f.receive_gap_s.between(0.001, 30))
    return f


def boot_for_core(f, core, start, end, family):
    hits = core.loc[core.uptime_collapse]
    # For a backend network marker, a receive just outside the reported endpoint is contextual.
    if family == "connectivity" and (end - start).total_seconds() <= 300:
        nearby = bounds(f, "ReceivedAt", end, end + pd.Timedelta(seconds=15))
        hits = pd.concat((hits, nearby.loc[nearby.uptime_collapse])).drop_duplicates("key")
    return hits


def timeline(events, alerts, commands, core, begin, end):
    pad = pd.Timedelta(seconds=30)
    rows = []
    for row in bounds(events, "clock", begin - pad, end + pad).itertuples():
        rows.append({"ref": row.key, "source": "event", "kind": row.EventType, "clock": stamps(row.clock),
                     "clock_basis": "device_occurred" if pd.notna(row.OccurredAt) else "database_receive",
                     "device_occurred": stamps(row.OccurredAt), "device_sent": stamps(row.SentAt),
                     "database_receive": stamps(row.CreatedAt), "core": bool(begin <= row.clock <= end),
                     "state": row.State, "historical": bool(row.Historical)})
    for row in bounds(alerts, "CreatedAt", begin - pad, end + pad).itertuples():
        rows.append({"ref": row.key, "source": "alert", "kind": row.Type, "clock": stamps(row.CreatedAt),
                     "clock_basis": "database_receive", "database_receive": stamps(row.CreatedAt),
                     "core": bool(begin <= row.CreatedAt <= end)})
    for row in bounds(commands, "RequestedAt", begin - pad, end + pad).itertuples():
        rows.append({"ref": row.key, "source": "command", "kind": row.CommandType,
                     "clock": stamps(row.RequestedAt), "clock_basis": "request",
                     "executed": stamps(row.ExecutedAt), "status": row.Status,
                     "verified_on_site_field": bool(row.VerifiedOnSite) if pd.notna(row.VerifiedOnSite) else None,
                     "core": bool(begin <= row.RequestedAt <= end)})
    for row in core.itertuples():
        kinds = [key for key in ("SystemState", "Mode", *OUTPUTS) if getattr(row, f"edge_{key}")]
        if row.uptime_collapse or kinds or bool(row.FlameDetected) or 0 <= row.SmokeRaw <= GAS_ADC_LIMIT:
            rows.append({"ref": row.key, "source": "telemetry", "kind": "|".join(kinds) or "SENSOR_OR_UPTIME",
                         "clock": stamps(row.ReceivedAt), "clock_basis": "database_receive", "core": True,
                         "reported_state": row.SystemState, "reported_mode": row.Mode,
                         "uptime_collapse": bool(row.uptime_collapse)})
    return sorted(rows, key=lambda x: (pd.Timestamp(x["clock"]["utc"]), x["ref"]))


def classify(core, links, item, boot_hits):
    primary = [row for row in links if row["core"]]
    obs, candidates, caveats = set(), set(), []
    log_strong = False
    for evidence in primary:
        kind = evidence["kind"]
        if evidence["source"] in {"event", "alert"} and kind in TAGS:
            mapped = TAGS[kind]
            obs.add(mapped)
            log_strong = True
            if mapped in {"NETWORK_DISCONNECT", "NETWORK_RECOVERY", "RULE_REPORTED_FIRE"}:
                candidates.add(mapped)
        if evidence["source"] != "command":
            continue
        obs.add(kind + ":" + evidence["status"])
        if evidence["status"] not in DONE:
            caveats.append(f"{kind}: acknowledged execution is absent for {evidence['status']}")
            continue
        log_strong = True
        if kind == "RESET_ALARM":
            candidates.add("RESET_ACTIVITY")
        for load in ("PUMP", "FAN", "BUZZER"):
            if kind in {f"{load}_ON", f"{load}_OFF"}:
                candidates.add(f"MANUAL_{load}_COMMAND")
    family = item["family"]
    if family == "telemetry_gap":
        obs.add("TELEMETRY_RECEIPT_GAP")
        if "NETWORK_DISCONNECT" not in candidates:
            candidates.add("NETWORK_DISCONNECT")
            caveats.append("Inferred receipt interruption; physical link and power state unknown")
    if core.SystemState.isin(FIRE).any() and family in {"safety_fire", "actuator_command"}:
        obs.add("FIRMWARE_FIRE_STATE_PATH")
        if core.SystemState.isin({"FIRE", "SUPPRESSING"}).any():
            candidates.add("RULE_REPORTED_FIRE")
    if core.FlameDetected.eq(True).any():
        obs.add("FLAME_FLAG_POSITIVE")
        candidates.add("FLAME_SENSOR_RESPONSE")
        caveats.append("Exposure, hardware fault and optical interference remain unresolved")
    elif "RULE_REPORTED_FIRE" in candidates:
        caveats.append("Firmware state/log cannot establish physical fire")
    low = core.SmokeRaw.between(0, GAS_ADC_LIMIT)
    if low.any():
        obs.add("MQ2_LOW_ADC_PATTERN")
        candidates.add("GAS_SENSOR_RESPONSE")
        caveats.append("ADC response does not resolve species, concentration or smoke")
    elif "FIRMWARE_SMOKE_WARNING" in obs:
        caveats.append("Warning only; missing/rail-only contemporaneous ADC cannot establish a sensor response")
    quality = dht_bad(core)
    if quality.any() or (core.SmokeRaw.notna() & ~core.SmokeRaw.between(0, RAIL)).any():
        obs.add("SENSOR_QUALITY_FLAG")
        candidates.add("SENSOR_ANOMALY")
    valid = core.loc[~quality]
    if (len(valid) >= 3 and valid.Temperature.iloc[-1] - valid.Temperature.iloc[0] >= 2
            and valid.ReceivedAt.diff().dt.total_seconds().iloc[1:].le(30).all()
            and valid.boot_segment.nunique() == 1):
        obs.add("DHT_NET_RISE_GE_2C")
        candidates.add("TEMPERATURE_INCREASE")
    if not boot_hits.empty:
        obs.add("UPTIME_COLLAPSE_WITH_LOW_RESTART_VALUE")
        candidates.add("SYSTEM_STARTUP")
        caveats.append("Startup inference; initiating fault, power event and firmware build unknown")
    if any(core[f"edge_{key}"].any() for key in OUTPUTS):
        obs.add("FIRMWARE_OUTPUT_EDGE")
        if not any(tag.startswith("MANUAL_") for tag in candidates):
            caveats.append("Output flag is not proof of a manual request or physical actuator movement")
    if "NETWORK_DISCONNECT" in candidates or "NETWORK_RECOVERY" in candidates:
        caveats.append("Backend availability markers cannot isolate Wi-Fi, MQTT, power or ingestion")
    if "RESET_ACTIVITY" in candidates:
        caveats.append("Alarm reset command is separate from CPU restart")
    core_command = [x for x in primary if x["source"] == "command" and x["status"] in DONE]
    mode_command = any(x["kind"].startswith("SET_") for x in core_command)
    if mode_command:
        obs.add("MODE_COMMAND_LOGGED")
    if not candidates and mode_command:
        inferred = "UNKNOWN"  # The vocabulary intentionally has no dedicated mode-change phenomenon.
        activity = "MODE_COMMAND_LOGGED"
    elif not candidates:
        inferred = "UNKNOWN"
        activity = "FIRMWARE_SMOKE_WARNING" if "FIRMWARE_SMOKE_WARNING" in obs else "UNKNOWN"
    else:
        non_network = candidates - {"NETWORK_DISCONNECT", "NETWORK_RECOVERY"}
        if not non_network and "NETWORK_DISCONNECT" in candidates:
            inferred = "NETWORK_DISCONNECT"
        elif non_network == {"GAS_SENSOR_RESPONSE"} and "FIRMWARE_OUTPUT_EDGE" in obs:
            inferred = "GAS_SENSOR_RESPONSE"
        else:
            inferred = "MULTIPLE_ACTIVITIES" if len(candidates) > 1 else next(iter(candidates))
        activity = inferred
    if not candidates:
        level = "UNKNOWN"
    elif candidates <= {"NETWORK_DISCONNECT", "NETWORK_RECOVERY", "RULE_REPORTED_FIRE", "RESET_ACTIVITY",
                       "MANUAL_PUMP_COMMAND", "MANUAL_FAN_COMMAND", "MANUAL_BUZZER_COMMAND"} and log_strong:
        level = "CONFIRMED_LOG_ACTIVITY"
    elif (("FLAME_SENSOR_RESPONSE" in candidates and "RULE_REPORTED_FIRE" in candidates)
          or "SYSTEM_STARTUP" in candidates or low.any() or "SENSOR_ANOMALY" in candidates
          or "TEMPERATURE_INCREASE" in candidates):
        level = "HIGH_CONFIDENCE_INFERENCE"
    else:
        level = "LOW_CONFIDENCE_INFERENCE"
    grade = "CONFIRMED_LOG_ACTIVITY" if log_strong else ("HIGH_CONFIDENCE_INFERENCE" if obs else "UNKNOWN")
    return {"observed": sorted(obs), "observation_level": grade, "inferred": inferred,
            "supporting_phenomena": sorted(candidates), "phenomenon_level": level,
            "system_activity": activity, "alternatives": sorted(set(caveats))}


def session_groups(items):
    """Join only explicit same-trial links, matching primary markers, or tight corroborated relations."""
    parent = {r["incident_id"]: r["incident_id"] for r in items}
    by_id = {r["incident_id"]: r for r in items}
    edges = []
    def head(key):
        while parent[key] != key:
            key = parent[key]
        return key
    def join(a, b, basis):
        parent[max(head(a), head(b))] = min(head(a), head(b))
        edges.append({"a": a, "b": b, "basis": basis})
    def refs(r, source, kinds=None):
        return {x["ref"] for x in r["timeline"] if x["core"] and x["source"] == source
                and (kinds is None or x["kind"] in kinds)}
    for i, a in enumerate(items):
        aid = a["incident_id"]
        owner_link = a["owner_annotation"]["same_trial_as"]
        if owner_link:
            if owner_link not in by_id:
                raise ValueError("Owner same-trial link missing from cohort")
            join(aid, owner_link, "owner_declared_same_trial")
        for b in items[i+1:]:
            bid = b["incident_id"]
            families = {a["family"], b["family"]}
            shared_offline = refs(a, "event", {"DEVICE_OFFLINE"}) & refs(b, "event", {"DEVICE_OFFLINE"})
            shared_command = refs(a, "command", {"RESET_ALARM"}) & refs(b, "command", {"RESET_ALARM"})
            shared_fire = refs(a, "event", {"FIRE_CLEARED", "FIRE_SUPPRESSING"}) & refs(
                b, "event", {"FIRE_CLEARED", "FIRE_SUPPRESSING"})
            a0, a1 = pd.Timestamp(a["start"]["utc"]), pd.Timestamp(a["end"]["utc"])
            b0, b1 = pd.Timestamp(b["start"]["utc"]), pd.Timestamp(b["end"]["utc"])
            same_tight_window = max((a1-a0).total_seconds(), (b1-b0).total_seconds()) <= 45
            if shared_offline and families == {"network_gap", "connectivity"}:
                join(aid, bid, "same_offline_event_inside_receive_gap")
            elif shared_command and families == {"actuator_command", "reset"} and same_tight_window:
                join(aid, bid, "same_alarm_reset_request_inside_output_sequence")
            elif shared_fire and families == {"safety_fire", "actuator_command"} and same_tight_window:
                join(aid, bid, "same_rule_clear_or_suppress_log_in_short_output_sequence")
            elif (families == {"gas_smoke", "actuator_command"} and same_tight_window
                  and a["mq2_low_core_refs"] and set(a["mq2_low_core_refs"]) & set(b["mq2_low_core_refs"])):
                join(aid, bid, "shared_low_adc_telemetry_in_short_buzzer_sequence")
            elif families == {"mode_command", "actuator_command"}:
                mode, load = (a,b) if a["family"] == "mode_command" else (b,a)
                applied = [x for x in mode["timeline"] if x["source"] == "command" and x["core"]
                           and x["kind"] == "SET_MANUAL_MODE" and x["status"] in DONE]
                load_start = pd.Timestamp(load["start"]["utc"])
                if (any(0 <= (load_start - pd.Timestamp((x["executed"] or x["clock"])["utc"])).total_seconds() <= 10
                        for x in applied) and "MANUAL" in load["profiles"]["during"]["modes"]):
                    join(aid, bid, "logged_manual_mode_followed_by_command_and_manual_frame")
    return {key: "S-" + head(key) for key in parent}, edges


def csv_rows(path, records):
    pd.DataFrame(records).to_csv(path, index=False, encoding="utf-8-sig", lineterminator="\n")


def run(a, b, out):
    inherited, raw, cohort, overlay = evidence_inputs(a, b)
    if overlay["cohort_sha256"] != cohort["cohort_sha256"] or len(cohort["incidents"]) != 34:
        raise ValueError("V3 annotation cohort differs")
    owners = {r["incident_id"]: r for r in overlay["annotations"]}
    f = mark_frames(load_csv(raw, "SensorReadings", ("ReceivedAt",)))
    e = load_csv(raw, "Events", ("CreatedAt", "OccurredAt", "SentAt"))
    e["clock"] = e.OccurredAt.fillna(e.CreatedAt)
    alerts = load_csv(raw, "Alerts", ("CreatedAt",))
    commands = load_csv(raw, "Commands", ("RequestedAt", "ExecutedAt"))
    items = []
    out.mkdir(parents=True, exist_ok=True)
    for src in cohort["incidents"]:
        item = {**src, "family": "network_gap" if src["family"] == "telemetry_gap" else src["family"]}
        start, end = (pd.Timestamp(item[k]) for k in ("start_utc", "end_utc"))
        pad = pd.Timedelta(seconds=300)
        core = bounds(f, "ReceivedAt", start, end)
        before = f.loc[f.ReceivedAt.ge(start - pad) & f.ReceivedAt.lt(start)]
        after = f.loc[f.ReceivedAt.gt(end) & f.ReceivedAt.le(end + pad)]
        profiles = {name:phase_profile(frame) for name,frame in (("before",before),("during",core),("after",after))}
        links = timeline(e, alerts, commands, core, start, end)
        boot_hits = boot_for_core(f, core, start, end, item["family"])
        owner = owners[item["incident_id"]]
        evidence = classify(core, links, item, boot_hits)
        labels = [x for x in owner["labels"] if x != "UNKNOWN"]
        if (item["incident_id"] == "I123" and labels != ["GAS_SENSOR_TEST"]) or owner["independent_ground_truth"]:
            raise ValueError("This release expects Phase 6B owner scope and no audited independent labels")
        items.append({
            "incident_id": item["incident_id"], "family": item["family"], "start": stamps(start), "end": stamps(end),
            "duration_s": (end-start).total_seconds(), "source_tags": item["tags"], "overlap_group": item["overlap_block"],
            "profiles": profiles, "timeline": links, "boot_signature_refs": list(boot_hits.key),
            "mq2_low_core_refs": list(core.loc[core.SmokeRaw.between(0, GAS_ADC_LIMIT), "key"]),
            "owner_annotation": owner, "independent_confirmation": labels,
            "independent_evidence_level": "USER_CONFIRMED" if labels else "UNKNOWN",
            "physical_onset": None, "training_eligible": False, "test_eligible": False, **evidence,
        })
    groups, edges = session_groups(items)
    classification, evidence_rows, unknown = [], [], []
    for item in items:
        item["incident_group"] = groups[item["incident_id"]]
        item["usage"] = ("WEAKLY_LABELED" if item["inferred"] != "UNKNOWN"
                         else "SYSTEM_DESCRIPTION" if item["observed"] else "UNLABELED")
        item["replay_candidate"] = (item["profiles"]["during"]["rows"] >= 3
                                    and bool(set(item["supporting_phenomena"]) &
                                             {"GAS_SENSOR_RESPONSE","FLAME_SENSOR_RESPONSE","SENSOR_ANOMALY"}))
        row = {
            "incident_id": item["incident_id"], "family": item["family"],
            "start_utc": item["start"]["utc"], "end_utc": item["end"]["utc"],
            "start_ict": item["start"]["ict"], "end_ict": item["end"]["ict"], "duration_s": item["duration_s"],
            "system_observation_label": "|".join(item["observed"]) or "UNKNOWN",
            "phenomenon_label": item["inferred"], "system_activity": item["system_activity"],
            "supporting_phenomena": "|".join(item["supporting_phenomena"]),
            "observation_evidence_level": item["observation_level"], "phenomenon_evidence_level": item["phenomenon_level"],
            "independent_confirmation_label": "|".join(item["independent_confirmation"]) or "UNKNOWN",
            "independent_evidence_level": item["independent_evidence_level"],
            "provenance": "SNAPSHOT_SYSTEM_AND_TELEMETRY;V3_OWNER_INHERITANCE",
            "review_status": item["owner_annotation"]["review_status"], "incident_group": item["incident_group"],
            "overlap_group": item["overlap_group"], "usage": item["usage"], "replay_candidate": item["replay_candidate"],
            "training_eligible": item["training_eligible"], "test_eligible": item["test_eligible"],
            "samples_before": item["profiles"]["before"]["rows"], "samples_during": item["profiles"]["during"]["rows"],
            "samples_after": item["profiles"]["after"]["rows"],
            "alternatives_and_limits": " | ".join(item["alternatives"]),
        }
        classification.append(row)
        evidence_rows.append({**row, "profiles_json": json.dumps(item["profiles"], ensure_ascii=False),
                              "timeline_json": json.dumps(item["timeline"], ensure_ascii=False),
                              "boot_signature_refs": "|".join(item["boot_signature_refs"])})
        if item["inferred"] == "UNKNOWN":
            unknown.append(row)
    csv_rows(out / "INCIDENT_33_CLASSIFICATION.csv", [r for r in classification if r["incident_id"] != "I123"])
    csv_rows(out / "INCIDENT_EVIDENCE_MATRIX.csv", evidence_rows)
    csv_rows(out / "UNKNOWN_INCIDENTS.csv", unknown or pd.DataFrame(columns=list(classification[0])))
    v4 = out / "AN_TAM_REAL_V4"
    v4.mkdir(exist_ok=True)
    copyfile(inherited, v4 / "FRAMES_INHERITED_V3.csv.gz")
    csv_rows(v4 / "INCIDENT_ANNOTATIONS.csv", classification)
    write_json(v4 / "INCIDENT_OVERLAY.json", {"version":"AN_TAM_REAL_V4", "source_cohort_sha256":cohort["cohort_sha256"],
                                            "group_links":edges, "incidents":items})
    target = [r for r in items if r["incident_id"] != "I123"]
    summary = {
        "total": len(items), "target":len(target),
        "system_evidence_present": sum(bool(r["observed"]) for r in target),
        "system_log_activity": sum(r["observation_level"] == "CONFIRMED_LOG_ACTIVITY" for r in target),
        "phenomenon_classified":sum(r["inferred"] != "UNKNOWN" for r in target),
        "unknown_phenomenon":sum(r["inferred"] == "UNKNOWN" for r in target),
        "unknown_with_system_activity":sum(r["inferred"] == "UNKNOWN" and bool(r["observed"]) for r in target),
        "groups_descriptive":len(set(groups.values())), "group_edges":len(edges),
        "overlap_blocks":len({r["overlap_group"] for r in items}),
        "owner_confirmed_trials":len({r["incident_group"] for r in items if r["independent_confirmation"]}),
        "independent_fire":0, "independent_negative_exposure":0, "fire_train_eligible":0, "fire_test_eligible":0,
        "phenomenon_counts":dict(Counter(r["inferred"] for r in target)),
        "evidence_counts":dict(Counter(r["phenomenon_level"] for r in target)),
        "uptime_signature_distinct_frames":len({ref for r in items for ref in r["boot_signature_refs"]}),
        "frames_inherited_sha256":sha(inherited),
    }
    write_json(out / "INCIDENT_AGGREGATES.json", summary)
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ("phase6a", "phase6b", "out"):
        p.add_argument(f"--{arg}", type=Path, required=True)
    args = p.parse_args()
    run(args.phase6a, args.phase6b, args.out)
