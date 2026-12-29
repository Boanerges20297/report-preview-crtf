"""CRTF R6.16 — Belém-style binary next-month CVLI pilot.

ONLY admissible nonlethal external covariate = complete official
citywide SSPDS CVP monthly occurrence totals (2023-2025).
No nonlethal source mirror category/bairro imputation. One identical
regularized RandomForestClassifier comparing:
 B0 own-city CVLI history plus season/calendar
 B1 B0 + prior FULL calendar-month municipal CVP and 3-month momentum.

Outcome at month t+1 uses *verified CVLI victim* counts from SSPDS
JSON. All 121 official bairros are retained, including genuine
zero-VICTIM months, since each year's city victim total reconciles.
This does not establish absence of ALL homicide occurrence units.

Year-of-outcome 2024: fit outcome<=2023; test Jan-Dec2024.
Year-of-outcome 2025: fit outcome<=2024; test Jan-Dec2025.
Never train on outcomes from test months; all features historical.
Those years already explored in CRTF: RETROSPECTIVE NONBLIND.
No 2026/2027 access, no geographic ranking or alert export.
"""
from __future__ import annotations
from pathlib import Path
import json, sys, hashlib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.metrics import brier_score_loss, log_loss
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.crtf.cvp_historical_crosswalk import norm
from scripts.r616_belem_crime_type_gate import official_monthly_cvp

SRC=ROOT/"data/raw/sspds_cvli_cvp_verificados.csv"
GEO=ROOT/"data/geography/fortaleza_bairros_oficiais.geojson"
GATE=ROOT/"data/runtime/research/r616_belem_crime_category_provenance_gate.json"
OUT=ROOT/"data/runtime/research/r616_belem_city_cvp_rf_retrospective.json"
PERIODS=pd.period_range("2023-01","2025-12",freq="M")
N_ESTIMATORS=250
MAX_DEPTH=6
MIN_LEAF=30
RF_SEED=616
BS_REPETITIONS=1500
ARMS=("B0_cvli_only","B1_plus_official_municipal_cvp")

def source_data():
    gate=json.loads(GATE.read_text(encoding="utf8"))
    if gate.get("schema")!="CRTF_R616_BELEM_NATURE_CATEGORY_COMPLETENESS_v1":
        raise ValueError("Missing R6.16 source quality audit")
    if gate["B1_neighborhood_nonlethal_model_authorized"]:
        raise ValueError("Expected citywide-only pilot, not bairro-level source")
    if not gate["city_official_cvp_eligible_as_citywide_external_signal"]:
        raise ValueError("Municipal CVP source not eligible")
    geometry=json.loads(GEO.read_text(encoding="utf8"))["features"]
    mapping={norm(x["properties"]["Nome"]):x["properties"]["Nome"] for x in geometry}
    if len(mapping)!=121:raise ValueError("Expected 121 reference neighborhoods")
    v=pd.read_csv(SRC,low_memory=False,
           usecols=["tipo","cidade","data","bairro","proveniencia"])
    selected=v.loc[
      v.cidade.fillna("").astype(str).str.upper().eq("FORTALEZA")&
      v.tipo.fillna("").astype(str).str.upper().eq("CVLI")&
      v.proveniencia.eq("dados_status_json")&
      v.data.fillna("").astype(str).str[:4].isin(("2023","2024","2025"))
    ].copy()
    selected["p"]=pd.to_datetime(selected.data,errors="raise").dt.to_period("M")
    selected["b"]=selected.bairro.map(norm)
    if selected.b.isna().any() or (~selected.b.isin(mapping)).any():
        raise ValueError("Cannot place every verified CVLI victim in reference bairro")
    counts={str(y):int((selected.p.dt.year==y).sum()) for y in (2023,2024,2025)}
    if counts!={"2023":738,"2024":834,"2025":743}:
        raise ValueError(f"Citywide victim denominator incomplete: {counts}")
    counts_pivot=pd.crosstab(selected.p,selected.b)
    cvli=counts_pivot.reindex(
        index=PERIODS,columns=sorted(mapping),fill_value=0).to_numpy(dtype=int)
    if [int(cvli[PERIODS.year==y].sum()) for y in (2023,2024,2025)]!=[738,834,743]:
        raise ValueError("Victim totals lost or duplicated")
    monthly=official_monthly_cvp()
    cvp=np.array([monthly[str(p)] for p in PERIODS],dtype=float)
    if (cvp<=0).any():raise ValueError("Missing official monthly CVP citywide totals")
    return cvli,cvp,{"bairros":len(mapping),"city_cvli_by_year":counts,
            "city_cvp_by_year":{str(y):int(cvp[PERIODS.year==y].sum()) for y in (2023,2024,2025)},
            "municipal_CVP_coverage":"Official aggregated monthly, no bairro attribution",
            "source_sha256":hashlib.sha256(SRC.read_bytes()).hexdigest()}

def make_panel(cvli,cvp):
    """Features at month t; target y(t+1). No future source."""
    if cvli.shape!=(len(PERIODS),121) or cvp.shape!=(len(PERIODS),):
        raise ValueError("Unexpected time or location extent")
    features0=[];features1=[];outcomes=[];met=[]
    for t in range(2,len(PERIODS)-1):
        future=PERIODS[t+1]
        # inclusive past t: the previous complete month when forecasting t+1
        lag3=cvli[t-2:t+1].sum(axis=0)
        city_recent=cvli[t,:].sum()
        city_3=cvli[t-2:t+1].sum()
        last_cvp=cvp[t]
        cvp_3=float(cvp[t-2:t+1].mean())
        target_month=future.month
        shared=[
           np.sin(2*np.pi*target_month/12),
           np.cos(2*np.pi*target_month/12),
           t/12.,
           np.log1p(float(city_recent)),
           np.log1p(float(city_3)),
        ]
        for k in range(cvli.shape[1]):
            x0=np.array([*shared,
                np.log1p(float(cvli[t,k])),
                np.log1p(float(lag3[k])),
                # number months with at least one victim in historical 3 months
                int((cvli[t-2:t+1,k]>0).sum())],dtype=float)
            x1=np.r_[x0,
                np.log1p(last_cvp),
                np.log1p(cvp_3),
                np.log((last_cvp+1.)/(cvp_3+1.))]
            features0.append(x0)
            features1.append(x1)
            outcomes.append(int(cvli[t+1,k]>0))
            met.append((future.year,str(future),t,k))
    return {
      ARMS[0]:np.asarray(features0,dtype=float),
      ARMS[1]:np.asarray(features1,dtype=float),
    },np.asarray(outcomes,dtype=int),pd.DataFrame(met,columns=[
      "year","month","feature_last_index","b_idx"])

def forest(features,y,train,test):
    if not (np.all(np.isfinite(features)) and
            set(np.unique(y[train]))=={0,1}):
        raise ValueError("Insufficient nonempty training classes or invalid predictors")
    f=RandomForestClassifier(
        n_estimators=N_ESTIMATORS,max_depth=MAX_DEPTH,
        min_samples_leaf=MIN_LEAF,max_features=.75,
        random_state=RF_SEED,n_jobs=1)
    f.fit(features[train],y[train])
    return np.clip(f.predict_proba(features[test])[:,1],1e-6,1-1e-6)

def metrics(y,p):
    return {
      "positives":int(y.sum()),"n":len(y),
      "prevalence":round(float(y.mean()),6),
      "pr_auc_average_precision":round(float(average_precision_score(y,p)),6),
      "pr_auc_null_constant_prevalence":round(float(y.mean()),6),
      "roc_auc":round(float(roc_auc_score(y,p)),6) if len(np.unique(y))==2 else None,
      "brier":round(float(brier_score_loss(y,p)),6),
      "logloss":round(float(log_loss(y,p,labels=[0,1])),6),
    }

def paired_month_bootstrap(y,month,p0,p1,year):
    """Descriptive paired 3-month moving block, no model refitting."""
    rng=np.random.default_rng(61600+year)
    order=sorted(set(month))
    if len(order)!=12:raise ValueError("Need full year of heldout months")
    # Difference per BRIER loss, positive means B1 improves.
    loss=(p0-y)**2-(p1-y)**2
    sample=np.asarray([float(loss[month==m].mean()) for m in order])
    vals=[]
    for _ in range(BS_REPETITIONS):
        starts=rng.integers(0,12,size=4)
        indices=np.concatenate([np.arange(s,s+3)%12 for s in starts])
        vals.append(float(sample[indices].mean()))
    return {
        "mean_brier_gain_B1_over_B0":round(float(loss.mean()),6),
        "descriptive_paired_block95_interval":list(
            np.round(np.quantile(vals,[.025,.975]),6)),
        "unit":"12 calendar-month blocks with all 121 bairros kept together",
        "bootstrap_refits_model":False,
    }

def evaluate_year(x,y,meta,year):
    train=(meta.year<year).to_numpy()
    test=(meta.year==year).to_numpy()
    if not train.any() or not test.any():raise ValueError("Empty temporal train/test")
    if meta.loc[train,"month"].max()>=meta.loc[test,"month"].min():
        raise ValueError("Chronological leakage")
    p0=forest(x[ARMS[0]],y,train,test)
    p1=forest(x[ARMS[1]],y,train,test)
    m0=metrics(y[test],p0)
    m1=metrics(y[test],p1)
    return {
       "year":year,"training_last_outcome_year":year-1,
       "train_bairro_months":int(train.sum()),
       "test_bairro_months":int(test.sum()),
       "B0":m0,"B1":m1,
       "delta_PR_AUC_B1_minus_B0":round(
            m1["pr_auc_average_precision"]-m0["pr_auc_average_precision"],6),
       "delta_Brier_B1_minus_B0":round(m1["brier"]-m0["brier"],6),
       "delta_logloss_B1_minus_B0":round(m1["logloss"]-m0["logloss"],6),
       "paired_Brier_uncertainty":paired_month_bootstrap(
           y[test],meta.loc[test,"month"].to_numpy(),p0,p1,year),
    }

def run(save=True):
    cvli,cvp,integrity=source_data()
    X,y,meta=make_panel(cvli,cvp)
    results={str(yr):evaluate_year(X,y,meta,yr) for yr in (2024,2025)}
    record={
      "schema":"crtf-r616-belem-bairro-month-official-CVP-city-v1",
      "status":"RETROSPECTIVE_ALREADY_INSPECTED_YEARS_NOT_BLIND",
      "integrity":integrity,
      "protocol":{
        "unit":"121 fixed official reference bairros × calendar month",
        "positive_target":"at least one VERIFIED CVLI VICTIM in next month",
        "features_end":"last fully observed calendar month; current/target month never included",
        "target_end_years":[2024,2025],
        "train_design":"all earlier target-outcome year rows only",
        "B0":"CVLI own bairro and city lag1/3 months, season and trend",
        "B1":"same RF + official MUNICIPAL CVP last-month, mean 3month, growth",
        "nonlethal_bairro_source_used":False,
        "municipal_CVP_features_identical_to_all_bairros_of_same_month":True,
        "RF_seed":RF_SEED,"n_estimators":N_ESTIMATORS,
        "max_depth":MAX_DEPTH,"min_samples_leaf":MIN_LEAF,
        "no_gridsearch_or_auto_model_selection":True,
        "comparison":"PR-AUC with prevalence, Brier, logloss, year-conditional chronological holdout",
        "spatial_quality":"Verified city CVLI victim counts all mapped to 121 neighborhoods",
        "year_2024_2025_previously_explored":True,
      },
      "year_results":results,
      "no_area_rankings_or_predictions_exported":True,
      "no_CVP_ais_to_bairro_distribution":True,
      "no_model_pick_or_retrain_from_heldout":True,
      "no_2026_or_2027_data_read":True,
      "deployment_allowed":False,
    }
    if save:
      OUT.parent.mkdir(parents=True,exist_ok=True)
      OUT.write_text(json.dumps(record,indent=2,ensure_ascii=False),encoding="utf8")
    return record

if __name__=="__main__":
    doc=run()
    print(json.dumps({
      "integrity":doc["integrity"],
      "year_results":doc["year_results"],
    },ensure_ascii=False))
