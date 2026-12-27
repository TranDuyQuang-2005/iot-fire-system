"""Collect a bounded, read-only An Tam snapshot and normalize real device data."""

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import re
from statistics import median
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from data import common, write_clean


PRODUCTION = "https://lmmqianbtgivdobqouwr.supabase.co/rest/v1/"
DEVICE = "ESP32_001"
ALIAS = "AN-TAM-01"
GROUP = "antam-device-01"
QUALITY = {"OK", "MISSING", "INVALID", "STALE", "UNKNOWN"}
DB_FIELDS = {
    "Temperature": "temperature", "Humidity": "humidity", "SmokeRaw": "smokeRaw",
    "FlameDetected": "flameDetected", "FlameConfirmed": "flameConfirmed",
    "SystemState": "systemState", "Mode": "mode", "FanOn": "fanOn",
    "PumpOn": "pumpOn", "BuzzerOn": "buzzerOn", "DhtOk": "dhtOk",
    "DhtQuality": "dhtQuality", "WifiRssi": "wifiRssi", "UptimeMs": "uptimeMs",
    "ReceivedAt": "receivedAt", "Id": "id",
}


def instant(value):
    # Python 3.10 accepts microseconds. PostgREST inputs can also come from .NET ticks.
    value = re.sub(r"\.(\d+)(?=Z$|[+-]\d{2}:\d{2}$)",
                   lambda fraction: "." + fraction[1][:6].ljust(6, "0"), value)
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.utcoffset() is None:
        raise ValueError("Timestamp requires an explicit timezone.")
    return parsed.astimezone(timezone.utc)


def get_rows(table, parameters, api_key):
    headers = {"apikey": api_key, "User-Agent": "AnTam-Research/1.0"}
    if api_key.startswith("eyJ"):
        headers["Authorization"] = "Bearer " + api_key
    request = Request(PRODUCTION + table + "?" + urlencode(parameters), headers=headers)
    try:
        with urlopen(request, timeout=15) as response:
            return json.load(response)
    except HTTPError as error:
        raise RuntimeError(f"Supabase GET {table} returned HTTP {error.code}") from None


def history(start, end, limit, api_key):
    devices = get_rows("Devices", {"DeviceCode": f"eq.{DEVICE}", "select": "Id"}, api_key)
    if len(devices) != 1:
        raise ValueError("Expected exactly one production device.")
    received_at = f"(ReceivedAt.gte.{start.isoformat()},ReceivedAt.lt.{end.isoformat()})"
    cursor = 0
    remaining = limit
    while remaining:
        count = min(remaining, 250)
        page = get_rows("SensorReadings", {
            "select": ",".join(DB_FIELDS), "DeviceId": f"eq.{devices[0]['Id']}",
            "and": received_at, "Id": f"gt.{cursor}", "order": "Id.asc", "limit": count,
        }, api_key)
        for row in page:
            yield {target: row.get(source) for source, target in DB_FIELDS.items()}
        remaining -= len(page)
        if len(page) < count:
            break
        cursor = page[-1]["Id"]


def finite(value):
    return type(value) in (float, int) and math.isfinite(value)


def boolean(value):
    return value if isinstance(value, bool) else None


def canonical(rows, dataset, firmware):
    previous_time = None
    seen = set()
    seen_timestamps = set()
    for ordinal, frame in enumerate(rows, 1):
        boot = frame.get("bootId")
        sequence = frame.get("sequence")
        framed = isinstance(boot, str) and type(sequence) is int and sequence > 0
        pseudoboot = hashlib.sha256(f"{ALIAS}:{boot}".encode()).hexdigest()[:16] if framed else None
        identity = (pseudoboot, sequence) if framed else (frame.get("id", ordinal),)
        flags = []
        received = instant(frame["receivedAt"])
        if identity in seen:
            flags.append("DUPLICATE")
        seen.add(identity)
        if received in seen_timestamps:
            flags.append("DUPLICATE_TIMESTAMP")
        seen_timestamps.add(received)
        if previous_time is not None and received < previous_time:
            flags.append("OUT_OF_ORDER")
        previous_time = received

        sampled = frame.get("sampledAtUnix")
        sample_time = datetime.fromtimestamp(sampled, timezone.utc) if type(sampled) is int and 1700000000 <= sampled <= 253402300799 else None
        lag = (received - sample_time).total_seconds() if sample_time else None
        if sample_time is None:
            flags.append("MISSING_TIMESTAMP")
        elif abs(lag) > 15:
            flags.append("STALE")
        temp, humidity, gas = (frame.get(key) for key in ("temperature", "humidity", "smokeRaw"))
        bad = (temp is not None and not finite(temp) or
               humidity is not None and (not finite(humidity) or not 0 <= humidity <= 100) or
               gas is not None and (type(gas) is not int or not 0 <= gas <= 4095))
        temp = temp if finite(temp) else None
        humidity = humidity if finite(humidity) and 0 <= humidity <= 100 else None
        gas = gas if type(gas) is int and 0 <= gas <= 4095 else None
        if bad:
            flags.append("INVALID")
        if any(value is None for value in (temp, humidity, gas, boolean(frame.get("flameDetected")))):
            flags.append("MISSING")

        quality = frame.get("dhtQuality")
        if quality not in QUALITY:
            quality = "INVALID" if frame.get("dhtOk") is False else "UNKNOWN"
        row = common("AN_TAM_REAL", dataset, GROUP, f"{dataset}:{ordinal}", "UNLABELED")
        row.update(clock="UTC", device_id=ALIAS, firmware_version=firmware, rule_version="V3",
                   boot_id=pseudoboot, boot_epoch=frame.get("bootEpoch"), sequence=sequence if framed else None,
                   timestamp=sample_time.isoformat() if sample_time else None, receive_timestamp=received.isoformat(),
                   temperature=temp, humidity=humidity, gas_adc=gas,
                   flame_raw=boolean(frame.get("flameDetected")), flame_confirmed=boolean(frame.get("flameConfirmed")),
                   sensor_quality={"dht": quality, "gas": "UNKNOWN" if gas is not None else "MISSING"},
                   device_state=frame.get("systemState"), operation_mode=frame.get("mode"),
                   fan_output=boolean(frame.get("fanOn")), pump_output=boolean(frame.get("pumpOn")),
                   buzzer_output=boolean(frame.get("buzzerOn")), label=None, data_flags=flags,
                   features={"sample_to_worker_s": lag, "wifi_rssi": frame.get("wifiRssi"),
                             "uptime_ms": frame.get("uptimeMs"), "physical_output_confirmed": False})
        yield row


def p95(values):
    return sorted(values)[math.ceil(len(values) * .95) - 1] if values else None


def profile(rows):
    times = [instant(row["receive_timestamp"]) for row in rows]
    intervals = [(b - a).total_seconds() for a, b in zip(times, times[1:])]
    positive = [value for value in intervals if value > 0]
    typical = median(positive) if positive else None
    sensors = {}
    for field in ("temperature", "humidity", "gas_adc"):
        values = [row[field] for row in rows if row[field] is not None]
        deltas = [abs(a[field] - b[field]) for a, b, seconds in zip(rows, rows[1:], intervals)
                  if a[field] is not None and b[field] is not None and typical and 0 < seconds <= 3 * typical]
        sensors[field] = {"min": min(values, default=None), "max": max(values, default=None),
                          "adjacent_abs_delta_p95": p95(deltas), "missing": len(rows) - len(values)}
    skew = [row["features"]["sample_to_worker_s"] for row in rows if row["timestamp"]]
    return {
        "first_received_utc": min(times).isoformat(), "last_received_utc": max(times).isoformat(),
        "interval_median_s": typical, "interval_p95_s": p95(positive),
        "gaps_over_3x_median": sum(seconds > 3 * typical for seconds in intervals) if typical else None,
        "lag_s": {"min": min(skew, default=None), "max": max(skew, default=None),
                  "absolute_p95": p95([abs(value) for value in skew])},
        "gas_at_0_or_4095": sum(row["gas_adc"] in (0, 4095) for row in rows),
        "dht_quality": Counter(row["sensor_quality"]["dht"] for row in rows),
        "mode": Counter(row["operation_mode"] or "UNKNOWN" for row in rows),
        "state": Counter(row["device_state"] or "UNKNOWN" for row in rows),
        "flame_true": sum(row["flame_raw"] is True for row in rows),
        "reported_outputs_on": {field: sum(row[field] is True for row in rows)
                                for field in ("fan_output", "pump_output", "buzzer_output")},
        "sensors": sensors,
    }


def main(args):
    if not args.live and not (args.since and args.until):
        raise ValueError("Supply a live capture or a bounded history interval.")
    if bool(args.since) != bool(args.until):
        raise ValueError("Supply both history boundaries.")
    args.out.mkdir(parents=True, exist_ok=True)
    stats = {}

    def write(dataset, source):
        rows = list(canonical(source, dataset, args.firmware))
        if not rows:
            raise ValueError(f"No observations for {dataset}.")
        path = args.out / (dataset + ".ndjson")
        stats[dataset] = {**write_clean(rows, path), **profile(rows)}

    if args.since:
        if not 1 <= args.limit <= 5000 or args.since >= args.until:
            raise ValueError("Require an ordered history interval and 1–5000 rows.")
        write("antam-production-history", history(args.since, args.until, args.limit, os.environ["ANTAM_SUPABASE_KEY"]))
    if args.live:
        frames = json.loads(args.live.read_text(encoding="utf-8"))["rows"]
        write("antam-production-live", (frame for frame in frames if frame.get("deviceId") == DEVICE))
    (args.out / "PRODUCTION_PROFILE.json").write_text(json.dumps(stats, indent=2, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--since", type=instant)
    parser.add_argument("--until", type=instant)
    parser.add_argument("--limit", type=int, default=1200)
    parser.add_argument("--live", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--firmware", required=True, help="Provenance supplied by the device owner.")
    main(parser.parse_args())
