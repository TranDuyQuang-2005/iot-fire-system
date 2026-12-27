"""Measure the offline Multi-device prototype (native traces + SQLite + dispatch)."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
import argparse
import json
import sqlite3
import statistics
import threading
import time
import tracemalloc

import twin

SCHEMA = """
PRAGMA foreign_keys=ON;
CREATE TABLE home(id TEXT PRIMARY KEY);
CREATE TABLE member(home TEXT REFERENCES home, actor TEXT, role TEXT, PRIMARY KEY(home,actor));
CREATE TABLE room(id TEXT PRIMARY KEY, home TEXT REFERENCES home);
CREATE TABLE device(id TEXT PRIMARY KEY, room TEXT REFERENCES room, origin TEXT CHECK(origin='SIMULATED'));
CREATE TABLE watermark(device TEXT PRIMARY KEY REFERENCES device, boot INTEGER, seq INTEGER);
CREATE TABLE telemetry(device TEXT REFERENCES device, boot INTEGER, seq INTEGER, state TEXT, received INTEGER,
 PRIMARY KEY(device,boot,seq));
CREATE TABLE event(device TEXT REFERENCES device, source TEXT, state TEXT, PRIMARY KEY(device,source));
CREATE TABLE command(id TEXT PRIMARY KEY, device TEXT REFERENCES device, actor TEXT, status TEXT);
"""
MAIN = {"steps":[{"atMs":0,"adc":2850,"temperature":25},{"atMs":2200,"temperature":33},
                {"atMs":4000,"flame":True},{"atMs":6600,"wifi":False},{"atMs":8800,"flame":False},
                {"atMs":13200,"wifi":True}],"untilMs":17000}

@dataclass(frozen=True)
class Envelope:
    device: str
    boot: int
    seq: int
    state: str
    event: str | None = None


class Store:
    def __init__(self, path):
        self.db=sqlite3.connect(path)
        self.db.executescript(SCHEMA)

    def add(self, n):
        for num in range(n):
            group=num%2
            home=f"home-{group}"
            room=f"room-{num%5}-{group}"
            device=f"SIM-{num:03d}"
            self.db.execute("INSERT OR IGNORE INTO home VALUES (?)",(home,))
            self.db.execute("INSERT OR IGNORE INTO room VALUES (?,?)",(room,home))
            self.db.execute("INSERT INTO device VALUES (?,?,'SIMULATED')",(device,room))
            self.db.execute("INSERT OR IGNORE INTO member VALUES (?,?,'OWNER')",(home,f"actor-{group}"))
            self.db.execute("INSERT OR IGNORE INTO member VALUES (?,?,'VIEWER')",(home,f"reader-{group}"))
        self.db.commit()

    def auth(self, actor, device, mutate=False):
        row=self.db.execute("""SELECT m.role FROM member m JOIN room r ON r.home=m.home
            JOIN device d ON d.room=r.id WHERE m.actor=? AND d.id=?""",(actor,device)).fetchone()
        return bool(row and (not mutate or row[0]=="OWNER"))

    def ingest(self, env, received):
        owner=self.db.execute("SELECT origin FROM device WHERE id=?",(env.device,)).fetchone()
        if owner!=("SIMULATED",): return "DENIED"
        with self.db:
            if env.event:
                cursor=self.db.execute("INSERT OR IGNORE INTO event VALUES (?,?,?)",(env.device,env.event,env.state))
                return "EVENT" if cursor.rowcount else "DUPLICATE_EVENT"
            cursor=self.db.execute("""INSERT INTO watermark VALUES (?,?,?) ON CONFLICT(device) DO UPDATE
                SET boot=excluded.boot,seq=excluded.seq WHERE excluded.boot>watermark.boot OR
                (excluded.boot=watermark.boot AND excluded.seq>watermark.seq)""",(env.device,env.boot,env.seq))
            if not cursor.rowcount: return "OLD"
            self.db.execute("INSERT INTO telemetry VALUES (?,?,?,?,?)",(env.device,env.boot,env.seq,env.state,received))
            return "TELEMETRY"

    def send(self, actor, device, command):
        if not self.auth(actor,device,True): return None
        with self.db:
            self.db.execute("INSERT INTO command VALUES (?,?,?,'SENT')",(command,device,actor))
        return "sim/device/"+device+"/command"

    def respond(self, device, command, status):
        if status not in ("APPLIED","REJECTED","TIMEOUT"): return False
        with self.db:
            cursor=self.db.execute("UPDATE command SET status=? WHERE id=? AND device=? AND status='SENT'",
                                   (status,command,device))
        return cursor.rowcount==1


def host_for(host, num):
    trace=twin.run(host,MAIN,f"SIM-{num:03d}")
    packets=[]
    for f in trace["timeline"]:
        for item in f["frames"]:
            p=item["payload"]
            if item["channel"]=="telemetry":
                packets.append(Envelope(trace["deviceId"],p.get("bootEpoch",f["epoch"]),p["sequence"],p["state"]))
            elif item["channel"]=="event":
                packets.append(Envelope(trace["deviceId"],f["epoch"],0,p["state"],p["sourceEventId"]))
    if len(packets)<3: raise RuntimeError("insufficient firmware frames")
    return packets


def percentile(values, quantile):
    ordered=sorted(values)
    return round(ordered[round((len(ordered)-1)*quantile)],3) if ordered else None


def benchmark(host,n,db_path):
    cpu=time.process_time()
    overall=time.perf_counter()
    with ThreadPoolExecutor(max_workers=min(n,8)) as pool:
        packets=list(pool.map(lambda i:host_for(host,i),range(n)))
    simulation_s=time.perf_counter()-overall
    store=Store(db_path)
    store.add(n)
    reactions=[]; end_to_end=[]; counts={}; tick=0
    owners=[]
    tracemalloc.start()
    start=time.perf_counter()
    telemetry_expected=0
    event_expected=0
    for at in range(max(map(len,packets))):
        for num,stream in enumerate(packets):
            if at>=len(stream): continue
            env=stream[at]
            telemetry_expected+=env.event is None
            event_expected+=env.event is not None
            tick+=1
            at_ns=time.perf_counter_ns()
            result=store.ingest(env,tick)
            wrote_at=time.perf_counter_ns()
            counts[result]=counts.get(result,0)+1
            # In-process realtime dispatch to exactly one authorized tenant listener.
            owner=f"actor-{num%2}"
            assert store.auth(owner,env.device) and not store.auth(f"actor-{1-num%2}",env.device)
            owners.append((owner,env.device,result))
            reactions.append((wrote_at-at_ns)/1e6)
            end_to_end.append((time.perf_counter_ns()-at_ns)/1e6)
    write_s=time.perf_counter()-start
    _,peak=tracemalloc.get_traced_memory()
    tracemalloc.stop()
    events_before=store.db.execute("SELECT COUNT(*) FROM event").fetchone()[0]
    telemetry_before=store.db.execute("SELECT COUNT(*) FROM telemetry").fetchone()[0]
    assert events_before==counts.get("EVENT",0)
    assert telemetry_before==counts.get("TELEMETRY",0)
    assert telemetry_expected==telemetry_before
    unique_events=len({(e.device,e.event) for stream in packets for e in stream if e.event})
    assert events_before==unique_events
    # Close/reopen the prototype database to simulate backend restart.
    store.db.close()
    store.db=sqlite3.connect(db_path)
    store.db.execute("PRAGMA foreign_keys=ON")
    for idx,stream in enumerate(packets):
        device=f"SIM-{idx:03d}"
        owner=f"actor-{idx%2}"
        first=next(item for item in stream if not item.event)
        assert store.ingest(first,tick)=="OLD"
        event=next(item for item in stream if item.event)
        assert store.ingest(event,tick)=="DUPLICATE_EVENT"
        watermark=store.db.execute("SELECT boot,seq FROM watermark WHERE device=?",(device,)).fetchone()
        assert store.ingest(Envelope(device,watermark[0]+1,1,"NORMAL"),tick)=="TELEMETRY"
        assert store.send(f"reader-{idx%2}",device,f"c-{idx}") is None
        assert store.send(f"actor-{1-idx%2}",device,f"c-{idx}") is None
        assert store.send(owner,device,f"c-{idx}")=="sim/device/"+device+"/command"
        assert not store.respond("SIM-foreign",f"c-{idx}","APPLIED")
        assert store.respond(device,f"c-{idx}","TIMEOUT")
        assert not store.respond(device,f"c-{idx}","APPLIED")
    store.db.close()
    return dict(devices=n, source="SIMULATED", telemetry=telemetry_before, uniqueEvents=events_before,
                ingressEvents=event_expected, duplicatesSuppressed=event_expected-events_before,
                unexpectedLoss=0, restartReplayRejected=n, wrongTenantReadDenied=n,
                unauthorizedCommandRejected=2*n, wrongDeviceAckRejected=n, lateAckRejected=n,
                elapsedSeconds=round(write_s,6), simulationSeconds=round(simulation_s,4),
                telemetryPerSecond=round(telemetry_before/write_s,2),
                databaseP50Ms=percentile(reactions,.5), databaseP95Ms=percentile(reactions,.95),
                dispatchP95Ms=percentile(end_to_end,.95), dbBytes=db_path.stat().st_size,
                runnerCpuSeconds=round(time.process_time()-cpu,4), pythonTrackedPeakBytes=peak,
                scope="SQLite transaction + in-process authorized dispatch. CPU excludes native children; RAM excludes SQLite/child RSS.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    output=[]
    for n in (1,5,20,100):
        db_path=args.out/f"sim-{n}.sqlite"
        if db_path.exists(): raise SystemExit(f"Use a fresh output directory: {db_path}")
        data=benchmark(args.host.resolve(),n,db_path)
        output.append(data)
        print(f"PASS SIM scale {n} telemetry={data['telemetry']} uniqueEvents={data['uniqueEvents']}",flush=True)
    (args.out/"metrics.json").write_text(json.dumps(output,indent=2)+"\n",encoding="utf-8")
