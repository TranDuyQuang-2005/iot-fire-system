"""Finite-storage delivery model for queue evaluation and the labelled EN-54 replay."""

from collections import Counter, defaultdict
from dataclasses import dataclass, replace
from statistics import mean
import time
import tracemalloc

import numpy as np


POLICIES = ("send_once","durable_fifo","priority_fair","reserved","adaptive_reserved","adaptive_backpressure","coarse_telemetry")
INTEGRATION_POLICIES = ("original","send_once","durable_fifo","adaptive_reserved")
RECORD_BYTES = 128


@dataclass(frozen=True)
class Record:
    device: str
    seq: int
    offered: int
    critical: bool
    sample: object = None

    @property
    def key(self):
        return self.device,self.seq


@dataclass
class Pending:
    record: Record
    ready: int
    attempts: int = 0


@dataclass
class Outcome:
    metrics: dict
    commits: dict


def choose(entries,tick,priority,streak):
    eligible = [item for item in entries.values() if item.ready<=tick]
    if not eligible:
        return None
    if priority and streak < 3:
        preferred = next((item for item in eligible if item.record.critical),None)
    elif priority:
        preferred = next((item for item in eligible if not item.record.critical),None)
    else:
        preferred = None
    return preferred or eligible[0]


def simulate(records,policy,capacity,outage,impair=True):
    is_once = policy=="send_once"
    priority = policy not in ("send_once","durable_fifo")
    reserves = policy in ("reserved","adaptive_reserved","adaptive_backpressure")
    deliveries = {}
    acks = set()
    offers = defaultdict(list)
    devices = sorted({r.device for r in records})
    for record in records:
        offers[record.offered].append(record)
    queues = {device:{} for device in devices}
    last_live = defaultdict(lambda:-1)
    streaks = dict.fromkeys(devices,0)
    diagnostics = Counter()
    occupancy = []
    commits_in_order = defaultdict(list)
    start,end = outage
    for tick in range(max(offers,default=0)+max(150,capacity*10)+end):
        for record in offers.get(tick,()):
            queue = queues[record.device]
            reservation = capacity//4
            if policy in ("adaptive_reserved","adaptive_backpressure") and len(queue)>=capacity*.70:
                reservation = capacity//2
            ordinary_limit = capacity-reservation if reserves and not record.critical else capacity
            if policy=="adaptive_backpressure" and not record.critical and len(queue)>=capacity*.5 and record.seq%2:
                diagnostics["suppressed_ordinary"] += 1
            elif policy=="coarse_telemetry" and not record.critical and len(queue)>=capacity*.5 and record.seq%3!=0:
                diagnostics["coalesced_ordinary"] += 1
            elif len(queue)>=ordinary_limit:
                diagnostics["critical_overflow" if record.critical else "ordinary_overflow"] += 1
            else:
                queue[record.seq] = Pending(record,tick)
        total = sum(len(queue) for queue in queues.values())
        occupancy.append(total)
        if tick>=max(offers,default=0) and not total:
            break
        if start<=tick<end and not is_once:
            continue
        for device in devices:
            queue = queues[device]
            for _ in range(2):
                item=choose(queue,tick,priority,streaks[device])
                if item is None:
                    break
                record=item.record
                streaks[device]=min(3,streaks[device]+1) if record.critical else 0
                item.attempts += 1
                diagnostics["attempts"] += 1
                dropped = start<=tick<end or (impair and item.attempts==1 and record.seq%13==0)
                now = tick + (record.seq%4 if impair else 0)
                ack_lost = impair and item.attempts==1 and record.seq%11==0
                if not dropped:
                    if record.key in deliveries:
                        diagnostics["commit_duplicates_blocked"] += 1
                    else:
                        deliveries[record.key] = (record,now)
                        commits_in_order[device].append((now,record.seq))
                    if not ack_lost:
                        acks.add(record.key)
                if is_once or not dropped and not ack_lost:
                    del queue[record.seq]
                else:
                    item.ready=tick+max(5,(record.seq%4)+2)
    intervals = [now-record.offered for record,now in deliveries.values()]
    for device, commits in commits_in_order.items():
        for _,seq in sorted(commits,key=lambda row:row[0]):
            if seq <= last_live[device]:
                diagnostics["watermark_old_or_out_of_order"] += 1
            else:
                last_live[device]=seq
    recovery=[now-end for record,now in deliveries.values() if record.offered>=start and now>=end]
    critical=sum(r.critical for r in records)
    critical_received=sum(r.critical for r,_ in deliveries.values())
    acknowledged=set(deliveries) & acks
    assert len(acknowledged)==len(acks) and all(count<=capacity for count in map(len,queues.values()))
    return Outcome({
        "policy":policy,"devices":len(devices),"capacity_per_device":capacity,
        "outage_from_tick":start,"outage_until_tick":end,"offered":len(records),
        "critical_offered":critical,"committed":len(deliveries),"ack":len(acks),
        "committed_rate":len(deliveries)/len(records),"ack_rate":len(acks)/len(records),
        "loss":len(records)-len(deliveries),"critical_lost":critical-critical_received,
        "ordinary_lost":len(records)-len(deliveries)-(critical-critical_received),
        "duplicate_commits":0,"duplicates_blocked":diagnostics["commit_duplicates_blocked"],
        "peak_slots":max(occupancy),"peak_modelled_bytes":max(occupancy)*RECORD_BYTES,
        "peak_utilization":max(occupancy)/(len(devices)*capacity),
        "ordinary_overflow":diagnostics["ordinary_overflow"],"critical_overflow":diagnostics["critical_overflow"],
        "coalesced_ordinary":diagnostics["coalesced_ordinary"],"suppressed_ordinary":diagnostics["suppressed_ordinary"],
        "attempts":diagnostics["attempts"],"pending_end":sum(len(q) for q in queues.values()),
        "watermark_late":diagnostics["watermark_old_or_out_of_order"],
        "recovery_ticks":min(recovery,default=None),
        "p50_ticks":float(np.quantile(intervals,.50)) if intervals else None,
        "p95_ticks":float(np.quantile(intervals,.95)) if intervals else None,
        "p99_ticks":float(np.quantile(intervals,.99)) if intervals else None
    },deliveries)


def sensitivity():
    for devices in (1,8):
        records=[Record(f"D{device}",tick,tick,tick%8 in (4,5) or 45<=tick<=51)
                 for device in range(devices) for tick in range(95)]
        for slots in (16,40,64):
            for down in (12,36,66):
                for policy in POLICIES:
                    tracemalloc.start()
                    cpu=time.process_time_ns()
                    outcome=simulate(records,policy,slots,(10,10+down))
                    cpu_ms=(time.process_time_ns()-cpu)/1e6
                    _,ram=tracemalloc.get_traced_memory()
                    tracemalloc.stop()
                    yield {"workload":"pressure_sensitivity","cpu_ms":cpu_ms,
                           "python_traced_peak_bytes":ram,**outcome.metrics}


def transport_stream(original,policy,condition,run):
    from hybrid_phase4 import inject

    # Sensor faults affect the payload. Delivery faults come entirely from one queue workload.
    streams = original
    if condition=="combined":
        streams=inject(inject(original,"missing_sensor"),"adc_saturation")
    if policy=="original":
        # Reference is the unperturbed acquisition for both fault conditions.
        return original, {"offered":len(original),"committed":len(original),"ack":len(original),
                          "p95_ticks":0.,"watermark_late":0}
    records=[Record(run.identifier,p.seq,p.seq,p.seq%7==0,p) for p in streams]
    if not records:
        return [], {"offered":0,"committed":0,"ack":0,"p95_ticks":None,"watermark_late":0}
    outage=(0,0) if condition=="clean" else (70,101)
    outcome=simulate(records,policy,24,outage,impair=condition!="clean")
    stream=[replace(r.sample,arrival=arrived) for r,arrived in outcome.commits.values()]
    return sorted(stream,key=lambda p:p.arrival),outcome.metrics


def evaluate_transport(output,model,samples,predict,grouped,summarize,write_csv):
    rows,stats = [],[]
    for run,original in samples:
        for condition in ("clean","interrupted","combined"):
            for policy in INTEGRATION_POLICIES:
                if policy=="original" and condition!="clean":
                    continue
                started=time.perf_counter()
                delivered,metrics=transport_stream(original,policy,condition,run)
                rows.extend(predict(model,delivered,run,f"{condition}/{policy}",("rule_proxy","rf","hybrid_v1","hybrid_v5")))
                stats.append({"domain":run.role,"run":run.identifier,"condition":condition,"policy":policy,
                              "offered":metrics["offered"],"committed_at_120":sum(p.arrival<=120 for p in delivered),
                              "committed_eventually":metrics["committed"],"ack":metrics["ack"],
                              "p95_simulated_ticks":metrics["p95_ticks"],"watermark_late":metrics["watermark_late"],
                              "host_transport_and_scoring_ms":(time.perf_counter()-started)*1000})
    write_csv(output/"INTEGRATED_TRANSPORT_RUNS.csv",stats)
    write_csv(output/"INTEGRATED_TRANSPORT_PREDICTIONS.csv",rows)
    comparisons=[]
    for k,v in grouped(rows):
        condition,policy=k["variant"].split("/")
        matched=[r for r in stats if (r["domain"],r["condition"],r["policy"])==(k["domain"],condition,policy)]
        offered=sum(r["offered"] for r in matched)
        latencies=[r["p95_simulated_ticks"] for r in matched if r["p95_simulated_ticks"] is not None]
        comparisons.append({**k,**summarize(v),"packets_offered":offered,
                            "packets_at_120":sum(r["committed_at_120"] for r in matched),
                            "packets_eventually":sum(r["committed_eventually"] for r in matched),
                            "mean_of_run_p95_transport_ticks":mean(latencies) if latencies else None})
    write_csv(output/"INTEGRATED_TRANSPORT_METRICS.csv",comparisons)
