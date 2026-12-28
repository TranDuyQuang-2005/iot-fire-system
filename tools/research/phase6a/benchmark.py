"""Chronological anomaly benchmark. Three WARNING samples belong to one gas test."""

import argparse
from dataclasses import dataclass
from pathlib import Path
import pickle
from time import perf_counter, process_time
import tracemalloc

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.metrics import average_precision_score, auc, confusion_matrix, precision_recall_curve
from sklearn.preprocessing import RobustScaler

from export_history import json_write, sha


SEED=60321
FAULTS=("clean","mq2_missing","dht_missing","mq2_dht_missing","mq2_flat_endpoint")
THERMAL=("temp","rh","temp_slope","rh_trend","temp_mu","rh_std")
MQ=("adc","adc_deficit","adc_rate","adc_mu","adc_sd","adc_persistence")
FUSION=(*THERMAL,*MQ,"temp_adc_corr","flame")
CASES={
    "IF_temperature_humidity":THERMAL,
    "IF_temperature_humidity_mq2":(*THERMAL,"adc"),
    "IF_mq2_temporal":MQ,
    "IF_multi_sensor_fusion":FUSION,
}
METHODS=(*CASES,"RULE_PROXY_ADC","ADC_TEMPORAL_NOVELTY","HYBRID_RELIABILITY","HYBRID_FULL")
RAW_TYPES=("temperature","humidity","smoke","flame")


@dataclass
class Fit:
    scaler: RobustScaler
    forest: IsolationForest
    threshold: float
    transform_columns: tuple
    fit_median: np.ndarray

    def score(self,x):
        matrix=np.asarray(x.loc[:,self.transform_columns])
        filled=np.where(np.isfinite(matrix),matrix,self.fit_median)
        return -self.forest.score_samples(self.scaler.transform(filled))


def read_dataset(path):
    d=pd.read_csv(path,compression="gzip",low_memory=False)
    d["ReceivedAt"]=pd.to_datetime(d.ReceivedAt,format="ISO8601",utc=True)
    if not d.ReceivedAt.is_monotonic_increasing:
        raise ValueError("Expected chronological snapshot")
    return d


def online_features(input_rows,variant="clean"):
    d=input_rows.copy()
    if variant in ("mq2_missing","mq2_dht_missing"):
        d["SmokeRaw"]=np.nan
    if variant=="mq2_flat_endpoint":
        d["SmokeRaw"]=4095
    if variant in ("dht_missing","mq2_dht_missing"):
        d["Temperature"]=np.nan
        d["Humidity"]=np.nan
    outputs=[]
    for _, session in d.groupby("research_session",sort=False):
        x=session.set_index("ReceivedAt")
        thermal=x.loc[:,["Temperature","Humidity"]].where(~x.dht_unusable,axis=0)
        temp=thermal.Temperature
        rh=thermal.Humidity
        adc=x.SmokeRaw.where(x.SmokeRaw.between(0,4095))
        dt=pd.Series(x.index,index=x.index).diff().dt.total_seconds().where(lambda v:v.gt(0))
        adc_hist=adc.rolling("120s",closed="left",min_periods=4)
        dht_baseline=temp.rolling("60s",closed="left",min_periods=3).mean()
        rh_baseline=rh.rolling("60s",closed="left",min_periods=3).mean()
        minimum_adc_history=adc_hist.count()
        reliability_adc=adc.notna()&minimum_adc_history.ge(4)
        reliability_dht=temp.notna()&rh.notna()&dht_baseline.notna()&rh_baseline.notna()
        observed_adc=(adc-2000).le(0).where(adc.notna())
        temperature_window=temp.rolling("120s",min_periods=5)
        adc_window=adc.rolling("120s",min_periods=5)
        active_variance=temperature_window.std().gt(0)&adc_window.std().gt(0)
        # The right-closed window includes only observations received as of the current row.
        f=pd.DataFrame({
            "temp":temp,"rh":rh,"temp_slope":(temp-temp.shift())/dt,
            "rh_trend":rh-rh_baseline,"temp_mu":temp.rolling("60s",min_periods=3).mean(),
            "rh_std":rh.rolling("60s",min_periods=3).std(),
            "adc":adc,"adc_deficit":adc_hist.median()-adc,"adc_rate":(adc-adc.shift())/dt,
            "adc_mu":adc.rolling("60s",min_periods=3).mean(),"adc_sd":adc.rolling("60s",min_periods=3).std(),
            "adc_persistence":observed_adc.astype(float).rolling("60s",min_periods=3).mean(),
            "temp_adc_corr":temperature_window.corr(adc).where(active_variance).clip(-1,1),
            "flame":x.FlameDetected.map({True:1.,False:0.}),
            "adc_ready":reliability_adc,"dht_ready":reliability_dht,
            "mq_missing":adc.isna(),"dht_missing":temp.isna()|rh.isna(),
            "session":x.research_session,
        })
        outputs.append(f.replace([np.inf,-np.inf],np.nan).reset_index(drop=True))
    return pd.concat(outputs,ignore_index=True)


def split(d):
    target=d.loc[d.SystemState.eq("WARNING")&d.SmokeRaw.ne(4095),"research_session"]
    if target.nunique()!=1:
        raise ValueError("This registered pilot requires one held-out exposure session")
    h=int(target.iloc[0])
    sessions=sorted(d.loc[d.research_session<h,"research_session"].unique())
    if len(sessions)<5:
        raise ValueError("Insufficient distinct chronology")
    # Two contiguous prior groups for validation with group boundary purges.
    validation=tuple(sessions[-3:])
    training=tuple(sessions[:-3])
    start=d.loc[d.research_session.isin(validation),"ReceivedAt"].min()
    cutoff=d.loc[d.research_session.eq(h),"ReceivedAt"].min()
    fit_scope=d.research_session.isin(training)&d.ReceivedAt.lt(start-pd.Timedelta(seconds=300))
    cal_scope=d.research_session.isin(validation)&d.ReceivedAt.lt(cutoff-pd.Timedelta(seconds=300))
    return fit_scope,cal_scope,d.research_session.eq(h),training,validation,h


def eligibility(features,method):
    dht,adc=features.dht_ready,features.adc_ready
    if method=="IF_temperature_humidity":
        return dht
    if method=="IF_mq2_temporal":
        return adc
    return dht&adc


def fit_models(f,d,train_scope,validation_scope,excluded_incidents):
    def contextual(ids):
        return bool(set(str(ids).split("|")) & excluded_incidents)
    core=d.SystemState.eq("NORMAL")&~d.incident_context_ids.map(contextual)
    matched_ready=f.dht_ready & f.adc_ready
    models={}
    configs=[]
    for method,columns in CASES.items():
        train=f.loc[core&train_scope&matched_ready,columns]
        val=f.loc[core&validation_scope&matched_ready,columns]
        if len(train)<50 or len(val)<30:
            raise ValueError(f"Insufficient training/validation for {method}")
        # Drop constant or unavailable training dimensions; preserve original feature evidence.
        names=tuple(col for col in columns if train[col].nunique(dropna=True)>1)
        if not names:
            # With no variation, fit an explicit constant null detector; no implicit imputation anomaly.
            models[method]=None
            configs.append({"method":method,"train":len(train),"validation":len(val),
                            "used_features":"","cutoff":None,"state":"NO_TRAIN_VARIATION"})
            continue
        matrix=train.loc[:,names].to_numpy()
        median=np.nanmedian(matrix,axis=0)
        matrix=np.where(np.isfinite(matrix),matrix,median)
        scaler=RobustScaler().fit(matrix)
        estimator=IsolationForest(n_estimators=64,max_samples=min(256,len(train)),random_state=SEED,n_jobs=1)
        estimator.fit(scaler.transform(matrix))
        fitted=Fit(scaler,estimator,0.,names,median)
        fitted.threshold=float(np.quantile(fitted.score(val),.99))
        models[method]=fitted
        configs.append({"method":method,"train":len(train),"validation":len(val),"used_features":"|".join(names),
                        "cutoff":fitted.threshold,"state":"FITTED"})
    return models,configs


def decisions(features,models):
    result={}
    for method,fitted in models.items():
        active=eligibility(features,method).to_numpy()
        if fitted is None:
            # A null detector lacks a learnable signal and cannot provide a valid negative assertion.
            scores=np.full(len(features),np.nan)
            result[method]=(scores,np.full(len(features),"UNKNOWN",dtype=object))
            continue
        score=np.full(len(features),np.nan)
        if active.any():
            score[active]=fitted.score(features.loc[active])
        states=np.where(active,np.where(score>fitted.threshold,"ALERT","NO_ALERT"),"UNKNOWN")
        result[method]=(score/fitted.threshold,states)
    valid=(features.adc.notna()).to_numpy()
    proxy=np.where(valid,(4095-features.adc)/2095,np.nan)
    rule=np.where(valid,np.where(features.adc<2000,"ALERT","NO_ALERT"),"UNKNOWN")
    result["RULE_PROXY_ADC"]=(proxy,rule)
    usable=features.adc_ready.to_numpy()
    reference=features.adc_deficit.to_numpy()
    # One-sided innovation relative to previous valid samples; the threshold is 50% of the ADC range.
    novelty=np.where(usable,np.maximum(0,reference)/(4095/2),np.nan)
    result["ADC_TEMPORAL_NOVELTY"]=(novelty,np.where(usable,np.where(novelty>=1.,"ALERT","NO_ALERT"),"UNKNOWN"))
    rt=result["IF_temperature_humidity"][0]
    fused=result["IF_multi_sensor_fusion"][0]
    for method,branch in (("HYBRID_RELIABILITY",rt),("HYBRID_FULL",np.fmax(rt,fused))):
        combined=np.fmax(branch,novelty)
        gate=np.isfinite(combined)
        state=np.where(gate,np.where(combined>=1,"ALERT","NO_ALERT"),"UNKNOWN")
        result[method]=(combined,state)
    return result


def safe_ratio(a,b):
    return float(a/b) if b else None


def score_table(d,outputs,variant,confirmed):
    # WARNING is a firmware-derived diagnostic target; this is not a gas-truth classifier.
    y=d.SystemState.eq("WARNING").to_numpy()
    owner_span=d.ReceivedAt.between(pd.Timestamp(confirmed["start_utc"]),pd.Timestamp(confirmed["end_utc"]))
    out,pred=[],[]
    for name,(risk,state) in outputs.items():
        alert=state=="ALERT"
        known=state!="UNKNOWN"
        t,f,n,p=map(int,confusion_matrix(y,alert,labels=[False,True]).ravel())
        q,r,_=precision_recall_curve(y[known],risk[known]) if len(np.unique(y[known]))==2 else (None,None,None)
        row={"method":name,"variant":variant,"target":"FIRMWARE_WARNING_SAME_FRAME_EXPLORATORY",
             "rows":len(y),"weak_positive_rows":int(y.sum()),"confirmed_positive_incidents":1,
             "coverage":float(known.mean()),"unknown_rows":int((~known).sum()),
             "tn":t,"fp":f,"fn":n,"tp":p,"precision":safe_ratio(p,p+f),"recall":safe_ratio(p,p+n),
             "f1":safe_ratio(2*p,2*p+f+n),"fpr":safe_ratio(f,f+t),"fnr":safe_ratio(n,n+p),
             "accepted_ap":float(average_precision_score(y[known],risk[known])) if q is not None else None,
             "accepted_pr_auc":float(auc(r,q)) if q is not None else None,
             "incident_alert_any":bool(np.any(alert&owner_span)),
             "incident_alert_rows":int(np.sum(alert&owner_span)),
             "unverified_background_alert_rows":int(np.sum(alert&~owner_span))}
        out.append(row)
        pred.append(pd.DataFrame({"receive_utc":d.ReceivedAt.to_numpy(),"variant":variant,"method":name,
                                  "score":risk,"advisory":state,"firmware_warning":y,"within_owner_interval":owner_span.to_numpy()}))
    return out,pred


def resource_examples(f,models):
    rows=[]
    for method,model in models.items():
        if model is None:
            continue
        eligible=f.loc[eligibility(f,method)].head(50)
        if eligible.empty:
            continue
        tracing=[]
        cpu_before=process_time()
        tracemalloc.start()
        for i in range(len(eligible)):
            before=perf_counter()
            model.score(eligible.iloc[i:i+1])
            tracing.append((perf_counter()-before)*1000)
        cpu=(process_time()-cpu_before)*1000
        _,heap=tracemalloc.get_traced_memory()
        tracemalloc.stop()
        rows.append({"method":method,"runs":len(eligible),"wall_p50_ms":np.quantile(tracing,.50),
                     "wall_p95_ms":np.quantile(tracing,.95),"cpu_ms_per_call":cpu/len(eligible),
                     "python_traced_peak_bytes":heap,"model_pickle_bytes":len(pickle.dumps(vars(model),protocol=5)),
                     "scope":"host single-row model scoring with profiler; excludes feature extraction"})
    return rows


def main(dataset,catalog,confirmation,out):
    import json

    d=read_dataset(dataset)
    c=pd.read_csv(catalog)
    owner=json.loads(confirmation.read_text(encoding="utf8"))
    fit_scope,val_scope,heldout,train_sessions,val_sessions,test_session=split(d)
    nonbaseline=set(c.loc[c.family.isin(["safety_fire","gas_smoke","sensor_quality"]),"incident"])
    plan={"seed":SEED,"dataset_sha256":sha(dataset),"incidents_sha256":sha(catalog),
          "partition":"whole research sessions plus 300 s purge before the next partition",
          "train_sessions":[int(x) for x in train_sessions],"validation_sessions":[int(x) for x in val_sessions],
          "test_session":test_session,"raw_partition_counts":{"train":int(fit_scope.sum()),
              "validation":int(val_scope.sum()),"test":int(heldout.sum())},
          "thresholds":"IF score 99th percentile on prior normal validation; rule proxy AO<2000; temporal novelty ≥50% ADC range from trailing median",
          "reference":"same-frame firmware WARNING for descriptive diagnostics, one user-confirmed gas interval for event response",
          "scope":"exploratory; incident known before design; no external validation or independent negatives",
          "matched_comparison":"same fit and validation rows for all Isolation Forest ablations; compare paired complete-input scores separately; serving masks differ by configuration",
          "stress":FAULTS,"methods":METHODS}
    json_write(out/"AI_RESEARCH_PROTOCOL.json",plan)
    clean=online_features(d.loc[~heldout].reset_index(drop=True))
    dev=d.loc[~heldout].reset_index(drop=True)
    models,configs=fit_models(clean,dev,fit_scope.loc[~heldout].reset_index(drop=True),
                               val_scope.loc[~heldout].reset_index(drop=True),nonbaseline)
    model=out/"ANOMALY_MODELS.pkl"
    model.write_bytes(pickle.dumps({name:vars(fitted) if fitted is not None else None
                                    for name,fitted in models.items()},protocol=5))
    json_write(out/"FITTED_MODEL_MANIFEST.json",{"artifact_sha256":sha(model),"configurations":configs})
    test=d.loc[heldout].reset_index(drop=True)
    all_metrics,all_predictions=[],[]
    for case in FAULTS:
        f=online_features(test,case)
        infer=decisions(f,models)
        stats,details=score_table(test,infer,case,owner)
        all_metrics.extend(stats)
        all_predictions.extend(details)
        if case=="clean":
            resources=resource_examples(f,models)
            pd.DataFrame(resources).to_csv(out/"MODEL_RESOURCES.csv",index=False)
            left=infer["IF_temperature_humidity"][0]
            paired=[]
            for name in ("IF_temperature_humidity_mq2","IF_multi_sensor_fusion"):
                right=infer[name][0]
                shared=np.isfinite(left)&np.isfinite(right)
                paired.append({"baseline":"IF_temperature_humidity","candidate":name,
                               "matched_eligible_rows":int(shared.sum()),
                               "score_disagreements":int((~np.isclose(left[shared],right[shared])).sum()),
                               "alert_disagreements":int(np.sum(infer["IF_temperature_humidity"][1][shared]
                                                                !=infer[name][1][shared])),
                               "candidate_retained_features":"|".join(models[name].transform_columns)})
            pd.DataFrame(paired).to_csv(out/"MATCHED_IF_ABLATION.csv",index=False)
            f.insert(0,"receive_utc",test.ReceivedAt)
            f.to_csv(out/"HOLDOUT_CAUSAL_FEATURES_PRIVATE.csv.gz",index=False,
                     compression={"method":"gzip","mtime":0})
    pd.DataFrame(all_metrics).to_csv(out/"MODEL_BENCHMARK.csv",index=False)
    pd.concat(all_predictions).to_csv(out/"MODEL_PREDICTIONS_PRIVATE.csv.gz",index=False,
                                    compression={"method":"gzip","mtime":0})
    print(f"{len(all_metrics)} method/fault rows, one observed exposure; frozen host anomaly artifacts")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dataset",type=Path,required=True)
    p.add_argument("--catalog",type=Path,required=True)
    p.add_argument("--owner-confirmation",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(exist_ok=True,parents=True)
    main(a.dataset,a.catalog,a.owner_confirmation,a.out)
