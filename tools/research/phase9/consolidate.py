"""Build consolidated tables, retaining experiment scopes and source row links."""
import argparse
import csv
from pathlib import Path
import json
import subprocess


def read(path):
    with path.open(encoding="utf-8-sig",newline="") as handle:
        return list(csv.DictReader(handle))


def write(path,rows):
    if not rows:
        raise ValueError("Unexpected empty registry")
    columns=list(dict.fromkeys(k for row in rows for k in row))
    with path.open("w",encoding="utf-8",newline="") as handle:
        out=csv.DictWriter(handle,fieldnames=columns,lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


def commit(root,path):
    return subprocess.run(["git","log","-1","--format=%h","--",path],cwd=root,check=True,
                          capture_output=True,text=True).stdout.strip() or "phase9"


def context(row,*names):
    return next((row.get(k,"") for k in names if row.get(k)),"")


def historical_status(status,env,test):
    s=status.upper()
    e=env.upper()
    if "BLOCKED" in s or "POLICY_APPROVAL" in s:
        return "BLOCKED"
    if "FAIL" in s:
        return "FAIL"
    if "PARTIAL" in s or "OBSERVED" in s:
        return "PARTIAL"
    if "UNVERIFIED" in s:
        return "UNVERIFIED"
    if "OWNER" in s:
        return "OWNER_CONFIRMED"
    if "PASS" not in s:
        return "INHERITED"
    if s=="PASS_LIVE" or "PRODUCTION" in e:
        return "PASS_PRODUCTION"
    if s=="PASS_REAL":
        return s
    if "STAGING" in e or "LOOPBACK" in e or test.startswith("STAGE-"):
        return "PASS_STAGING"
    if "HOST" in e or "HOST" in s or "TWIN" in test:
        return "PASS_HOST"
    if "SIMULAT" in e:
        return "PASS_SIMULATED"
    if any(k in e for k in ("REAL_DEVICE","ESP32 ROM","ESP32","ANDROID 15")):
        return "PASS_REAL"
    return "INHERITED"


def evidence(root,manual,out):
    source_files=(
        ("0B","docs/audit/phase-0b/TEST_REGISTRY.csv"),("0C","docs/audit/phase-0c/TEST_REGISTRY.csv"),
        ("1A","docs/audit/phase-1a/TEST_REGISTRY.csv"),("1B","docs/audit/phase-1b/TEST_REGISTRY.csv"),
        ("HW","docs/audit/hardware-acceptance/TEST_REGISTRY.csv"),
        ("2A","docs/audit/phase-2a/ACCEPTANCE_HANDOVER_MATRIX.csv"),
        ("SC","docs/audit/smart-connectivity-real-device/ACCEPTANCE_MATRIX.csv"),
    )
    registry=[]
    product={}
    for phase,path in source_files:
        anchor=commit(root,path)
        for rowid,r in enumerate(read(root/path),2):
            identifier=context(r,"test_id","ID","id")
            if not identifier:
                raise ValueError(f"Missing test ID {path}:{rowid}")
            label=context(r,"Case","group","result")
            prior=context(r,"status","Status","Result","result")
            description=context(r,"Evidence or blocker","Scope or prerequisite","result")
            environment=context(r,"environment","Environment") or ("Real-device report" if phase=="SC" else "See source")
            ev={"test_id":identifier,"title":label,"status":historical_status(prior,environment,identifier),
                "environment":environment,"evidence_commit":anchor,"evidence":f"{path}:{rowid}",
                "summary":description,"remaining":description if ("BLOCKED" in prior or "PARTIAL" in prior) else "",
                "source_phase":phase,"source_status":prior}
            registry.append(ev)
            if phase=="SC":
                product[identifier]=ev
    for active in read(manual):
        rec={**active,"source_phase":"9","source_status":active["status"]}
        registry.append(rec)
        product[rec["test_id"]]=rec
    write(out/"MASTER_EVIDENCE_REGISTRY.csv",registry)
    write(out/"MASTER_ACCEPTANCE_MATRIX.csv",list(product.values()))


def research(root,out):
    ai={
      "2B":("docs/research/MODEL_BENCHMARK.csv","TN1947","fire/nuisance by run; windows and replay"),
      "4":("docs/research/phase-4/ROBUSTNESS_BENCHMARK.csv","EN54","campaign-based fire/nuisance and stress"),
      "5":("docs/research/phase-5/CROSS_DOMAIN_BENCHMARK.csv","FR4019","frozen transfer at 120 s; eight runs"),
      "6A":("docs/research/phase-6a/MODEL_BENCHMARK.csv","AN_TAM_REAL","weak firmware agreement; no fire ground truth"),
      "6B":("docs/research/phase-6b/MODEL_BENCHMARK_UPDATE.csv","UCI309","source release-phase discrimination"),
      "6C":("docs/research/phase-6c/MODEL_BENCHMARK_UPDATE.csv","UCI270/AN_TAM_REAL","gas identity drift or weak agreement by source"),
      "7":("docs/research/phase-7/MODEL_BENCHMARK.csv","Mendeley","single-site held-out versus annotation +120 s"),
      "8":("docs/research/phase-8/ROBUSTNESS_BENCHMARK.csv","Mendeley","same seven previously opened; exploratory +120 s"),
    }
    rows=[]
    for phase,(path,source,scope) in ai.items():
        for line,row in enumerate(read(root/path),2):
            rows.append({"phase":phase,"dataset":context(row,"source") or source,"scope":scope,
                         "variant":context(row,"variant"),"domain_or_test_batch":context(row,"domain","test_batch","target"),
                         "method":context(row,"method"),"observations":context(row,"trials","n","measurements","rows","frames","runs"),
                         "f1":context(row,"f1","macro_f1","f1_weak_including_abstention"),
                         "precision":context(row,"precision","macro_precision","precision_weak"),
                         "recall":context(row,"recall","macro_recall","recall_weak_including_abstention"),
                         "coverage":context(row,"coverage"),
                         "fp":context(row,"fp","weak_fp"),"fn_scored_or_source":context(row,"fn_scored","fn","weak_fn_scored"),
                         "fire_or_positive_unknown":context(row,"unknown_positive","unknown_fire","unscored_weak_positive"),
                         "pr_auc":context(row,"pr_auc","pr_auc_scored","pr_auc_on_scored","macro_pr_auc","accepted_trapezoid_pr_auc","accepted_pr_auc","pr_auc_on_scored_weak"),
                         "source_row":f"{path}:{line}"})
    write(out/"AI_BENCHMARK_MASTER.csv",rows)
    rules=json.loads((root/"docs/audit/phase-0c/RULE_BASELINE_V3.json").read_text(encoding="utf-8"))
    assert (len(rules["rules"]),len(rules["transitions"]),len(rules["states"]))==(141,33,7)
    coverage={}
    for phase,path,key in (("3","docs/research/TWIN_COVERAGE_MATRIX.csv","result"),
                             ("4","docs/research/phase-4/TWIN_COVERAGE_UPDATE.csv","status"),
                             ("5","docs/research/phase-5/TWIN_COVERAGE_UPDATE.csv","matched_in_phase5")):
        coverage[phase]={r["id"]:r[key] for r in read(root/path)}
    write(out/"TWIN_COVERAGE_FINAL.csv",[
        {"id":r["id"],"from":r["from"],"to":r["to"],"rule":r["rule_id"],
         "phase3":coverage["3"].get(r["id"],""),"phase4":coverage["4"].get(r["id"],""),
         "phase5_host_matches":coverage["5"].get(r["id"],""),"physical_transition":"BLOCKED",
         "phase9":"INHERITED; no new physical timing"} for r in rules["transitions"]])
    deck=[]
    rel={
        "3":("docs/research/RELIABILITY_BASELINE_COMPARISON.csv","component simulation"),
        "4":("docs/research/phase-4/QUEUE_PRESSURE_METRICS.csv","finite queue stress"),
        "5":("docs/research/phase-5/QUEUE_POLICY_PARETO_ANALYSIS.csv","paired queue stress; policy frontier"),
        "8":("docs/research/phase-8/TRANSPORT_AI_EXPERIMENT.csv","same Mendeley experimental fleet frames"),
    }
    for phase,(path,scope) in rel.items():
        for line,r in enumerate(read(root/path),2):
            deck.append({"phase":phase,"scope":scope,"policy":r.get("policy",""),
                         "condition":context(r,"workload","scenario","case","condition"),
                         "offered":context(r,"offered","offered_by_deadline"),"capacity":context(r,"capacity"),
                         "committed":context(r,"commit_unique","committed"),"by_deadline":context(r,"committed_by_deadline","within_deadline"),
                         "ack":context(r,"ack_rate","ack"),"overflow_or_total_loss":context(r,"total_lost","overflow_drop","loss"),
                         "fresh_frames":context(r,"useful_fresh_fleet_frames"),"f1":context(r,"f1"),
                         "coverage":context(r,"coverage"),"method":context(r,"method"),"source_row":f"{path}:{line}"})
    for policy,by_deadline,committed,fresh in (("send_once",672,672,136),("durable_fifo",816,848,128),
                                               ("adaptive_reserve",784,800,96)):
        deck.append({"phase":"5","scope":"FR4019 integrated 24 slots 31s loss; matched",
                     "policy":policy,"condition":"humidity_missing_outage_31s","offered":968,"capacity":24,
                     "committed":committed,"by_deadline":by_deadline,"fresh_frames":fresh,
                     "f1":0,"coverage":1,"method":"selected Phase 5",
                     "source_row":"docs/research/phase-5/INTEGRATED_EXPERIMENT_REPORT.md"})
    write(out/"RELIABILITY_BENCHMARK_MASTER.csv",deck)


def main(root,updates,out):
    out.mkdir(parents=True,exist_ok=True)
    evidence(root,updates,out)
    research(root,out)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ("root","updates","out"):
        p.add_argument(f"--{arg}",type=Path,required=True)
    a=p.parse_args()
    main(a.root,a.updates,a.out)
