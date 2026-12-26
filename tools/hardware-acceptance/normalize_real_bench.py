"""Normalize explicitly authorized bench observations as pseudonymous AN_TAM_REAL."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"phase-2a"))
from data import common, write_clean


def convert(observations, binary_hash):
    seen = set()
    last = {}
    for index, sample in enumerate(observations,1):
        frame = common("AN_TAM_REAL","antam-real-bench-v1","bench-ordinary","row-"+str(index),"FIRMWARE_RULE")
        boot = sample["bootId"]
        sequence = sample["sequence"]
        measurement = sample.get("sampledAtUnix")
        frame.update(firmware_version="sha256:"+binary_hash,rule_version="V3",
                     device_id="ANTAM-BENCH-01",boot_id=boot,boot_epoch=sample.get("bootEpoch"),sequence=sequence,
                     receive_timestamp=sample["receiveTimestamp"],device_state=sample["state"],operation_mode=sample["mode"],
                     fan_output=sample.get("fanOn"),pump_output=sample.get("pumpOn"),buzzer_output=sample.get("buzzerOn"),
                     temperature=sample.get("temperature"),humidity=sample.get("humidity"),gas_adc=sample.get("smokeRaw"),
                     flame_raw=sample.get("flameDetected"),flame_confirmed=sample.get("flameConfirmed"))
        if measurement is None:
            frame["data_flags"].append("MISSING_TIMESTAMP")
        else:
            frame.update(timestamp=datetime.fromtimestamp(measurement,timezone.utc).isoformat(),clock="UTC")
        quality=sample.get("dhtQuality","UNKNOWN")
        frame["sensor_quality"]={"temperature":quality,"humidity":quality}
        if quality in ("MISSING","INVALID","STALE"):
            frame["data_flags"].append(quality)
        if (boot,sequence) in seen:
            frame["data_flags"].append("DUPLICATE")
        if sequence < last.get(boot,0):
            frame["data_flags"].append("OUT_OF_ORDER")
        last[boot]=max(sequence,last.get(boot,0))
        seen.add((boot,sequence))
        frame["features"]={"firmware_binary_sha256":binary_hash,"physical_actuator_confirmed":False,
                           "provenance":"CONSENTED_ORDINARY_BENCH"}
        yield frame


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--input",type=Path,required=True)
    cli.add_argument("--firmware",type=Path,required=True)
    cli.add_argument("--output",type=Path,required=True)
    cli.add_argument("--stats",type=Path,required=True)
    args=cli.parse_args()
    data=json.loads(args.input.read_text(encoding="utf-8"))
    binary=hashlib.sha256(args.firmware.read_bytes()).hexdigest()
    stats=write_clean(convert(data,binary),args.output)
    args.stats.write_text(json.dumps(stats,indent=2)+"\n",encoding="utf-8")
