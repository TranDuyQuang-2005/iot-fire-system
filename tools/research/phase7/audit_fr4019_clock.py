"""Check whether existing FR4019 clock support can satisfy the frozen Phase 7 baseline."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

import xlrd


def source_seconds(path):
    book=xlrd.open_workbook(path,on_demand=True)
    try:
        sheet=book.sheet_by_name("Instruments")
        header=[str(x).strip() for x in sheet.row_values(0)]
        if not {"Time (s)","T (deg C)","Rel Humidity (%)"}<=set(header):
            raise ValueError(f"Missing clock or thermal columns: {path.name}")
        return sorted({float(x) for x in sheet.col_values(header.index("Time (s)"),start_rowx=1)
                       if isinstance(x,(int,float)) and math.isfinite(x)})
    finally:
        book.release_resources()


def audit(directory,manifest,registry,output):
    source=json.loads(manifest.read_text(encoding="utf-8"))["target"]["cohort"]
    with registry.open(encoding="utf-8-sig",newline="") as handle:
        actions={r["run"].lower():r for r in csv.DictReader(handle) if r["cohort"]=="phase5_external"}
    rows=[]
    for name,entry in source.items():
        path=directory/(name+".xls")
        if hashlib.sha256(path.read_bytes()).hexdigest()!=entry["sha256"]:
            raise ValueError(f"Previously verified workbook changed: {name}")
        event=actions[name]
        anchor=float(event["source_clock_landmark_s"] or event["secondary_landmark_s"])
        times=source_seconds(path)
        bins={math.ceil((t-anchor)/10)*10 for t in times if -180<=t-anchor<=-70}
        rows.append({"run":name,"min_workbook_s":times[0],"max_workbook_s":times[-1],
                     "investigated_action_anchor_s":anchor,"available_10s_baseline_bins":len(bins),
                     "condition_label":entry["label"],"passes_min_4_baseline_bins":len(bins)>=4})
    with output.open("w",encoding="utf-8",newline="") as handle:
        writer=csv.DictWriter(handle,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} prior workbooks verified; {sum(r['passes_min_4_baseline_bins'] for r in rows)} pass the clock gate")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("workbooks","manifest","registry","out"):
        parser.add_argument(f"--{name}",type=Path,required=True)
    a=parser.parse_args()
    audit(a.workbooks,a.manifest,a.registry,a.out)
