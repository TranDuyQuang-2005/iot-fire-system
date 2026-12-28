"""Observe the production web app during owner sign-in. Saves only an allowlisted readout."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import time

from playwright.sync_api import sync_playwright

SITE="https://iot-fire-monitoring-85448.web.app"
WORKER="https://iot-fire-worker.duyquang022005.workers.dev"
DEVICE="ESP32_001"


def utc():
    return datetime.now(timezone.utc).isoformat()


def run(out,wait):
    out.mkdir(parents=True,exist_ok=True)
    statuses={}
    frames=[]
    stream_meta={"sockets":0,"pong":0}
    response_sample={}
    start=utc()
    with sync_playwright() as pw, pw.chromium.launch(channel="msedge",headless=False) as browser:
        page=browser.new_page(viewport={"width":1220,"height":850})
        def frame(payload):
            try:
                data=json.loads(payload)
                r=data.get("data",{})
                if data.get("type") in ("Pong","pong"):
                    stream_meta["pong"]+=1
                if data.get("type")=="TelemetryUpdated" and r.get("deviceId")==DEVICE:
                    frames.append({k:r.get(k) for k in ("deviceId","receivedAt","sampledAtUnix","bootEpoch","sequence",
                                                      "systemState","mode","uptimeMs","fanOn","pumpOn","buzzerOn")})
            except (ValueError,AttributeError,TypeError):
                pass
        def socket(ws):
            if ws.url.startswith(WORKER.replace("https://","wss://")+"/realtime"):
                stream_meta["sockets"]+=1
                ws.on("framereceived",frame)
        def record(res):
            if not res.url.startswith(WORKER+"/api/"):
                return
            path=res.url.split("?",1)[0][len(WORKER):]
            if path in ("/api/auth/login","/api/auth/me","/api/devices",f"/api/devices/{DEVICE}/latest",
                        f"/api/devices/{DEVICE}/readings"):
                statuses[path]=res.status
                if path.endswith("/latest") and res.ok:
                    try:
                        data=res.json()
                        if isinstance(data,dict):
                            response_sample.update({k:data.get(k) for k in ("deviceId","receivedAt","sequence","bootEpoch","status","systemState","mode")})
                    except Exception:
                        pass
        page.on("response",record)
        page.on("websocket",socket)
        page.goto(SITE+"/login",wait_until="domcontentloaded",timeout=22000)
        print("An Tâm Web is open for owner sign-in",flush=True)
        deadline=time.monotonic()+wait
        while time.monotonic()<deadline:
            page.wait_for_timeout(600)
            if len({(r.get("bootEpoch"),r.get("sequence")) for r in frames})>=3:
                break
        online=False
        if not page.url.startswith(SITE+"/login"):
            online=page.get_by_text("Đã kết nối",exact=True).count()>0 or page.get_by_text("Connected",exact=True).count()>0
            if online:
                match=page.get_by_text("Đã kết nối",exact=True).or_(page.get_by_text("Connected",exact=True)).first
                match.screenshot(path=str(out/"web-online-badge.png"),timeout=5000)
        if len(frames)>=2:
            boot={x["bootEpoch"] for x in frames}
            monotone=len(boot)==1 and all(a["sequence"]<b["sequence"] for a,b in zip(frames,frames[1:])
                                          if isinstance(a["sequence"],int) and isinstance(b["sequence"],int))
        else:
            monotone=False
        result={"start_utc":start,"end_utc":utc(),"readonly_http":statuses,
                "web_badge_online":online,"stream_meta":stream_meta,"device_frames":frames,
                "same_boot_monotone":monotone,"rest_latest_allowlist":response_sample}
        (out/"WEB_OWNER_SESSION.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        print(json.dumps({"login":statuses.get("/api/auth/login"),"online":online,"frames":len(frames),
                          "monotone_sequence":monotone,"opened_ws_count":stream_meta["sockets"]}),flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--wait",type=int,default=165)
    a=p.parse_args()
    run(a.out,a.wait)
