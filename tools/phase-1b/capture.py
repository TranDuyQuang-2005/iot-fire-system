"""Validate passive bench observations and save a manifest. No serial connection."""
import argparse
import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

CASES = {f"HW-{i:02}" for i in range(1, 8)}
LAYERS = {"STIMULUS", "RAW", "CONFIRMED", "STATE", "LOGIC", "GPIO", "RELAY",
          "PUMP_OBSERVED", "WIFI", "MQTT", "NVS", "ANDROID"}


def capture(args):
    manifest = {
        "scope": args.source, "created_utc": datetime.now(timezone.utc).isoformat(),
        "commit": args.commit, "board": args.board, "fixture": args.fixture, "toolchain": args.toolchain,
        "binary_sha256": hashlib.sha256(args.binary.read_bytes()).hexdigest(),
        "test_environment": args.environment, "cases": {},
    }
    last = {}
    with args.observations.open(encoding="utf-8-sig", newline="") as data:
        for row in csv.DictReader(data):
            case, layer = row["case"], row["layer"]
            at = int(row["monotonic_us"])
            if case not in CASES or layer not in LAYERS or at < 0:
                raise ValueError("invalid case, observation layer or timestamp")
            run = row.get("run", "1")
            if not run or at < last.get((case,run),0):
                raise ValueError("nonmonotonic observations within one run")
            last[(case,run)] = at
            manifest["cases"].setdefault(case, []).append(dict(run=run,layer=layer,monotonic_us=at,value=row["value"]))
    if not last:
        raise ValueError("no bench observations")
    manifest["observations_sha256"] = hashlib.sha256(args.observations.read_bytes()).hexdigest()
    with args.output.open("x", encoding="utf-8") as file:
        json.dump(manifest, file, indent=2)
        file.write("\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", choices=("REAL_DEVICE_BENCH_UNREVIEWED","SYNTHETIC_CAPTURE_FIXTURE"), required=True)
    for opt in ("commit", "board", "fixture", "toolchain", "environment"):
        parser.add_argument("--" + opt, required=True)
    for opt in ("binary", "observations", "output"):
        parser.add_argument("--" + opt, required=True, type=Path)
    capture(parser.parse_args())
