"""Fetch authorized research data and normalize it without fitting models."""
import argparse
from collections import Counter
import csv
from datetime import datetime
import hashlib
import io
import json
import math
from pathlib import Path
import re
from urllib.request import urlopen
from zipfile import ZipFile

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = ROOT / "docs/audit/phase-2a/DATA_SCHEMA.json"
FIRMWARE_COMMIT = "e64d87d612f28992e25975fb9043c7719c431e71"
TWIN_CHECKPOINT = "8767703d661204d29c0f272a0bd2026ba85ba147"
PUBLIC = {
    "uci357": ("https://archive.ics.uci.edu/static/public/357/occupancy+detection.zip", "10.24432/C5X01N",
               "4ae3f46aa98eedff564a9f6924d1635173e2fd2c816004342a9be93076d3a81a"),
    "uci224": ("https://archive.ics.uci.edu/static/public/224/gas+sensor+array+drift+dataset.zip", "10.24432/C5RP6W",
               "91e8f466f202e7a093d657673ce47311c3e90416f7df3057966058961c351fe4"),
}
VERSION = 1


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def download(name, root):
    url, doi, digest = PUBLIC[name]
    root.mkdir(parents=True, exist_ok=True)
    target = root / (name + ".zip")
    if not target.exists():
        with urlopen(url, timeout=30) as response:
            if not response.url.startswith("https://archive.ics.uci.edu/"):
                raise ValueError("unexpected source location")
            data = response.read(64_000_001)
        if len(data) > 64_000_000:
            raise ValueError("archive exceeds known bounded size")
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError("download does not match the reviewed version")
        temporary = root / (name + ".download")
        with temporary.open("xb") as file:
            file.write(data)
        temporary.replace(target)
    actual = sha(target)
    if actual != digest:
        raise ValueError("local raw copy does not match the manifest")
    return dict(dataset_id=name, file=target.name, bytes=target.stat().st_size, sha256=actual,
                original_url=url, doi=doi, license="CC-BY-4.0")


def common(source, name, group, row_id, label_source):
    return dict(schema_version=VERSION, source_type=source, dataset_id=name, group_id=group,
                row_id=str(row_id), label_source=label_source, sensor_quality={},
                data_flags=[], device_id=None, firmware_version=None, rule_version=None, scenario_id=None,
                incident_id=None, boot_id=None, boot_epoch=None, sequence=None,
                timestamp=None, receive_timestamp=None, simulation_ms=None, clock="UNKNOWN",
                temperature=None, humidity=None, gas_adc=None, flame_raw=None, flame_confirmed=None,
                device_state=None, operation_mode=None, fan_output=None, pump_output=None, buzzer_output=None,
                led_output=None, rule_id=None, event_id=None, event_type=None, label=None, features={})


def number(value):
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return None
    return parsed if math.isfinite(parsed) else None


def occupancy(archive):
    with ZipFile(archive) as data:
        sources = sorted(name for name in data.namelist() if Path(name).name in
                         ("datatraining.txt", "datatest.txt", "datatest2.txt"))
        if len(sources) != 3:
            raise ValueError("expected the three original occupancy sessions")
        for name in sources:
            group = Path(name).stem
            previous = None
            seen = set()
            reader = csv.reader(io.TextIOWrapper(data.open(name), encoding="utf-8-sig"))
            columns = ["source_row_id",*next(reader)]
            for index, values in enumerate(reader, 1):
                item = dict(zip(columns,values,strict=True))
                row = common("PUBLIC_REAL", "uci357", group, index, "SOURCE_OCCUPANCY_CAMERA")
                date = datetime.fromisoformat(item["date"])
                row.update(timestamp=date.isoformat(), clock="SOURCE_LOCAL_UNSPECIFIED_ZONE",
                           temperature=number(item["Temperature"]), humidity=number(item["Humidity"]),
                           label=int(item["Occupancy"]))
                for column, field in (("CO2", "co2_ppm"), ("Light", "light_lux"), ("HumidityRatio", "humidity_ratio_kg_kg")):
                    row["features"][field] = number(item[column])
                row["sensor_quality"] = {key:("MISSING" if row[key] is None else "OK") for key in ("temperature","humidity")}
                if date in seen:
                    row["data_flags"].append("DUPLICATE_TIMESTAMP")
                if previous is not None and date < previous:
                    row["data_flags"].append("OUT_OF_ORDER")
                previous = date
                seen.add(date)
                yield row


def drift(archive):
    with ZipFile(archive) as data:
        names = sorted(name for name in data.namelist() if re.fullmatch(r"batch\d+\.dat",Path(name).name,re.I))
        if len(names) != 10:
            raise ValueError("expected ten drift batches")
        for name in names:
            group = Path(name).stem.lower()
            for index, line in enumerate(data.open(name), 1):
                tokens = line.decode("ascii").split()
                if not tokens:
                    continue
                row = common("PUBLIC_REAL", "uci224", group, index, "SOURCE_GAS_CLASS")
                row["label"] = int(tokens[0])
                row["data_flags"].append("MISSING_TIMESTAMP")
                for token in tokens[1:]:
                    channel, value = token.split(":",1)
                    row["features"]["mos_feature_"+channel] = number(value)
                yield row


def simulated(trace, path):
    if trace["source"] != "SIMULATED" or not trace["deviceId"].startswith("SIM-"):
        raise ValueError("simulation input has incompatible origin")
    seen, latest, observed_events = set(), {}, set()
    trace_sha = sha(path)
    for index, point in enumerate(trace["timeline"], 1):
        for frame_index, frame in enumerate(point.get("frames", []), 1):
            if frame["channel"] not in ("telemetry","event"):
                continue
            payload = frame["payload"]
            if payload["deviceId"] != trace["deviceId"] or not frame["topic"].startswith("sim/device/" + trace["deviceId"] + "/"):
                raise ValueError("simulation wire identity mismatch")
            output = point["output"]
            boot_id, sequence = payload.get("bootId"), payload.get("sequence")
            epoch = payload.get("bootEpoch")
            row = common("SIMULATED","antam-twin-v3",path.stem,f"{index}:{frame_index}","FIRMWARE_RULE")
            row.update(device_id=trace["deviceId"], firmware_version=FIRMWARE_COMMIT, rule_version="V3",
                       scenario_id=path.stem, rule_fingerprint=trace["ruleSourceSha256"],
                       clock="SIMULATION_MONOTONIC", simulation_ms=point["atMs"], boot_id=boot_id,
                       boot_epoch=epoch, sequence=sequence, device_state=payload.get("state",point["after"]),
                       operation_mode=point["mode"], fan_output=output["fan"], pump_output=output["pump"],
                       buzzer_output=output["buzzer"], led_output={key:output[key] for key in ("red","green")},
                       rule_id=point.get("ruleId"), event_id=payload.get("sourceEventId"),
                       event_type=payload.get("eventType"))
            if frame["channel"] == "telemetry":
                row.update(temperature=payload.get("temperature"), humidity=payload.get("humidity"),
                           gas_adc=payload.get("smokeRaw"), flame_raw=payload.get("flameDetected"),
                           flame_confirmed=payload.get("flameConfirmed"))
                quality = payload.get("dhtQuality","MISSING")
                row["sensor_quality"] = {"temperature":quality,"humidity":quality}
                if quality in ("MISSING","INVALID","STALE"):
                    row["data_flags"].append(quality)
                key = (boot_id,sequence)
                if boot_id and sequence is not None:
                    if key in seen:
                        row["data_flags"].append("DUPLICATE")
                    if sequence < latest.get(boot_id,0):
                        row["data_flags"].append("OUT_OF_ORDER")
                    latest[boot_id] = max(sequence,latest.get(boot_id,0))
                    seen.add(key)
                row["features"]["wire_sampled_at_unix"] = payload.get("sampledAtUnix")
            elif row["event_id"]:
                if row["event_id"] in observed_events:
                    row["data_flags"].append("DUPLICATE")
                observed_events.add(row["event_id"])
            row["features"]["physical_output_confirmed"] = False
            row["features"]["trace_checkpoint"] = TWIN_CHECKPOINT
            row["features"]["trace_input_sha256"] = trace_sha
            yield row


def write_clean(rows, output):
    validator = Draft202012Validator(json.loads(SCHEMA.read_text(encoding="utf-8")))
    stats = dict(rows=0, sources=Counter(), labels=Counter(), missing=Counter(), flags=Counter(), groups=Counter())
    temporary = output.with_suffix(".part")
    with temporary.open("x",encoding="utf-8",newline="\n") as handle:
        for row in rows:
            validator.validate(row)
            stats["rows"] += 1
            stats["sources"][row["source_type"]] += 1
            stats["groups"][row["group_id"]] += 1
            if row["label"] is not None:
                stats["labels"][f"{row['label_source']}:{row['label']}"] += 1
            stats["flags"].update(row["data_flags"])
            stats["missing"].update(key for key in ("timestamp","temperature","humidity","gas_adc","flame_raw",
                                                    "incident_id","boot_id","sequence") if row[key] is None)
            handle.write(json.dumps(row,ensure_ascii=False,allow_nan=False,separators=(",",":"))+"\n")
    if not stats["rows"]:
        raise ValueError("input has no observations")
    temporary.replace(output)
    return dict(stats, output_sha256=sha(output))


def main(args):
    args.out.mkdir(parents=True, exist_ok=True)
    stats = {}
    if args.public:
        manifest = [download(name,args.out / "raw") for name in PUBLIC]
        for name, parser in (("uci357",occupancy),("uci224",drift)):
            raw = args.out / "raw" / (name+".zip")
            stats[name] = write_clean(parser(raw),args.out / (name+".ndjson"))
        (args.out / "RAW_MANIFEST.json").write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf-8")
    if args.twin:
        for path in args.twin:
            data = json.loads(path.read_text(encoding="utf-8"))
            stats[path.stem] = write_clean(simulated(data,path),args.out / (path.stem+".ndjson"))
    if args.real:
        # Input is already in canonical NDJSON and acquired outside this offline tool.
        def real_rows():
            for line in args.real.read_text(encoding="utf-8").splitlines():
                row = json.loads(line)
                if row["source_type"] != "AN_TAM_REAL":
                    raise ValueError("real-device import requires explicit provenance")
                yield row
        stats["antam-real"] = write_clean(real_rows(),args.out / "antam-real.ndjson")
    if not stats:
        raise ValueError("select at least one data source")
    (args.out / "DATA_STATS.json").write_text(json.dumps(stats,indent=2)+"\n",encoding="utf-8")
    print("PASS schema validation and statistics:", {name: values["rows"] for name,values in stats.items()})


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path,required=True)
    cli.add_argument("--public",action="store_true")
    cli.add_argument("--twin",type=Path,nargs="+")
    cli.add_argument("--real",type=Path)
    main(cli.parse_args())
