"""Audit EN-54 raw clock hypotheses without altering the Phase 4 dataset or scores."""

import argparse
from pathlib import Path
import sys

from cross_domain import ROOT,sha
from evaluate_legacy import legacy

sys.path.insert(0,str(ROOT/"tools/research/phase4"))
from en54 import closed_roles,profile


def audit(source,index,output):
    runs=list(closed_roles(source,index,{"site_test"}))
    rows=[]
    for run in runs:
        summary=profile(run)
        ticks=run.seconds*1000   # Recover the integer source column from the Phase 4 interpretation.
        count=int(round(ticks[-1]-ticks[0]))
        rows.append({"run":run.identifier,"condition":run.condition,"samples":len(ticks),
                     "first_raw_tick":round(ticks[0]),"last_raw_tick":round(ticks[-1]),
                     "clock_resets":summary["backwards_steps"],"duplicates":summary["duplicate_times"],
                     "observed_raw_interval":round(1000*summary["median_positive_step_s"]),
                     "phase4_literal_ms_duration_s":count/1000,"candidate_10hz_counter_duration_s":count/10,
                     "candidate_seconds_duration_s":count,"accepted_timebase":"UNRESOLVED"})
    legacy.write_csv(output/"EN54_CLOCK_HYPOTHESES.csv",rows)
    legacy.write_json(output/"EN54_CLOCK_EVIDENCE_MANIFEST.json",
                      {"source_sha256":sha(source),"source_member_index_sha256":sha(index),
                       "released_doi":"10.5281/zenodo.5707399","raw_unchanged":True,
                       "status":"BLOCKED pending mapping from source acquisition to CSV export",
                       "scope":"hypothesis comparison only; no corrected inference"})
    print(f"Audited {len(runs)} raw clocks, no timestamp rewrite")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source",type=Path,required=True)
    p.add_argument("--index",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    audit(args.source,args.index,args.out)
