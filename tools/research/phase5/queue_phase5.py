"""Matched finite-outbox simulations with a separate broker ACK and commit ledger."""

from collections import Counter, defaultdict
from dataclasses import dataclass, replace
from itertools import product
import time
import tracemalloc

import numpy as np


DURABLE = ("durable_fifo","static_reserve","adaptive_reserve","age_bounded_reserve")
RECORD_BYTES = 128


@dataclass(frozen=True)
class Event:
    seq: int
    tick: int
    critical: bool
    packet: object = None


@dataclass
class Pending:
    event: Event
    next_send: int
    attempts: int = 0


def choose(queue,tick,policy,priority_streak):
    eligible=[r for r in queue.values() if r.next_send<=tick]
    if not eligible or policy in ("send_once","durable_fifo"):
        return eligible[0] if eligible else None
    urgent=[r for r in eligible if r.event.critical]
    ordinary=[r for r in eligible if not r.event.critical]
    if ordinary and (priority_streak>=3 or
                     (policy=="age_bounded_reserve" and tick-ordinary[0].event.tick>=22)):
        return ordinary[0]
    return (urgent or ordinary)[0]


def profile(deliveries,critical=None):
    lags=[at-event.tick for event,at in deliveries.values() if critical is None or event.critical==critical]
    return [float(np.quantile(lags,q)) if lags else None for q in (.5,.95,.99)]


def simulate(events,policy,capacity,outage=(0,0),lost_ack=False,ack_delay=2,reboot=None,latency=False):
    offered=defaultdict(list)
    for event in events:
        offered[event.tick].append(event)
    if len({e.seq for e in events})!=len(events):
        raise ValueError("Logical IDs must be unique in a fixture")
    queue={}
    timing=defaultdict(list)
    delivered={}
    acked=set()
    state=Counter()
    watermark=-1
    priority_streak=0
    highest=0
    end=max(offered,default=0)+max(200,capacity*12)+outage[1]
    for tick in range(end):
        if tick==reboot:
            state["acks_in_flight_at_reboot"]=sum(len(entries) for entries in timing.values())
            timing.clear()
            priority_streak=0
            for item in queue.values():
                item.next_send=tick+4
        for seq in timing.pop(tick,()):
            if seq in delivered:
                acked.add(seq)
                queue.pop(seq,None)
        for event in offered.get(tick,()):
            reserve=0
            if policy=="static_reserve":
                reserve=capacity//4
            if policy in ("adaptive_reserve","age_bounded_reserve"):
                reserve=capacity//2 if len(queue)>=.70*capacity else capacity//4
            limit=capacity-reserve if not event.critical else capacity
            if len(queue)>=limit:
                state["critical_overflow" if event.critical else "ordinary_overflow"]+=1
            else:
                queue[event.seq]=Pending(event,tick)
        highest=max(highest,len(queue))
        if tick>=max(offered,default=0) and not queue and not timing:
            break
        connected=not outage[0]<=tick<outage[1] and not (reboot is not None and reboot<=tick<reboot+4)
        if not connected and policy!="send_once":
            continue
        for _ in range(2):
            item=choose(queue,tick,policy,priority_streak)
            if item is None:
                break
            event=item.event
            priority_streak=min(3,priority_streak+1) if event.critical else 0
            item.attempts+=1
            state["send_attempts"]+=1
            network_drop=not connected or (latency and item.attempts==1 and event.seq%17==0)
            if not network_drop:
                if event.seq in delivered:
                    state["prevented_duplicate_commits"]+=1
                else:
                    delivered[event.seq]=(event,tick)
                    if event.seq<=watermark:
                        state["live_arrival_before_watermark"]+=1
                    watermark=max(watermark,event.seq)
                if not (lost_ack and item.attempts==1 and event.seq%5==0):
                    timing[tick+ack_delay].append(event.seq)
            if policy=="send_once":
                del queue[event.seq]
            else:
                item.next_send=tick+max(5,ack_delay+2)
        assert len(queue)<=capacity
    assert acked <= delivered.keys()
    all_lags=profile(delivered)
    urgent_lags=profile(delivered,True)
    ordinary_lags=profile(delivered,False)
    recent_recovery=[t-outage[1] for event,t in delivered.values() if t>=outage[1] and event.tick>=outage[0]]
    urgent=sum(e.critical for e in events)
    critical_lost=urgent-sum(event.critical for event,_ in delivered.values())
    return delivered,{"policy":policy,"capacity":capacity,"outage_start":outage[0],"outage_end":outage[1],
                      "reboot_tick":reboot,"ack_delay_ticks":ack_delay,"offered":len(events),
                      "critical_offered":urgent,"committed":len(delivered),"ack":len(acked),
                      "total_lost":len(events)-len(delivered),"critical_lost":critical_lost,
                      "ordinary_lost":len(events)-len(delivered)-critical_lost,
                      "committed_without_ack":len(delivered)-len(acked),
                      "peak_slots":highest,"peak_modelled_bytes":highest*RECORD_BYTES,
                      "pending_end":len(queue),"duplicates_blocked":state["prevented_duplicate_commits"],
                      "duplicate_commits":0,"acks_in_flight_at_reboot":state["acks_in_flight_at_reboot"],
                      "late_or_out_of_order":state["live_arrival_before_watermark"],
                      "recovery_ticks":min(recent_recovery,default=None),"ordinary_max_delay":max(
                          (t-event.tick for event,t in delivered.values() if not event.critical),default=None),
                      "p50":all_lags[0],"p95":all_lags[1],"p99":all_lags[2],
                      "critical_p50":urgent_lags[0],"critical_p95":urgent_lags[1],"critical_p99":urgent_lags[2],
                      "ordinary_p50":ordinary_lags[0],"ordinary_p95":ordinary_lags[1],"ordinary_p99":ordinary_lags[2]}


def workload(name):
    slots=[]
    for tick in range(100):
        count=1+(3 if name=="critical_burst" and 25<=tick<35 else 0)+(3 if name=="ordinary_burst" and 13<=tick<35 else 0)
        for local in range(count):
            critical=(tick%13==0 and local==0) or (name=="critical_burst" and 25<=tick<35 and local>0)
            slots.append(Event(len(slots),tick,critical))
    return slots


WORKLOADS={"critical_burst":((15,62),False,2,None),
           "ordinary_burst":((10,51),False,2,None),
           "long_outage":((4,82),False,2,None),
           "delayed_and_lost_ack":((17,51),True,9,None),
           "reboot_between_commit_and_ack":((11,33),True,7,36)}


def sensitivity():
    result=[]
    for (name,config),capacity,policy in product(WORKLOADS.items(),(16,32,48),DURABLE):
        outage,lost,delay,reboot=config
        tracemalloc.start()
        started=time.process_time_ns()
        _,row=simulate(workload(name),policy,capacity,outage,lost,delay,reboot,latency=True)
        cpu=(time.process_time_ns()-started)/1e6
        _,allocation=tracemalloc.get_traced_memory()
        tracemalloc.stop()
        result.append({"workload":name,**row,"cpu_ms":cpu,"python_peak_alloc_bytes":allocation})
    return result


def pareto(rows):
    objectives=("critical_lost","total_lost","critical_p95","ordinary_p95")
    result=[]
    for row in rows:
        comparables=[v for v in rows if (v["workload"],v["capacity"])==(row["workload"],row["capacity"])]
        def dominates(other):
            a,b=([float("inf") if v[k] is None else v[k] for k in objectives] for v in (other,row))
            return all(x<=y for x,y in zip(a,b)) and any(x<y for x,y in zip(a,b))
        better=[v["policy"] for v in comparables if dominates(v)]
        result.append({**row,"pareto":not better,"dominated_by":"|".join(better)})
    return result


def integrated(model,trials):
    from cross_domain import DEADLINE, fault, predictions
    rows,decisions=[],[]
    for trial in trials:
        for bin_size,outage in product((12,24),((72,103),(72,115))):
            for policy in ("source","send_once","durable_fifo","adaptive_reserve"):
                mode=f"{outage[1]-outage[0]}s_{bin_size}slots/{policy}"
                packets=fault(trial.packets,"missing_humidity") if policy!="source" else trial.packets
                if policy=="source":
                    stream=packets
                    committed={p.sequence:(Event(p.sequence,p.source_s,False,p),p.arrival_s) for p in packets}
                    metrics={"late_or_out_of_order":0,"ack":len(committed)}
                else:
                    offered=[Event(p.sequence,p.source_s,p.sequence%9==0,p) for p in packets]
                    committed,metrics=simulate(offered,policy,bin_size,outage,True,5,latency=True)
                    stream=[replace(event.packet,arrival_s=at) for event,at in committed.values()]
                available=[p for p in stream if p.arrival_s<=DEADLINE]
                latest=max((p.source_s for p in available),default=None)
                rows.append({"run":trial.run,"label":trial.label,"variant":mode,"offered":len(packets),
                             "at_deadline":len(available),"eventual":len(committed),"ack":metrics["ack"],
                             "age_latest_s":DEADLINE-latest if latest is not None else None,
                             "late_or_out_of_order":metrics["late_or_out_of_order"],
                             "preserved_recent_temp":sum(p.source_s>DEADLINE-35 and np.isfinite(p.readings[0]) for p in available),
                             "preserved_recent_humidity":sum(p.source_s>DEADLINE-35 and np.isfinite(p.readings[1]) for p in available)})
                decisions.extend(predictions(model,trial,mode,stream))
    return rows,decisions


if __name__=="__main__":
    import argparse
    from pathlib import Path
    from evaluate_legacy import legacy

    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    rows=pareto(sensitivity())
    legacy.write_csv(args.out/"QUEUE_POLICY_PARETO_ANALYSIS.csv",rows)
    print(f"Measured {len(rows)} matched policies")
