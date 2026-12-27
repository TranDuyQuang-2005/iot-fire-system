"""Compare consented normal telemetry against the firmware host Twin, offline."""

import argparse
from datetime import datetime
import hashlib
import json
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trace", type=Path, required=True)
    parser.add_argument("--twin", type=Path, required=True)
    parser.add_argument("--firmware-source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--receive-time", action="store_true",
                        help="Use subsecond Worker timestamps for a passive production trace.")
    args = parser.parse_args()
    records = [json.loads(line) for line in args.trace.read_text(encoding="utf-8").splitlines()]
    time_field = "receive_timestamp" if args.receive_time else "timestamp"
    assert records and all(row["source_type"] == "AN_TAM_REAL" and row[time_field] for row in records)
    modes = {row["operation_mode"] for row in records}
    if args.receive_time:
        assert modes in ({"AUTO"}, {"MANUAL"}), "Require one steady mode for the observation"
        assert all(row["device_state"] == "NORMAL" and row["fan_output"] is False and
                   row["pump_output"] is False and row["buzzer_output"] is False for row in records)
    times = [datetime.fromisoformat(row[time_field]) for row in records]
    moments = [4001 + int((stamp - times[0]).total_seconds() * 1000) for stamp in times]
    assert sorted(set(moments)) == moments
    steps = [dict(atMs=at, temperature=row["temperature"], humidity=row["humidity"],
                  adc=row["gas_adc"], flame=row["flame_raw"])
             for at, row in zip(moments, records)]
    horizon = moments[-1] + 2400
    initial = dict(steps[0], atMs=1)
    if modes == {"MANUAL"}:
        initial["command"] = "SET_MANUAL_MODE"
    scenario = dict(deviceId="SIM-NORMAL-TRACE", untilMs=horizon, steps=[initial, *steps])
    result = subprocess.run([str(args.twin.resolve())], input=json.dumps(scenario), text=True,
                            capture_output=True, check=True, timeout=15)
    frames = json.loads(result.stdout)["frames"]
    pairs = []
    unpaired = []
    for index, (at, row) in enumerate(zip(moments, records)):
        next_at = moments[index + 1] if index + 1 < len(moments) else horizon + 1
        matching = [frame for frame in frames if at <= frame["atMs"] < next_at
                    and frame["sensor"]["adc"] == row["gas_adc"]
                    and abs(frame["sensor"]["temperature"] - row["temperature"]) <= 0.02
                    and abs(frame["sensor"]["humidity"] - row["humidity"]) <= 0.02]
        if not matching and args.receive_time:
            unpaired.append(index + 1)
            continue
        assert matching, f"No comparable sensor sample in Twin window {index + 1}"
        frame = matching[-1]
        pairs.append({"sample": index + 1, "relativeTwinMs": frame["atMs"] - 4001,
                      "stateMatches": frame["after"] == row["device_state"],
                      "modeMatches": frame["mode"] == row["operation_mode"],
                      "outputFlagsMatch": all(frame["output"][name] == row[name + "_output"]
                                              for name in ("fan", "pump", "buzzer")),
                      "dhtQualityMatches": ("OK" if frame["sensor"]["dhtOk"] else "INVALID") ==
                                           row["sensor_quality"].get("dht", row["sensor_quality"].get("temperature")),
                      "flameMatches": frame["guard"]["flame"] == row["flame_raw"]
                                       and frame["guard"]["flameConfirmed"] == row["flame_confirmed"]})
    assert pairs, "No comparable sensor windows were found"
    checks = [name for name in pairs[0] if name.endswith(("Matches", "Match"))]
    summary = {"scope": "ORDINARY_NORMAL_TELEMETRY_ONLY", "timeAlignmentField": time_field, "ruleVersion": "V3",
               "traceFirmware": sorted({row["firmware_version"] for row in records}),
               "twinFirmwareSourceSha256": hashlib.sha256(args.firmware_source.read_bytes()).hexdigest(),
               "realObservedTransitions": sum(left["device_state"] != right["device_state"]
                                              for left, right in zip(records, records[1:])),
               "inputSamples": len(records), "pairedSamples": len(pairs), "unpairedSamples": unpaired,
               "matched": {key: sum(row[key] for row in pairs) for key in checks},
               "physicalTimingDeviationMs": None, "pairs": pairs}
    args.output.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    assert all(total == len(pairs) for total in summary["matched"].values()), "Twin parity mismatch"
    print(f"PASS steady-state parity across {len(pairs)}/{len(records)} paired telemetry windows")


if __name__ == "__main__":
    main()
