"""Build a causal FR4019 workbook alignment and preserve an independent event ledger."""

import argparse
import csv
import json
from pathlib import Path
import re

import numpy as np
import xlrd

from en54 import file_hash
from evaluate import write_json


REFERENCES = {
    "mhn06": {"classification":"nuisance", "condition":"toast, floor fan off",
              "revised_figure":147, "anchor":"toaster on", "anchor_s":0, "fire_onset_s":None,
              "secondary":"toaster off", "secondary_s":240},
    "mhn22": {"classification":"nuisance", "condition":"toast, floor fan on",
              "revised_figure":149, "anchor":"toaster on", "anchor_s":0, "fire_onset_s":None,
              "secondary":"toaster off", "secondary_s":255},
    "mhn40": {"classification":"controlled incipient", "condition":"PU foam, floor fan off, observed flaming",
              "revised_figure":182, "anchor":"igniter energized", "anchor_s":0, "fire_onset_s":None,
              "secondary":"observed transition to flame", "secondary_s":798},
    "mhn41": {"classification":"controlled incipient", "condition":"PU foam, floor fan off, smoldering stopped",
              "revised_figure":183, "anchor":"igniter energized", "anchor_s":0, "fire_onset_s":None,
              "secondary":"test stopped (text, approximate)", "secondary_s":800},
}
REPORT = "https://www.nist.gov/system/files/documents/2017/04/28/NIST_TN_1455-1_Feb2008.pdf"


def value(data):
    return float(data) if isinstance(data,(int,float)) and np.isfinite(data) else None


def time_columns(headers):
    if headers and headers[0]=="Time (s)":
        return {None:0}
    return {m.group(1):i for i,name in enumerate(headers) if (m:=re.match(r"([A-G])\s*-\s*Time \(s\)",name))}


def extract(sheet):
    header=[str(value).strip() for value in sheet.row_values(0)]
    clocks=time_columns(header)
    if not clocks:
        raise ValueError(f"Missing clock in {sheet.name}")
    series={}
    for i,name in enumerate(header):
        if i in clocks.values() or not name:
            continue
        group=name[0] if None not in clocks else None
        if group not in clocks:
            raise ValueError(f"Unrecognized clock association in {sheet.name}: {name}")
        samples={}
        missing=0
        for row in range(1,sheet.nrows):
            t=value(sheet.cell_value(row,clocks[group]))
            signal=value(sheet.cell_value(row,i))
            if t is None or signal is None:
                missing+=1
            else:
                samples.setdefault(t,signal)
        times=np.array(sorted(samples),dtype=float)
        if len(times)<2:
            continue
        series[f"{sheet.name}_{name}"]=(times, np.array([samples[t] for t in times]), missing,
                                         float(np.median(np.diff(times))))
    return series


def align(series):
    min_t=int(np.floor(min(t[0] for t,*_ in series.values())))
    max_t=int(np.ceil(max(t[-1] for t,*_ in series.values())))
    grid=np.arange(min_t,max_t+1)
    aligned={}
    for name,(t,values,_,step) in series.items():
        selected=np.searchsorted(t,grid,side="right")-1
        clipped=np.maximum(selected,0)
        valid=(selected>=0)&(grid<=t[-1])&(grid-t[clipped]<=max(1.,step)*1.05)
        aligned[name]=[(float(values[j]),float(grid[i]-t[j])) if valid[i] else (None,None)
                       for i,j in enumerate(clipped)]
    return grid,aligned


def run(source,output):
    ledger=[]
    for run_id, landmarks in REFERENCES.items():
        path=source/(run_id+".xls")
        book=xlrd.open_workbook(path,on_demand=True)
        series={}
        for sheet in book.sheets():
            series.update(extract(sheet))
        grid,aligned=align(series)
        with (output/(run_id+"_aligned.csv")).open("w",encoding="utf-8",newline="") as f:
            writer=csv.writer(f,lineterminator="\n")
            writer.writerow(["relative_s",*[field for name in aligned for field in (name,name+"_age_s")]])
            for i,tick in enumerate(grid):
                writer.writerow([tick,*[x for rows in aligned.values() for x in rows[i]]])
        ledger.append({"run":run_id,**landmarks,"nist_revised_report":REPORT,
                       "sha256":file_hash(path),"alignment":"1 s causal last sample within native cadence; absent beyond native support; no new offset inferred",
                       "channels":{name:{"samples":len(t),"dropped_or_missing":gap,"first_s":float(t[0]),
                                         "last_s":float(t[-1]),"native_median_step_s":step,
                                         "covered_grid_s":sum(v is not None for v,_ in aligned[name])}
                                   for name,(t,_,gap,step) in series.items()}})
    write_json(output/"FR4019_ALIGNMENT_AND_LANDMARKS.json",ledger)
    print(f"Aligned {len(ledger)} workbooks on published source origins; fire onset unavailable")


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(exist_ok=True,parents=True)
    run(a.input,a.out)
