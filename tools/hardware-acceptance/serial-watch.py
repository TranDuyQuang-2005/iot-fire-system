"""Passively capture only approved diagnostic categories from the bench UART."""
import argparse
import re
import time

import serial

cli=argparse.ArgumentParser(description=__doc__)
cli.add_argument("--port",required=True)
cli.add_argument("--seconds",type=int,default=45)
cli.add_argument("--code-addresses",action="store_true")
args=cli.parse_args()
codes=[
    re.compile(r"\[STATE\] (NORMAL|HOT|WARNING|HIGH_RISK|FIRE|SUPPRESSING|POST_FIRE) -> (NORMAL|HOT|WARNING|HIGH_RISK|FIRE|SUPPRESSING|POST_FIRE)"),
    re.compile(r"\[WIFI\] Start/retry Wi-Fi connection"),
    re.compile(r"\[MQTT\] (Connected|Waiting for NTP time before TLS connection|Connect failed rc=-?\d+)"),
    re.compile(r"\[SAFETY\] PUMP_MAX_RUNTIME reached -> PUMP forced OFF"),
    re.compile(r"\[STORAGE\] (Durable store unavailable|Pump fence fault)"),
    re.compile(r"STATE=(NORMAL|HOT|WARNING|HIGH_RISK|FIRE|SUPPRESSING|POST_FIRE) MODE=(AUTO|MANUAL)"),
    re.compile(r"FAN=(ON|OFF) PUMP=(ON|OFF) BUZZER=(ON|OFF) WIFI=(ONLINE|OFFLINE) MQTT=(ONLINE|OFFLINE)"),
]
diagnostics = [
    (re.compile(r"rst:0x[0-9a-f]+\s*\(([A-Z0-9_]+)\)"), "BOOT_RESET"),
    (re.compile(r"(?:Stack canary watchpoint triggered|stack overflow)",re.I), "TASK_STACK_FAULT"),
    (re.compile(r"Brownout detector was triggered"), "BROWNOUT"),
    (re.compile(r"Guru Meditation Error"), "CPU_PANIC"),
    (re.compile(r"Task watchdog got triggered"), "TASK_WATCHDOG"),
    (re.compile(r"task_wdt:.*?\s-\s+(IDLE0|IDLE1|mqtt-io|durable-io|loopTask)\b"), "WATCHDOG_STARVED"),
    (re.compile(r"task_wdt:.*?CPU [01]:\s*(IDLE0|IDLE1|mqtt-io|durable-io|loopTask)\b"), "WATCHDOG_RUNNING"),
    (re.compile(r"ssl_client\.cpp.*-0x[0-9a-f]+",re.I), "TLS_CLIENT_ERROR"),
]
seen=0
with serial.Serial(baudrate=115200,timeout=0.5) as port:
    port.port=args.port
    port.dtr=False
    port.rts=False
    port.open()
    start=time.monotonic()
    while time.monotonic()-start<args.seconds:
        line=port.readline().decode("ascii",errors="ignore").strip()
        if args.code_addresses and line.startswith("Backtrace:"):
            codes_only=re.findall(r"(0x4[0-9a-f]{7}):0x[0-9a-f]+",line,re.I)
            if codes_only:
                print("BACKTRACE_PC "+" ".join(codes_only),flush=True)
            continue
        if any(allowed.fullmatch(line) for allowed in codes):
            print(f"{time.monotonic()-start:.3f}s {line}",flush=True)
            seen+=1
        else:
            for pattern,label in diagnostics:
                match=pattern.search(line)
                if match:
                    detail=" "+match[1] if match.lastindex else ""
                    print(f"{time.monotonic()-start:.3f}s {label}{detail}",flush=True)
                    seen+=1
                    break
print(f"Allowed serial diagnostics: {seen}")
