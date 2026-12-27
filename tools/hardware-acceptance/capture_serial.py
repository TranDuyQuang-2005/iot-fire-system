"""Capture only the explicitly approved 30-second ordinary-environment UART window."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys
import time

import serial

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"phase-2a"))
from data import common, write_clean


def rows(port, firmware):
    checksum=hashlib.sha256(firmware.read_bytes()).hexdigest()
    row=None
    with serial.Serial(baudrate=115200,timeout=.25) as connection:
        connection.port=port
        connection.dtr=False
        connection.rts=False
        connection.open()
        start=time.monotonic()
        while time.monotonic()-start<30:
            line=connection.readline().decode("ascii",errors="ignore").strip()
            if time.monotonic()-start>=30:
                break
            state=re.fullmatch(r"STATE=(\w+) MODE=(AUTO|MANUAL)",line)
            if state:
                row=None
                if state[1] not in ("NORMAL","HOT"):
                    continue
                row=common("AN_TAM_REAL","antam-real-bench-v1","uart-ordinary",f"{time.monotonic()-start:.3f}",
                           "FIRMWARE_RULE")
                row.update(device_id="ANTAM-BENCH-01",firmware_version="e64d87d612f28992e25975fb9043c7719c431e71",
                           rule_version="V3",clock="UNKNOWN",device_state=state[1],operation_mode=state[2])
                row["data_flags"].append("MISSING_TIMESTAMP")
                row["features"].update(provenance="CONSENTED_ORDINARY_BENCH_UART",
                                       firmware_binary_sha256=checksum,physical_actuator_confirmed=False)
                continue
            if row is None:
                continue
            climate=re.fullmatch(r"TEMP=(-?[0-9.]+)C HUM=([0-9.]+)% dT/dt=(-?[0-9.]+|nan) C/s",line,re.I)
            if climate:
                row.update(temperature=float(climate[1]),humidity=float(climate[2]))
                row["sensor_quality"].update(temperature="OK",humidity="OK")
                continue
            if line=="DHT22=ERROR":
                row["sensor_quality"].update(temperature="INVALID",humidity="INVALID")
                row["data_flags"].append("INVALID")
                continue
            smoke=re.fullmatch(r"MQ2_AO=(\d+) MQ2_DO=\d+ GAS=(YES|NO) CRITICAL=(YES|NO)",line)
            if smoke:
                if smoke[2]=="YES" or smoke[3]=="YES":
                    row=None
                else:
                    row["gas_adc"]=int(smoke[1])
                continue
            flame=re.fullmatch(r"FLAME_DO=\d+ DETECTED=(YES|NO) CONFIRMED=(YES|NO)",line)
            if flame:
                if flame[1]=="YES" or flame[2]=="YES":
                    row=None
                else:
                    row.update(flame_raw=False,flame_confirmed=False)
                continue
            values=re.fullmatch(r"FAN=(ON|OFF) PUMP=(ON|OFF) BUZZER=(ON|OFF) WIFI=(ONLINE|OFFLINE) MQTT=(ONLINE|OFFLINE)",line)
            if values:
                if row["gas_adc"] is not None and row["flame_raw"] is False and row["sensor_quality"]:
                    row.update(fan_output=values[1]=="ON",pump_output=values[2]=="ON",buzzer_output=values[3]=="ON",
                               receive_timestamp=datetime.now(timezone.utc).isoformat())
                    row["features"].update(wifi=values[4],mqtt=values[5])
                    yield row
                row=None


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--port",required=True)
    cli.add_argument("--firmware",type=Path,required=True)
    cli.add_argument("--output",type=Path,required=True)
    cli.add_argument("--stats",type=Path,required=True)
    args=cli.parse_args()
    data=write_clean(rows(args.port,args.firmware),args.output)
    args.stats.write_text(json.dumps(data,indent=2)+"\n",encoding="utf-8")
    print("PASS authorized UART observations normalized: "+str(data["rows"]))
