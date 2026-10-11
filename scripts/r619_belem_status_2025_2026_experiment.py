"""R6.19 — ONE pre-defined Belém-style B0/B1 ablation, 2025 -> 2026.

Data exclusively SAME Status API sourcesId=202 (CVLI) and 204
(CVP), every month 2025-01..2026-09, no bank/XLSX row mixing.
Target at bairro b in month t+1: any geolocated CVLI-victim
OBSERVED IN STATUS. CVP input is OBSERVED IN STATUS ONLY and
partially covered. Zero is ZERO RECORDED, NOT "ZERO TRUE CRIME".

B0 RF CVLI history, seasonal/calendar, city aggregate CVLI.
B1 identical RF/features/hyperparameters + geolocated CVP last
1 and 3 months at the same official fixed bairro and city context.
Training outcomes Apr-Dec 2025; evaluation Jan-Sep 2026
(no 2026 outcomes used to fit or tune), no holdout 2027 access.
No prediction/rank per bairro exported. Do not label results as
blind or independent confirmatory, 2026 was explored previously.
"""
from __future__ import annotations
from pathlib import Path
import hashlib,json,sys
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (average_precision_score,roc_auc_score,
                             brier_score_loss,log_loss)
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.r619_status_geocoding_audit import read_blocks,MONTHS,GEO,DIR
OUT=ROOT/"data/runtime/research/r619_belem_status_2025train_2026eval.json"

SEED=616
ESTIMATORS=250
DEPTH=6
MIN_SAMPLES_LEAF=30
FEATURES_BASE=("month_sin","month_cos","time_trend",
               "city_cvli_previous_1m_log","city_cvli_previous_3m_log",
               "bairro_cvli_previous_1m_log","bairro_cvli_previous_3m_log",
               "bairro_cvli_positive_previous_3m")
FEATURES_CVP=("bairro_cvp_OBSERVED_previous_1m_log",
              "bairro_cvp_OBSERVED_previous_3m_log",
              "city_cvp_OBSERVED_previous_1m_log",
              "bairro_cvp_OBSERVED_share_of_city_3m")
TOP_N=24  # nearest integer to 20% of 121 fixed neighborhoods

def panel():
    blocks,audit=read_blocks()
    cvli=np.stack([blocks[("CVLI",m)] for m in MONTHS])
    cvp=np.stack([blocks[("CVP",m)] for m in MONTHS])
    if cvli.shape!=cvp.shape or cvli.shape!=(21,121):
        raise ValueError("Unexpected spatial/time panel dimensions")
    # Every CVLI event must be represented; no invented labels.
    if any(r["category"]=="CVLI" and r["total_api"]!=r["assigned_to_bairro"]
            for r in audit):raise ValueError("Unassigned CVLI victims => cannot label")
    base=[];aug=[];targets=[];times=[]
    for t in range(2,len(MONTHS)-1):
        t_plus_1=MONTHS[t+1]
        year=int(t_plus_1[:4])
        cvli_3=cvli[t-2:t+1].sum(axis=0)
        cvp_3=cvp[t-2:t+1].sum(axis=0)
        city_cvli_1=int(cvli[t].sum())
        city_cvli_3=int(cvli[t-2:t+1].sum())
        city_cvp_1=int(cvp[t].sum())
        city_cvp_3=max(1,int(cvp_3.sum()))
        next_month=int(t_plus_1[-2:])
        global_x=[np.sin(2*np.pi*next_month/12),
                   np.cos(2*np.pi*next_month/12),
                   (t+1)/12.,
                   np.log1p(city_cvli_1),
                   np.log1p(city_cvli_3)]
        for b in range(cvli.shape[1]):
            x0=[*global_x,
                np.log1p(float(cvli[t,b])),
                np.log1p(float(cvli_3[b])),
                int(np.count_nonzero(cvli[t-2:t+1,b]))]
            x1=[*x0,
                np.log1p(float(cvp[t,b])),
                np.log1p(float(cvp_3[b])),
                np.log1p(float(city_cvp_1)),
                float(cvp_3[b]/city_cvp_3)]
            base.append(x0);aug.append(x1)
            targets.append(int(cvli[t+1,b]>0))
            times.append({"year":year,"month":t_plus_1,
                          "neighborhood_index":b,"last_feature_month":MONTHS[t]})
    y=np.array(targets,dtype=np.int32)
    X0=np.asarray(base,dtype=float)
    X1=np.asarray(aug,dtype=float)
    meta=pd.DataFrame(times)
    return (X0,X1),y,meta,{"cvli":cvli,"cvp":cvp,"audit":audit}

def rf_predict(X,y,train,test):
    if not (set(np.unique(y[train]))=={0,1}):
        raise ValueError("CVLI classes missing in fit")
    model=RandomForestClassifier(
        n_estimators=ESTIMATORS,max_depth=DEPTH,
        min_samples_leaf=MIN_SAMPLES_LEAF,
        max_features=.75,random_state=SEED,n_jobs=1)
    model.fit(X[train],y[train])
    prob=model.predict_proba(X[test])[:,1]
    return np.clip(prob,1e-6,1-1e-6)

def precision_at_fixed_area(y,score,months):
    true_events=0;capture=0;false_alarms=0
    for month in sorted(set(months)):
        ix=np.flatnonzero(months==month)
        ranks=ix[np.argsort(-score[ix],kind="stable")[:TOP_N]]
        capture+=int(y[ranks].sum())
        true_events+=int(y[ix].sum())
        false_alarms+=int((y[ranks]==0).sum())
    return {"top_24_of_121_bairros_each_month":True,
       "positive_bairro_months_captured":capture,
       "all_positive_bairro_months":true_events,
       "recall_at_20pct_territory":round(capture/max(true_events,1),5),
       "negative_bairro_months_selected":false_alarms,
       "selected_bairro_months":int(len(set(months))*TOP_N)}

def metrics(y,p,months):
    v={"instances":len(y),
       "positive_bairro_months":int(y.sum()),
       "prevalence":round(float(y.mean()),6),
       "pr_auc_average_precision":round(float(average_precision_score(y,p)),6),
       "roc_auc":round(float(roc_auc_score(y,p)),6),
       "brier":round(float(brier_score_loss(y,p)),6),
       "log_loss":round(float(log_loss(y,p,labels=[0,1])),6)}
    v.update(precision_at_fixed_area(y,p,months))
    return v

def bootstrap_brier_delta(y,p0,p1,months):
    # Calendar month block bootstrap, all 121 bairros kept together.
    rng=np.random.default_rng(619)
    u=sorted(set(months))
    gains=np.array([np.mean((p0[months==m]-y[months==m])**2-
                              (p1[months==m]-y[months==m])**2)
                    for m in u],dtype=float)
    draws=rng.integers(0,len(u),size=(2000,len(u)))
    return [round(float(v),6) for v in np.quantile(gains[draws].mean(axis=1),[.025,.975])]

def run(save=True):
    (X0,X1),y,meta,coverage=panel()
    if not np.array_equal(X0,X1[:,:X0.shape[1]]):
        raise ValueError("B1 lacks exact baseline feature prefix")
    train=(meta.year==2025).to_numpy()
    test=(meta.year==2026).to_numpy()
    assert train.sum()==9*121 and test.sum()==9*121
    assert meta.loc[train,"month"].max()=="2025-12"
    assert meta.loc[test,"month"].min()=="2026-01"
    assert meta.loc[test,"last_feature_month"].max()=="2026-08"
    pred0=rf_predict(X0,y,train,test)
    pred1=rf_predict(X1,y,train,test)
    tmonths=meta.loc[test,"month"].to_numpy()
    m0=metrics(y[test],pred0,tmonths)
    m1=metrics(y[test],pred1,tmonths)
    bymonth=[]
    for month in sorted(set(tmonths)):
        mask=tmonths==month
        bymonth.append({"month":month,"instances":int(mask.sum()),
           "positive_bairro_months":int(y[test][mask].sum()),
           "B0_brier":round(float(brier_score_loss(y[test][mask],pred0[mask])),6),
           "B1_brier":round(float(brier_score_loss(y[test][mask],pred1[mask])),6)})
    report={
      "schema":"R619_BELEM_STATUS_SPATIAL_CVP_OBSERVED_ABLATION_V1",
      "status":"RETROSPECTIVE_RESEARCH_2026_PREVIOUSLY_SEEN_NOT_BLIND",
      "data_source":"ONLY Status API sourcesId 202 CVLI & 204 CVP",
      "train_target_months":"2025-04..2025-12",
      "evaluation_target_months":"2026-01..2026-09",
      "first_2025_three_months_features_only":True,
      "not_all_2026_calendar_available":True,
      "CVLI_2026_official_independent_completeness_verified":False,
      "CVP_official_historical_completeness_verified":False,
      "CVP_zero_means_zero_observed_rows_not_zero_real_crime":True,
      "CVLI_city_source_2025_annual_total":int(coverage["cvli"][:12].sum()),
      "CVLI_city_source_2026_jan_sep_total":int(coverage["cvli"][12:].sum()),
      "CVP_source_2025_annual_total_geocoded":int(coverage["cvp"][:12].sum()),
      "CVP_source_2026_jan_sep_total_geocoded":int(coverage["cvp"][12:].sum()),
      "fix_reference_geojson_sha256":hashlib.sha256(GEO.read_bytes()).hexdigest(),
      "n_bairros":121,"n_train_bairro_months":int(train.sum()),
      "n_test_bairro_months":int(test.sum()),
      "B0_feature_names":list(FEATURES_BASE),
      "B1_added_feature_names":list(FEATURES_CVP),
      "model":"RandomForestClassifier",
      "same_parameters_B0_B1":{
         "n_estimators":ESTIMATORS,"max_depth":DEPTH,
         "min_samples_leaf":MIN_SAMPLES_LEAF,"random_state":SEED,
         "max_features":.75},
      "B0":m0,"B1":m1,
      "delta_PR_AUC_B1_minus_B0":round(m1["pr_auc_average_precision"]-m0["pr_auc_average_precision"],6),
      "delta_Brier_B1_minus_B0":round(m1["brier"]-m0["brier"],6),
      "delta_LogLoss_B1_minus_B0":round(m1["log_loss"]-m0["log_loss"],6),
      "monthly_descriptive_metrics":bymonth,
      "paired_month_bootstrap_Brier_gain_B1_over_B0_95pct":bootstrap_brier_delta(
          y[test],pred0,pred1,tmonths),
      "no_test_data_used_for_fit":True,
      "no_hyperparameter_search":True,
      "no_individual_predictions_or_area_rankings_exported":True,
      "no_MySQL_SSPDS_rows_used":True,
      "not_actionable_operational_model":True,
      "2027_holdout_untouched":True,
    }
    if save:
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    return report
if __name__=="__main__":
    r=run()
    print(json.dumps({key:r[key] for key in (
       "train_target_months","evaluation_target_months",
       "n_train_bairro_months","n_test_bairro_months","B0","B1",
       "delta_PR_AUC_B1_minus_B0","delta_Brier_B1_minus_B0",
       "delta_LogLoss_B1_minus_B0",
       "paired_month_bootstrap_Brier_gain_B1_over_B0_95pct")},ensure_ascii=False))
