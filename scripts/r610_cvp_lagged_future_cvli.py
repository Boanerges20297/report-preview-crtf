"""CRTF R6.10 — CVP daily local+neighbor predecessor of future CVLI.

Strict as-of independent disjoint forecast windows. 14,30,60 days are
lookback and horizon candidates (3x3 design), but predesignated PRIMARY
is lookback 30 -> horizon 30. Other combos sensitivity, NOT winners.

Official 2009–25 CVP xlsx daily AIS aggregation from R6.10; original
SSPDS verified CVLI JSON by bairro mapped through 121 IPLANFOR bairros
to ten historical AIS groups. NO fabricated within-AIS CVP locations.
4-5% CVP with unknown AIS excluded from local and neighbor features.

Arms:
M0: lag CVLI 14/30/60, city CVLI, seasonality, trend, area.
M1: + city CVP trailing lookback & preceding equal lookback.
M2: + local CVP trailing lookback & its previous equal window.
M3: + neighboring CVP same windows using real common border.
Placebo: M3 feature set shifted 60d BACK in time (all CVP parts).
No causal interpretation, no real regime ground truth, no deployment.
"""
from __future__ import annotations

from datetime import datetime,timedelta
from pathlib import Path
import json
import math
import sys
from hashlib import sha256

import numpy as np
import pandas as pd
from scipy.stats import poisson
from sklearn.linear_model import PoissonRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import mean_poisson_deviance,average_precision_score

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.crtf.cvp_historical_crosswalk import AIS_NOMES,load_crosswalk,norm

DAILY=ROOT/"data/runtime/research/r610_official_cvp_day_ais.json"
ORIGIN=ROOT/"data/raw/sspds_cvli_cvp_verificados.csv"
MONTH_CONTROL=ROOT/"data/runtime/research/r69_official_cvp_AIS_months.json"
OUT=ROOT/"data/runtime/research/r610_cvp_day_lagged_cvli_audit.json"
START=datetime(2023,1,1)
END=datetime(2026,1,1)
AIS=tuple(AIS_NOMES)
K=len(AIS)
LOOKBACKS=(14,30,60)
HORIZONS=(14,30,60)
PRIMARY=(30,30)
ALPHA=.3
TEMPORAL_PLACEBO_SHIFT=60
MODEL_NAMES=("cvli_only","municipal_cvp","local_cvp","neighbor_cvp","neighbor_cvp_older_placebo")


def data_matrices():
    assert DAILY.exists() and ORIGIN.exists()
    source=json.loads(DAILY.read_text(encoding="utf8"))
    assert source["schema"]=="crtf-r610-official-cvp-day-ais-aggregate-v1"
    assert source["checked_against_all_monthly_ais_rows"] is True
    annual={2023:29121,2024:25085,2025:19033}
    if {int(y):int(v) for y,v in source["year_totals"].items()}!=annual:
        raise ValueError("CVP official annual totals changed")
    if source["source_sha256"]!=json.loads(
       MONTH_CONTROL.read_text(encoding="utf8"))["source_sha256"]:
        raise ValueError("Official xlsx hash mismatch")
    cross=load_crosswalk(ROOT,strict=True)
    dates=pd.date_range(START,END-timedelta(days=1))
    indexed={day.strftime("%Y-%m-%d"):i for i,day in enumerate(dates)}
    cvp=np.zeros((len(dates),K),dtype=np.int32)
    not_placed=np.zeros(len(dates),dtype=np.int32)
    for row in source["daily_rows"]:
        i=indexed.get(row["day"])
        if i is None:raise ValueError("Outside 2023–25")
        code=row["ais"].replace("AIS ","")
        if code in AIS:
            cvp[i,AIS.index(code)]+=int(row["n"])
        else:
            not_placed[i]+=int(row["n"])
    if (cvp.sum(axis=1)+not_placed).sum()!=sum(annual.values()):
        raise ValueError("CVP conservation failed")
    observed=pd.read_csv(ORIGIN,
          usecols=["tipo","cidade","data","bairro","proveniencia"],
          low_memory=False)
    events=observed[
       observed.tipo.astype(str).str.upper().eq("CVLI")&
       observed.cidade.astype(str).str.upper().eq("FORTALEZA")&
       observed.proveniencia.eq("dados_status_json")&
       observed.data.astype(str).str[:4].isin(("2023","2024","2025"))
    ].copy()
    if len(events)!=738+834+743:
        raise ValueError(f"CVLI verified cohort changed: {len(events)}")
    events["day"]=pd.to_datetime(events.data,errors="raise").dt.strftime("%Y-%m-%d")
    events["group"]=events.bairro.map(lambda s:cross["map"].get(norm(s)))
    if events.group.isna().any():
        raise ValueError("Missing verified CVLI neighborhood in crosswalk")
    cvli=np.zeros_like(cvp)
    for (day,area),rows in events.groupby(["day","group"]):
        if day not in indexed:raise ValueError("CVLI outside range")
        cvli[indexed[day],AIS.index(area)]+=len(rows)
    w=np.zeros((K,K),dtype=np.float64)
    for i,ais in enumerate(AIS):
        for neighbor in cross["neighbors"][ais]:
            w[i,AIS.index(neighbor)]=1.
    if np.count_nonzero(w)//2!=18 or not np.array_equal(w,w.T):
        raise ValueError("Unexpected neighborhood geometry")
    if (w.sum(axis=1)==0).any() or np.diag(w).any():
        raise ValueError("No unsupported self/isolated AIS allowed")
    w/=w.sum(axis=1,keepdims=True)
    integrity={
        "official_cvp_annual":{str(y):int(cvp[dates.year==y].sum()+
            not_placed[dates.year==y].sum()) for y in annual},
        "cvli_verified_annual":{str(y):int(cvli[dates.year==y].sum()) for y in annual},
        "cvp_unassigned_annual":{str(y):int(not_placed[dates.year==y].sum()) for y in annual},
        "city_full_days":len(dates),"ais_count":K,
        "official_bairros_mapped":cross["matching_count"],
        "real_geographic_undirected_edges":18,
        "source_cvli_sha256":sha256(ORIGIN.read_bytes()).hexdigest(),
        "source_cvp_xlsx_sha256":source["source_sha256"],
    }
    return cvli,cvp,w,integrity


def window_rate(cumulative,t,window,*,shift=0):
    end=t-shift
    beg=end-window
    if beg<0:raise ValueError("Insufficient prior dates")
    return (cumulative[end]-cumulative[beg])*(30./window)


def cutoffs(horizon):
    """Disjoint targets by calendar year, no crossing year-end."""
    if horizon not in HORIZONS:raise ValueError("Unknown horizon")
    out=[]
    for year,base in ((2023,datetime(2023,7,1)),
                      (2024,datetime(2024,1,1)),
                      (2025,datetime(2025,1,1))):
        end=datetime(year+1,1,1)
        start=base
        while start+timedelta(days=horizon)<=end:
            day=(start-START).days
            if day<180:raise AssertionError("Cannot compute 60-day older placebo")
            out.append((day,year))
            start+=timedelta(days=horizon)
    return out


def design(cvli,cvp,w,*,lookback=30,horizon=30,cvp_shift=0):
    """M0/M1/M2/M3 predictor columns at each strictly historical cutoff.

    For cvp_shift=60 all CVP features are older with unchanged outcomes
    and unchanged CVLI-only features, a temporal lead-time control.
    """
    if (lookback not in LOOKBACKS or horizon not in HORIZONS or
        cvli.shape!=cvp.shape or cvli.shape[1]!=K or w.shape!=(K,K) or
        cvp_shift not in (0,TEMPORAL_PLACEBO_SHIFT)):
        raise ValueError("Invalid design requirements")
    cp0=np.vstack([np.zeros((1,K)),np.cumsum(cvli,axis=0)])
    cp1=np.vstack([np.zeros((1,K)),np.cumsum(cvp,axis=0)])
    matrix={name:[] for name in MODEL_NAMES[:4]}
    labels=[]
    targets=[]
    meta=[]
    for day,year in cutoffs(horizon):
        if day+horizon>len(cvli):raise ValueError("Future beyond verified source")
        past14=window_rate(cp0,day,14)
        past30=window_rate(cp0,day,30)
        past60=window_rate(cp0,day,60)
        recent=window_rate(cp1,day,lookback,shift=cvp_shift)
        previous=window_rate(cp1,day,lookback,shift=cvp_shift+lookback)
        local_growth=np.log((recent+1)/(previous+1))
        neighbor_recent=w@recent
        neighbor_previous=w@previous
        neighbor_growth=np.log((neighbor_recent+1)/(neighbor_previous+1))
        city_now=float(recent.sum())
        city_prev=float(previous.sum())
        cyc=2*np.pi*(START+timedelta(days=day)).timetuple().tm_yday/365.25
        ywindow=cvli[day:day+horizon].sum(axis=0)
        for k in range(K):
            m0=np.r_[np.eye(K)[k],
               math.sin(cyc),math.cos(cyc),day/365.25,
               np.log1p(past14[k]),np.log1p(past30[k]),
               np.log1p(past60[k]),np.log1p(past30.sum())]
            m1=np.r_[m0,np.log1p(city_now),np.log((city_now+1)/(city_prev+1))]
            m2=np.r_[m1,np.log1p(recent[k]),local_growth[k],
                      np.log((recent[k]+.5)/(city_now+K*.5))]
            m3=np.r_[m2,np.log1p(neighbor_recent[k]),neighbor_growth[k],
                      np.log((neighbor_recent[k]+.5)/(city_now+K*.5))]
            for model,row in zip(MODEL_NAMES[:4],(m0,m1,m2,m3)):
                matrix[model].append(row)
            observed=int(ywindow[k])
            expected=past60[k]*horizon/30.
            cutoff=max(2,int(np.ceil(1.5*expected+1.)))
            targets.append(observed)
            labels.append(int(observed>=cutoff))
            meta.append({"year":year,"cutoff_day":day,"k":k,"threshold":cutoff})
    X={key:np.asarray(rows,dtype=float) for key,rows in matrix.items()}
    if not all(np.isfinite(v).all() for v in X.values()):
        raise ValueError("Non-finite model features")
    return X,np.asarray(targets,dtype=int),pd.DataFrame(meta),np.asarray(labels,dtype=int)


def fit_predict(x,y,training,test):
    scaler=StandardScaler().fit(x[training])
    fit=PoissonRegressor(alpha=ALPHA,max_iter=1500,tol=1e-7).fit(
        scaler.transform(x[training]),y[training])
    return np.maximum(fit.predict(scaler.transform(x[test])),1e-7)


def loss(y,lam):
    target=np.asarray(y,dtype=float)
    p=np.asarray(lam,dtype=float)
    term=np.where(target>0,target*np.log(np.maximum(target,1e-12)/p),0.)
    return 2*(term-(target-p))


def evaluate(x,y,meta,labels,year):
    train=(meta.year<year).to_numpy()
    test=(meta.year==year).to_numpy()
    if not train.any() or not test.any():
        raise ValueError("Empty chronological split")
    if meta.loc[train,"cutoff_day"].max()>=meta.loc[test,"cutoff_day"].min():
        raise ValueError("Training future-leakage")
    predictions={}
    scores={}
    for name,features in x.items():
        pred=fit_predict(features,y,train,test)
        predictions[name]=pred
        scores[name]={
            "poisson_deviance":round(float(mean_poisson_deviance(y[test],pred)),6),
            "mae_count":round(float(np.abs(y[test]-pred).mean()),6),
            "ap_future_growth_proxy":round(float(average_precision_score(
                labels[test],poisson.sf(meta.loc[test,"threshold"].to_numpy()-1,pred))),6)
                    if labels[test].any() else None,
        }
    gains={name:round(float((loss(y[test],predictions["cvli_only"])-
                             loss(y[test],pred)).mean()),6)
           for name,pred in predictions.items() if name!="cvli_only"}
    gains["neighbor_over_local"]=round(float((
            loss(y[test],predictions["local_cvp"])-
            loss(y[test],predictions["neighbor_cvp"])).mean()),6)
    return {
        "train_last_calendar_year":year-1,"test_calendar_year":year,
        "training_area_windows":int(train.sum()),"test_area_windows":int(test.sum()),
        "test_cvli_count":int(y[test].sum()),
        "future_growth_proxy_positives":int(labels[test].sum()),
        "scores":scores,"deviance_gain_vs_cvli_only":gains,
    }


def time_placebo(cvli,cvp,w,*,year=2025,lookback=30,horizon=30):
    current,y,meta,labels=design(cvli,cvp,w,lookback=lookback,horizon=horizon)
    old,yo,oldmeta,oldlabels=design(cvli,cvp,w,lookback=lookback,horizon=horizon,
                                    cvp_shift=TEMPORAL_PLACEBO_SHIFT)
    if not np.array_equal(y,yo) or not np.array_equal(labels,oldlabels):
        raise ValueError("Temporal placebo unexpectedly changes target")
    for arm in ("cvli_only",):
        if not np.array_equal(current[arm],old[arm]):
            raise ValueError("Temporal placebo changed CVLI baseline")
    test=(meta.year==year).to_numpy()
    train=(meta.year<year).to_numpy()
    p0=fit_predict(current["cvli_only"],y,train,test)
    pnew=fit_predict(current["neighbor_cvp"],y,train,test)
    pold=fit_predict(old["neighbor_cvp"],y,train,test)
    return {
      "test_year":year,
      "shift_days_into_prior_history":TEMPORAL_PLACEBO_SHIFT,
      "current_full_model_deviance":round(float(mean_poisson_deviance(y[test],pnew)),6),
      "old_cvp_full_model_deviance":round(float(mean_poisson_deviance(y[test],pold)),6),
      "cvli_only_deviance":round(float(mean_poisson_deviance(y[test],p0)),6),
      "recent_signal_outperforms_older_cvp":bool(
         mean_poisson_deviance(y[test],pnew)<mean_poisson_deviance(y[test],pold)),
      "not_causal_placebo":"Old CVP can itself have predictive content; this is lead time specificity sensitivity only.",
    }


def run(*,save=True):
    cvli,cvp,w,integrity=data_matrices()
    results={}
    for h in HORIZONS:
        for l in LOOKBACKS:
            X,y,meta,labels=design(cvli,cvp,w,lookback=l,horizon=h)
            entry={
                "lookback_days":l,"forecast_days":h,
                "2024":evaluate(X,y,meta,labels,2024),
                "2025":evaluate(X,y,meta,labels,2025),
            }
            results[f"lookback{l}_forecast{h}"]=entry
    primary=results["lookback30_forecast30"]
    output={
      "schema":"crtf-r610-daily-cvp-prior-and-future-cvli-14-30-60-v1",
      "status":"EXPLORATORY_CHRONOLOGICAL_RETROSPECTIVE_NOT_REAL_REGIME",
      "integrity":integrity,
      "protocol":{
        "primary_predeclared":"lookback30_forecast30",
        "sensitivities":[f"lookback{l}_forecast{h}" for h in HORIZONS for l in LOOKBACKS
                          if (l,h)!=(30,30)],
        "cvp_source":"SSPDS original xlsx day+AIS count, 2023-2025 only",
        "cvli_source":"SSPDS individually provenanced CVLI with 121 official bairros",
        "geo":"10 reconciled AIS, 18 genuine border adjacencies, no fake neighborhood assignments",
        "cvp_missing_ais_not_imputed":True,
        "forecast_cutoffs":"2023 from Jul1, 2024/2025 Jan1; nonoverlapping horizon windows within each calendar year",
        "earliest_lookback_days":180,
        "alpha_poisson":ALPHA,
        "baseline":"fixed M0 CVLI lags 14,30,60 + total city past + season + spatial intercept + trend",
        "models":["cvli_only","municipal_cvp","local_cvp","neighbor_cvp"],
        "controls":"always chronological, no target-month/future CVP; additional old CVP 60d lag placebo",
        "primary_metric":"out-of-time mean Poisson deviance of future CVLI count",
        "secondary_metric":"AP of heuristic future CVLI growth, NOT independently labeled regime",
        "training_and_testing_years":["2023 train->2024 eval","2023+2024 train->2025 eval"],
        "2024_2025_previous_exploration":True,
        "2026_and_2027_unread":True,
        "no_per_area_export":True
      },
      "primary_30_30":primary,
      "all_lookback_horizon_combinations":results,
      "temporal_specificity_placebo_30_30":{
         "2024":time_placebo(cvli,cvp,w,year=2024),
         "2025":time_placebo(cvli,cvp,w,year=2025),
      },
      "limitations":[
         "Monthly or daily area robbery data grouped only to AIS, not actual neighborhood points.",
         "2024/2025 were inspected in preceding R6.1-R6.9, therefore no blind independence.",
         "Crosswalk to fixed AIS by 2025 publication may require archival documentation for 2023 membership changes.",
         "Missing AIS 4-5% official CVP events excluded from local and neighbor features; recording completeness not invariant.",
         "Nine horizon-lookback tests are a sensitivity grid; no post hoc selection of highest-performing pair.",
         "Growth proxy is based on prior CVLI count threshold, not actual independently authenticated regime ruptures.",
         "No causality or contagious-vicinity inference. No future 2026 or 2027 holdout accessed.",
         "No operational risk probability, area ranking, policing decision, production integration or publishing."
      ],
      "deployment_allowed":False
    }
    if save:
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(output,ensure_ascii=False,indent=2),encoding="utf8")
    return output


if __name__=="__main__":
    v=run()
    brief={
       "integrity":v["integrity"],
       "primary_30_30":v["primary_30_30"],
       "temporal_placebo":v["temporal_specificity_placebo_30_30"],
       "sensitivity_gain_by_horizon":{
           case:{
             "year2024_gain_neighbor_over_cvli":
                row["2024"]["deviance_gain_vs_cvli_only"]["neighbor_cvp"],
             "year2025_gain_neighbor_over_cvli":
                row["2025"]["deviance_gain_vs_cvli_only"]["neighbor_cvp"],
             "year2025_gain_neighbor_after_local":
                row["2025"]["deviance_gain_vs_cvli_only"]["neighbor_over_local"],
           } for case,row in v["all_lookback_horizon_combinations"].items()
       }
    }
    print(json.dumps(brief,ensure_ascii=False))
