"""Offline, deterministic transport ablation. No sockets, hardware, or service credentials."""

import argparse
from collections import deque
import json
from pathlib import Path
from time import perf_counter, process_time
import tracemalloc

import numpy as np

from hybrid import csv_out

POLICIES = {"send_once": (False, False), "retry_without_dedupe": (True, False),
            "durable_idempotent": (True, True)}
WORKLOADS = ("control", "mqtt_disconnect", "broker_restart", "backend_restart",
             "database_restart", "duplicate_event", "lost_ack", "delayed_ack",
             "device_reboot", "latency_loss", "storage_pressure", "concurrent_20")
CAPACITY = 32


def simulate(workload, policy):
    retry,dedupe=POLICIES[policy]
    count=20 if workload=="concurrent_20" else 1
    storage_pressure=workload=="storage_pressure"
    offer_every=1 if storage_pressure else 4
    stop=95 if storage_pressure else 132
    queues=[deque() for _ in range(count)]
    receipts={}
    packets=[]
    delivered=[]
    acknowledgements=set()
    available=[]
    made=[]
    attempts=overflow=discarded_pre_restart=0
    peak_queue=0
    recovery_start=76 if storage_pressure else 46
    start=perf_counter()
    cpu=process_time()
    tracemalloc.start()
    for tick in range(stop+200):
        if tick < stop and tick % offer_every==0:
            for device in range(count):
                event=(device,tick)
                made.append(event)
                if retry and len(queues[device])>=CAPACITY:
                    overflow+=1
                else:
                    queues[device].append(event)
        if workload=="backend_restart" and tick==40:
            # The RAM-free commit store remains, but outstanding ACK delivery disappears.
            available.clear()
        if workload=="device_reboot" and tick==24 and not retry:
            discarded_pre_restart+=sum(len(queue) for queue in queues)
            for queue in queues: queue.clear()
        if workload=="broker_restart" and tick==24:
            packets.clear()
        upstream_offline=(workload in ("mqtt_disconnect","broker_restart","database_restart") and 24<=tick<46
                          or workload=="storage_pressure" and 10<=tick<76
                          or workload=="device_reboot" and 18<=tick<46)
        backend_offline=workload=="backend_restart" and 29<=tick<45
        # Process ACKs before retries and ignore late/double ACKs for other queue heads.
        for due,event in tuple(available):
            if due>tick: continue
            available.remove((due,event))
            q=queues[event[0]]
            if not retry or (q and q[0]==event):
                acknowledgements.add(event)
                if retry:q.popleft()
        for device,q in enumerate(queues):
            peak_queue=max(peak_queue,len(q))
            if not q or (retry and (tick+device)%3!=0): continue
            event=q[0] if retry else q.popleft()
            attempts+=1
            if upstream_offline or (workload=="latency_loss" and (event[1]+tick)%7==0): continue
            travel=(1+(tick+device)%6) if workload=="latency_loss" else 1
            packets.append((tick+travel,event))
            if workload=="duplicate_event" and tick%2==0: packets.append((tick+travel+1,event))
        for due,event in tuple(packets):
            if due>tick: continue
            packets.remove((due,event))
            if upstream_offline or backend_offline: continue
            if not dedupe or event not in receipts:
                delivered.append(event)
            receipts.setdefault(event,tick)
            if workload=="lost_ack" and tick<46: continue
            lag=9 if workload=="delayed_ack" else 1
            available.append((tick+lag,event))
    _,peak_bytes=tracemalloc.get_traced_memory()
    tracemalloc.stop()
    cpu_ms=(process_time()-cpu)*1000
    elapsed=perf_counter()-start
    latency=[end-event[1] for event,end in receipts.items()]
    recovery=[end-recovery_start for (device,born),end in receipts.items()
              if born>=recovery_start and end>=recovery_start]
    n=len(made)
    return {"workload":workload,"policy":policy,"devices":count,"offered":n,"commit_unique":len(receipts),
            "commit_duplicates":len(delivered)-len(receipts),"loss_rate":(n-len(receipts))/n,
            "duplicate_per_offer":(len(delivered)-len(receipts))/n,"ack_rate":len(acknowledgements)/n,
            "attempts":attempts,"overflow_drop":overflow,"volatile_restart_drop":discarded_pre_restart,
            "end_queue":sum(map(len,queues)),"max_queue":peak_queue,
            "queue_record_bytes_at_peak":peak_queue*128,
            "first_post_anchor_commit_ticks":min(recovery,default=None),
            "p50_ticks":float(np.percentile(latency,50)) if latency else None,
            "p95_ticks":float(np.percentile(latency,95)) if latency else None,
            "p99_ticks":float(np.percentile(latency,99)) if latency else None,
            "sim_offers_per_host_second":n/elapsed,"cpu_ms":cpu_ms,"python_traced_peak_bytes":peak_bytes}


def ordering():
    incoming=[(1,1),(1,2),(1,2),(1,4),(1,3),(2,1),(1,5),(2,2),(2,2),(2,3)]
    expected=[(1,1),(1,2),(1,4),(2,1),(2,2),(2,3)]
    rows=[]
    for policy in ("arrival_order","persistent_watermark"):
        last=(0,0)
        actual=[]
        rejected=0
        for i,sample in enumerate(incoming):
            if i==6 and policy=="persistent_watermark":
                last=tuple(json.loads(json.dumps(last)))   # restart preserves the committed rank
            if policy=="persistent_watermark" and sample<=last:
                rejected+=1
                continue
            actual.append(sample)
            last=sample
        rows.append({"policy":policy,"input":len(incoming),"accepted":len(actual),
                     "invalid_accepted":len(actual)-len(expected),"rejected":rejected,
                     "accept_reject_accuracy":(len(expected)+rejected)/len(incoming),
                     "matches_expected":actual==expected})
    return rows


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",required=True,type=Path)
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    result=[simulate(w,p) for w in WORKLOADS for p in POLICIES]
    assert all(row["commit_duplicates"]==0 for row in result if row["policy"]=="durable_idempotent")
    assert next(row for row in result if row["workload"]=="storage_pressure" and row["policy"]=="durable_idempotent")["overflow_drop"]>0
    csv_out(args.out/"FAULT_TOLERANCE_METRICS.csv",result)
    csv_out(args.out/"WATERMARK_ORDERING.csv",ordering())
    print(len(result),"transport configurations, two ordering baselines")
