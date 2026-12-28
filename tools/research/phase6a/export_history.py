"""Bounded GET-only archive of the authorized An Tâm device's retained history."""

import argparse
import csv
from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener


DEVICE="ESP32_001"
PAGE_SIZE=500


@dataclass(frozen=True)
class History:
    name: str
    time: str
    fields: tuple


HISTORY=(
    History("SensorReadings","ReceivedAt",("Id","ReceivedAt","Temperature","Humidity","TemperatureRate","SmokeRaw",
             "SmokeLevel","FlameDetected","FlameConfirmed","SystemState","Mode","FanOn","PumpOn","BuzzerOn","DhtOk",
             "WifiRssi","UptimeMs","DhtQuality","PumpLimitReason","PumpLimited")),
    History("Events","CreatedAt",("Id","CreatedAt","OccurredAt","SentAt","EventType","Severity","State","Historical",
             "PumpLimited","PumpOn","SourceEventId","SourceUptimeMs")),
    History("Alerts","CreatedAt",("Id","CreatedAt","Type","Severity","IsAcknowledged","AcknowledgedAt")),
    History("Commands","RequestedAt",("Id","RequestedAt","ExecutedAt","CommandType","Status","VerifiedOnSite")),
)
WATERMARK=("Revision","BootId","BootEpoch","Sequence","BootStartedAtUnix","AcceptedAt")
DEVICE_META=("Id","DeviceCode","CreatedAt","UpdatedAt","LastSeen","Status","CurrentState","CurrentMode")


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def instant(value):
    normalized=re.sub(r"\.(\d+)(?=Z$|[+-]\d{2}:\d{2}$)",
                      lambda match:"."+match[1][:6].ljust(6,"0"),value)
    stamp=datetime.fromisoformat(normalized.replace("Z","+00:00"))
    if stamp.tzinfo is None:
        raise ValueError("A timestamp offset is required")
    return stamp.astimezone(timezone.utc)


def json_write(path,document):
    part=path.with_suffix(path.suffix+".partial")
    part.write_text(json.dumps(document,ensure_ascii=False,allow_nan=False,indent=2)+"\n",encoding="utf-8")
    part.replace(path)


def sha(path):
    digest=sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda:handle.read(2**20),b""):
            digest.update(chunk)
    return digest.hexdigest()


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None


class ReadDenied(RuntimeError):
    def __init__(self, table, status):
        super().__init__(f"REST read {table} returned HTTP {status}")
        self.status=status


class Rest:
    def __init__(self,base,key):
        url=urlparse(base)
        if url.scheme!="https" or not url.hostname or not url.hostname.endswith(".supabase.co") or (
                url.username or url.password or url.query or url.fragment or url.path not in ("","/")):
            raise ValueError("Supply the HTTPS Supabase project origin")
        self.base=base.rstrip("/")+"/rest/v1/"
        self.opener=build_opener(NoRedirect())
        self.headers={"apikey":key,"User-Agent":"AnTam-Phase6A-ReadOnly/1.0"}
        if key.startswith("eyJ"):
            self.headers["Authorization"]="Bearer "+key
        self.requests=0

    def get(self,table="",params=(),headers=None,head=False):
        if table and not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*",table):
            raise ValueError("Invalid table")
        query=urlencode(params)
        headers={**self.headers,**(headers or {})}
        request=Request(self.base+table+("?" +query if query else ""),headers=headers,method="HEAD" if head else "GET")
        for attempt in range(3):
            self.requests+=1
            try:
                with self.opener.open(request,timeout=25) as response:
                    return (None if head else json.load(response),dict(response.headers.items()))
            except HTTPError as error:
                if error.code in (401,403):
                    raise ReadDenied(table,error.code) from None
                if error.code not in (429,500,502,503,504) or attempt==2:
                    raise RuntimeError(f"REST read {table or 'schema'} returned HTTP {error.code}") from None
                try:
                    advised=int(error.headers.get("Retry-After","0"))
                except ValueError:
                    advised=0
                time.sleep(max(2**attempt,min(advised,30)))
            except (URLError,TimeoutError):
                if attempt==2:
                    raise RuntimeError(f"REST read transport failed for {table or 'schema'}") from None
                time.sleep(2**attempt)

    def count(self,table,params):
        _,headers=self.get(table,[*params,("select","Id"),("limit","1")],
                           {"Prefer":"count=exact","Range-Unit":"items","Range":"0-0"},head=True)
        value=next((v for k,v in headers.items() if k.lower()=="content-range"),"")
        count=value.rsplit("/",1)[-1]
        if not count.isdecimal():
            raise ValueError(f"No exact server count for {table}")
        return int(count)


def required(definitions,table,fields):
    info=definitions.get(table,{})
    seen=set(info.get("properties",{}))
    if set(fields)-seen:
        raise ValueError(f"Schema changed: {table}, missing {sorted(set(fields)-seen)}")
    return seen


def export_table(api,contract,fields,device_id,snapshot,output,delay):
    scope=[("DeviceId",f"eq.{device_id}"),(contract.time,f"lte.{snapshot}")]
    peak,_=api.get(contract.name,[*scope,("select","Id"),("order","Id.desc"),("limit","1")])
    boundary=peak[0]["Id"] if peak else None
    if boundary is not None and type(boundary) is not int:
        raise ValueError("Expected integer primary key")
    bounded=scope+[("Id",f"lte.{boundary}")] if boundary is not None else scope
    exact=api.count(contract.name,bounded)
    null_clock=api.count(contract.name,[("DeviceId",f"eq.{device_id}"),(contract.time,"is.null")])
    if boundary is None and exact:
        raise ValueError(f"Dataset changed while bounding {contract.name}")
    file=output/(contract.name+".csv")
    part=file.with_suffix(".csv.partial")
    if file.exists() or part.exists():
        raise FileExistsError(file.name)
    cursor=None
    count=0
    first=None
    last=None
    pages=[]
    cutoff=instant(snapshot)
    with part.open("w",encoding="utf-8",newline="") as fh:
        writer=csv.DictWriter(fh,fieldnames=fields,lineterminator="\n")
        writer.writeheader()
        while count<exact:
            filters=bounded if cursor is None else [*bounded,("Id",f"gt.{cursor}")]
            response,_=api.get(contract.name,[*filters,("select",",".join(fields)),("order","Id.asc"),
                                              ("limit",str(PAGE_SIZE))])
            if not response:
                raise ValueError(f"Incomplete exact snapshot of {contract.name}: {count}/{exact}")
            page_first=response[0]["Id"]
            for row in response:
                identifier=row["Id"]
                when=instant(row[contract.time])
                if type(identifier) is not int or (cursor is not None and identifier<=cursor) or identifier>boundary:
                    raise ValueError(f"Unexpected keyset order for {contract.name}")
                if when>cutoff:
                    raise ValueError(f"Unexpected timestamp for {contract.name}")
                first=min(first,when) if first else when
                last=max(last,when) if last else when
                cursor=identifier
                writer.writerow(row)
                count+=1
            pages.append({"first_id":page_first,"last_id":cursor,"rows":len(response)})
            if len(pages)%40==0:
                print(f"{contract.name}: {count}/{exact}",flush=True)
            if count<exact:
                time.sleep(delay)
    final_count=api.count(contract.name,bounded)
    if count!=exact or exact!=final_count or cursor!=boundary:
        raise ValueError(f"Count or snapshot high watermark changed during {contract.name} export")
    part.replace(file)
    result={"table":contract.name,"timestamp_column":contract.time,"rows":count,
            "exact_server_count_before":exact,"exact_server_count_after":final_count,
            "null_clock_rows_outside_timestamp_filter":null_clock,"first_utc":first.isoformat() if first else None,
            "last_utc":last.isoformat() if last else None,"max_id_in_scope":boundary,
            "pages":len(pages),"selected_columns":fields,"sha256":sha(file)}
    json_write(output/(contract.name+".pages.json"),pages)
    print(f"{contract.name}: {count} verified rows, {len(pages)} pages",flush=True)
    return result


def run(api,output,delay,snapshot=None):
    if (output/"SNAPSHOT_MANIFEST.json").exists():
        raise FileExistsError("This dataset already has a verified snapshot")
    snapshot=instant(snapshot).isoformat() if snapshot else utc_now()
    catalog,_=api.get(headers={"Accept":"application/openapi+json"})
    definitions=catalog.get("definitions",{})
    required(definitions,"Devices",DEVICE_META)
    required(definitions,"TelemetryWatermarks",(*WATERMARK,"DeviceCode"))
    for table in HISTORY:
        required(definitions,table.name,(*table.fields,"DeviceId"))
    visible_columns={name:list(record.get("properties",{})) for name,record in definitions.items()
                     if name not in {"Users","UserPushTokens","AuditLogs"}}
    json_write(output/"SCHEMA_SCOPE.json",{"discovery":"live PostgREST OpenAPI exposed definitions",
               "visible_relations":sorted(definitions),"research_columns":visible_columns})
    devices,_=api.get("Devices",[("select",",".join(DEVICE_META)),("DeviceCode",f"eq.{DEVICE}"),("limit","2")])
    if len(devices)!=1 or devices[0]["DeviceCode"]!=DEVICE:
        raise ValueError("Authorized device not uniquely present")
    device_id=devices[0]["Id"]
    captured=utc_now()
    denied={}
    try:
        watermark,_=api.get("TelemetryWatermarks",[("select",",".join(WATERMARK)),("DeviceCode",f"eq.{DEVICE}")])
        if len(watermark)>1:
            raise ValueError("Unexpected watermark cardinality")
        json_write(output/"CURRENT_WATERMARK.json",{"query_started_utc":captured,"rows":watermark,
                   "scope":"current singleton captured separately; not telemetry history or snapshot fence"})
    except ReadDenied as error:
        denied["TelemetryWatermarks"]=error.status
        json_write(output/"CURRENT_WATERMARK.json",{"query_started_utc":captured,
                   "status":"access denied","http_status":error.status})
    json_write(output/"SNAPSHOT_STARTED.json",{"snapshot_cutoff_utc":snapshot,"device":DEVICE})
    results=[]
    for contract in HISTORY:
        fields=contract.fields
        if contract.name=="SensorReadings":
            present=visible_columns[contract.name]
            optional={"bootid","bootepoch","sequence","sampledat","sampledatunix","mq2do","mq2_do","timestamp"}
            fields=(*fields,*(col for col in present if col.lower() in optional and col not in fields))
        try:
            results.append(export_table(api,contract,fields,device_id,snapshot,output,delay))
        except ReadDenied as error:
            if contract.name=="SensorReadings":
                raise
            denied[contract.name]=error.status
        time.sleep(delay)
    json_write(output/"SNAPSHOT_MANIFEST.json",{"snapshot_cutoff_utc":snapshot,"finished_utc":utc_now(),
       "device":DEVICE,"endpoint_strategy":"GET/HEAD only; timestamp fence plus per-table integer upper ID; exact counts before and after",
       "page_size_requested":PAGE_SIZE,"inter_page_delay_s":delay,"requests":api.requests,
       "mutable_fields":"no shared MVCC transaction; field values can reflect read time; rows with later primary IDs or dates are excluded",
       "null_clock_policy":"reported but excluded from timestamp snapshot when present",
       "watermark_scope":"point lookup, stored separately","access_denied":denied,
       "tables":results})
    print("Snapshot verified:",snapshot,flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--origin",required=True)
    parser.add_argument("--out",required=True,type=Path)
    parser.add_argument("--delay",type=float,default=.25)
    parser.add_argument("--snapshot",help="UTC bounds previously recorded for an incomplete attempt")
    args=parser.parse_args()
    if args.delay<.15:
        parser.error("--delay must be at least .15 s")
    args.out.mkdir(parents=True,exist_ok=True)
    run(Rest(args.origin,os.environ.pop("ANTAM_PHASE6A_APIKEY")),args.out,args.delay,args.snapshot)
