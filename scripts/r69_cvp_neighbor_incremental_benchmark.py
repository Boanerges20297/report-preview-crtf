"""CRTF R6.9: official CVP local-vs-neighbor incremental forecasting, research ONLY.

Predict heldout NEXT MONTH CVLI category count, not regime causality.
Source CVP: verified official 2009-2025 occurrence xlsx (xlsx summary
extracted by scripts/sspds/r69_cvp_ais_monthly_aggregate.py) at AIS level.
Source CVLI: provenanced individual SSPDS JSON 2023-25, grouped by
121 IPLANFOR neighborhoods into ten historically reconciled groups.

Fixed predictor families BEFORE looking at evaluation:
  M0 historical CVLI + fixed month / category effects,
  M1 + municipal recent CVP,
  M2 + local recent CVP momentum,
  M3 + neighbor CVP momentum (true polygon adjacency).
Shuffled-neighbor PLACEBO compares M3 to M2 without choosing best
spatial arrangement. No individualized targeting, maps or ranks exported.

Development cutoffs 2023-07..2023-12 for 2024,
2023-07..2024-12 for 2025. No 2026 or 2027.
2024 and 2025 already used elsewhere: this is exploratory, NOT blind.
"""
from __future__ import annotations
import json,math
from collections import Counter
from datetime import datetime
from hashlib import sha256
from pathlib import Path
import sys
import numpy as np
import pandas as pd
from scipy.stats import poisson
from sklearn.linear_model import PoissonRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import mean_poisson_deviance,mean_absolute_error,average_precision_score

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.crtf.cvp_historical_crosswalk import AIS_NOMES,load_crosswalk,norm

CVP_AUDIT=ROOT/"data/runtime/research/r69_official_cvp_AIS_months.json"
STAGING=ROOT/"data/raw/sspds_cvli_cvp_verificados.csv"
OUT=ROOT/"data/runtime/research/r69_cvp_local_neighbor_incremental_audit.json"
LEVELS=("M0_cvli_history","M1_city_cvp","M2_local_cvp","M3_neighbors_cvp")
AIS=tuple(AIS_NOMES)
MONTHS=pd.period_range("2023-01","2025-12",freq="M")
ALPHA=.1
MIN_HISTORY=6
BOOTSTRAPS=1000
BLOCK_MONTHS=3


def matrix_from_sources():
    x=load_crosswalk(ROOT,strict=True)
    if x["matching_count"]!=121 or x["isolated_ais"]:
        raise ValueError("Geometry or AIS adjacency missing")
    src=json.loads(CVP_AUDIT.read_text(encoding="utf8"))
    if src["schema"]!="CRTF_R69_OFFICIAL_CVP_AIS_MONTHLY_AUDIT":
        raise ValueError("Provenance of official CVP aggregates missing")
    expected={"2023":29121,"2024":25085,"2025":19033}
    if {y:src["year_totals"].get(y) for y in expected}!=expected:
        raise ValueError("Official annual CVP reconciliation failed")
    cvp=np.zeros((len(MONTHS),len(AIS)),dtype=int)
    unknown=Counter()
    for row in src["monthly_ais_rows"]:
        m=pd.Period(row["month"],freq="M")
        if m not in MONTHS:continue
        a=row["ais"].replace("AIS ","")
        if a not in AIS:
            unknown[str(m)]+=int(row["cvp"])
        else:
            cvp[MONTHS.get_loc(m),AIS.index(a)]=int(row["cvp"])
    for year,total in expected.items():
        s=sum(cvp[i].sum()+unknown[str(m)] for i,m in enumerate(MONTHS)
              if str(m).startswith(year))
        if s!=total:
            raise ValueError(f"Lost/duplicated CVP in {year}: {s}!={total}")
    if (cvp==0).any():
        raise ValueError("Missing officially published AIS-month data")
    events=pd.read_csv(STAGING,
         usecols=["tipo","cidade","data","bairro","proveniencia"],low_memory=False)
    selected=events[
         events.tipo.astype(str).str.upper().eq("CVLI")
         &events.cidade.astype(str).str.upper().eq("FORTALEZA")
         &events.data.astype(str).str[:4].isin(("2023","2024","2025"))
         &events.proveniencia.eq("dados_status_json")].copy()
    selected["month"]=pd.to_datetime(selected.data,errors="raise").dt.to_period("M")
    codes=selected.bairro.map(lambda s:x["map"].get(norm(s)))
    if codes.isna().any():
        raise ValueError(f"{int(codes.isna().sum())} verified CVLI cannot be crosswalked, do not fabricate")
    selected["ais"]=codes
    out=np.zeros_like(cvp)
    for (m,a),group in selected.groupby(["month","ais"]):
        out[MONTHS.get_loc(m),AIS.index(a)]=len(group)
    years={"2023":738,"2024":834,"2025":743}
    counts={year:int(sum(out[i].sum() for i,m in enumerate(MONTHS)
                           if str(m).startswith(year))) for year in years}
    if counts!=years:
        raise ValueError(f"Verified CVLI cohort mismatch {counts} != {years}")
    w=np.zeros((len(AIS),len(AIS)),dtype=float)
    for i,key in enumerate(AIS):
        for neighbor in x["neighbors"][key]:
            w[i,AIS.index(neighbor)]=1.
    assert np.all(np.diag(w)==0)
    assert np.array_equal(w,w.T)
    if (w.sum(axis=1)==0).any():
        raise ValueError("Empty graph neighbor list")
    w/=w.sum(axis=1,keepdims=True)
    return out,cvp,w,{
        "verified_cvli_by_year":counts,
        "official_cvp_by_year":expected,
        "unlocated_official_cvp_by_year":{
            year:sum(int(n) for month,n in unknown.items()
                     if month[:4]==year) for year in years},
        "non_geo_fraction_cvp_by_year":{
            year:round(sum(int(n) for month,n in unknown.items()
                     if month[:4]==year)/expected[year],4) for year in years},
        "official_ais_monthly_units":len(AIS),
        "stable_geometry_bairros":121,
        "undirected_neighbor_edges":int(np.count_nonzero(w)/2),
        "2025_pdf_identity_verified":{
           "xlsx_AIS08_vs_2025_PDF_AIS1_Jan":int(cvp[MONTHS.get_loc("2025-01"),AIS.index("08")]),
           "xlsx_AIS16_vs_2025_PDF_AIS3_Jan":int(cvp[MONTHS.get_loc("2025-01"),AIS.index("16")]),
           "xlsx_AIS05_vs_2025_PDF_AIS4_Jan":int(cvp[MONTHS.get_loc("2025-01"),AIS.index("05")]),
           "xlsx_AIS08_vs_2024_PDF_AIS1_Jan":int(cvp[MONTHS.get_loc("2024-01"),AIS.index("08")]),
        },
    }


def build_design(cvli,cvp,w):
    """Y target at month t, features only from months <t."""
    T,K=cvli.shape
    if (cvp.shape!=(T,K) or w.shape!=(K,K) or T!=len(MONTHS)):
        raise ValueError("Historical data shapes inconsistent")
    full=[];y=[];meta=[];cutoffs=[];labels=[]
    for t in range(MIN_HISTORY,T):
        recent=cvp[t-3:t]
        older=cvp[t-6:t-3]
        new=np.maximum(recent.mean(axis=0),0.)
        old=np.maximum(older.mean(axis=0),0.)
        neigh_new=w@new
        neigh_old=w@old
        city_recent=float(recent.sum())/3.
        city_old=float(older.sum())/3.
        for k in range(K):
            own_hist=cvli[t-3:t,k]
            baseline=float(own_hist.mean())
            threshold=max(2,int(np.ceil(1.5*baseline+1.)))
            city=np.log1p(float(cvli[t-3:t,:].sum()))
            shared=np.array([
                *np.eye(K)[k],
                np.sin(2*np.pi*MONTHS[t].month/12),
                np.cos(2*np.pi*MONTHS[t].month/12),
                t/12.,
                np.log1p(cvli[t-1,k]),np.log1p(own_hist.sum()),
                city
            ],dtype=float)
            citycvp=np.array([
                np.log1p(city_recent),
                np.log1p(city_recent+.5)-np.log1p(city_old+.5)
            ])
            local=np.array([
                np.log1p(new[k]),
                np.log((new[k]+1.)/(old[k]+1.)),
                np.log((new[k]+.5)/(city_recent+K*.5))
            ])
            neighbors=np.array([
                np.log1p(neigh_new[k]),
                np.log((neigh_new[k]+1.)/(neigh_old[k]+1.)),
                np.log((neigh_new[k]+.5)/(city_recent+K*.5))
            ])
            full.append((shared,citycvp,local,neighbors))
            y.append(int(cvli[t,k]))
            meta.append({"year":MONTHS[t].year,"month":str(MONTHS[t]),"k":k})
            cutoffs.append(threshold)
            labels.append(int(cvli[t,k]>=threshold))
    width=[len(full[0][0]),len(full[0][1]),len(full[0][2]),len(full[0][3])]
    X={
      LEVELS[0]:np.stack([row[0] for row in full]),
      LEVELS[1]:np.stack([np.r_[row[0],row[1]] for row in full]),
      LEVELS[2]:np.stack([np.r_[row[0],row[1],row[2]] for row in full]),
      LEVELS[3]:np.stack([np.r_[row[0],row[1],row[2],row[3]] for row in full]),
    }
    return X,np.asarray(y),pd.DataFrame(meta),np.asarray(cutoffs),np.asarray(labels)


def single_fit(x,y,train,test):
    sc=StandardScaler().fit(x[train])
    model=PoissonRegressor(alpha=ALPHA,max_iter=1500,tol=1e-7).fit(
        sc.transform(x[train]),y[train])
    z=np.clip(model.predict(sc.transform(x[test])),.00001,1e5)
    return z


def eval_holdout(X,y,meta,threshold,labels,*,train_end_year,test_year):
    train=(meta.year<=train_end_year).to_numpy()
    test=(meta.year==test_year).to_numpy()
    if not train.any() or not test.any() or meta[train].month.max()>=meta[test].month.min():
        raise ValueError("Past-only walkforward violated")
    vals={}
    pred={}
    for name in LEVELS:
        z=single_fit(X[name],y,train,test)
        pred[name]=z
        proxy=poisson.sf(threshold[test]-1,z)
        vals[name]={
            "mean_poisson_deviance":round(float(mean_poisson_deviance(y[test],z)),6),
            "mean_absolute_error":round(float(mean_absolute_error(y[test],z)),6),
            "poisson_nll_per_area_month":round(float(-np.mean(poisson.logpmf(y[test],z))),6),
            "growth_proxy_ap":round(float(average_precision_score(labels[test],proxy)),6)
              if labels[test].any() else None,
        }
    # Time-paired losses: no observations from test affect trained model.
    months=np.asarray(meta[test].month)
    results={}
    for label in LEVELS[1:]:
        # positive improvement means CVP arm improves proper deviance.
        baseline=(y[test]*np.log(np.maximum(y[test],1e-12)/
                  np.maximum(pred[LEVELS[0]],1e-12))
                 -(y[test]-pred[LEVELS[0]]))*2.
        challenger=(y[test]*np.log(np.maximum(y[test],1e-12)/
                    np.maximum(pred[label],1e-12))
                   -(y[test]-pred[label]))*2.
        delta=baseline-challenger
        distinct=sorted(set(months))
        bymonth=np.array([float(delta[months==m].mean()) for m in distinct])
        rng=np.random.default_rng(690123+LEVELS.index(label)+test_year)
        boots=[]
        for _ in range(BOOTSTRAPS):
            starts=rng.integers(0,len(distinct),size=int(np.ceil(len(distinct)/BLOCK_MONTHS)))
            idx=np.concatenate([np.arange(x,x+BLOCK_MONTHS)%len(distinct) for x in starts])[:len(distinct)]
            boots.append(float(bymonth[idx].mean()))
        results[label]={
            "poisson_deviance_reduction_vs_cvli_only":round(float(delta.mean()),6),
            "exploratory_paired_block95pct":list(np.round(np.quantile(boots,[.025,.975]),6)),
        }
    return {
       "train_last_year":train_end_year,
       "evaluated_year":test_year,
       "train_area_months":int(train.sum()),
       "test_area_months":int(test.sum()),
       "test_city_cvli":int(y[test].sum()),
       "growth_proxy_positive_area_months":int(labels[test].sum()),
       "scores":vals,
       "paired_gain_vs_cvli_only":results,
    }


def permutation_probe(cvli,cvp,w,y,meta,cutoffs,labels):
    """2025 neighborhood-placebo GLR comparison, no detector deployment."""
    rng=np.random.default_rng(690999)
    test=(meta.year==2025).to_numpy()
    train=(meta.year<=2024).to_numpy()
    X_true,_,_,_,_=build_design(cvli,cvp,w)
    true=single_fit(X_true[LEVELS[3]],y,train,test)
    actual=float(mean_poisson_deviance(y[test],true))
    null=[]
    for _ in range(48):
        shuffled=rng.permutation(len(AIS))
        # Same underlying undirected graph, relabeled: tests whether
        # REAL geographic links matter more than arbitrary ones.
        neww=w[shuffled,:][:,shuffled]
        Xi,_,_,_,_=build_design(cvli,cvp,neww)
        z=single_fit(Xi[LEVELS[3]],y,train,test)
        null.append(float(mean_poisson_deviance(y[test],z)))
    return {
        "n_random_geo_label_permutations":len(null),
        "real_neighbor_model_deviance":round(actual,6),
        "placebo_median_deviance":round(float(np.median(null)),6),
        "placebo_best_deviance":round(float(np.min(null)),6),
        "fraction_placebos_worse_than_real":round(float(np.mean(
            np.asarray(null)>actual)),4),
        "note":"This is a post hoc 2025 negative control. No significance claims, and different graph degree patterns can affect comparability.",
    }


def run(save=True):
    cvli,cvp,w,integrity=matrix_from_sources()
    X,y,meta,threshold,labels=build_design(cvli,cvp,w)
    result={
        "schema":"crtf-r69-cvp-local-spatial-incremental-monthly-v1",
        "status":"EXPLORATORY_RETROSPECTIVE_NOT_REGIME_CAUSALITY",
        "integrity":integrity,
        "cvp_source_sha256":sha256(CVP_AUDIT.read_bytes()).hexdigest(),
        "cvli_source_sha256":sha256(STAGING.read_bytes()).hexdigest(),
        "protocol":{
            "temporal_unit":"monthly AIS group",
            "source_years":[2023,2024,2025],
            "2026_2027_not_accessed":True,
            "cvp_unit":"official recorded robbery occurrences, not victim counts",
            "cvli_unit":"verified source victim records mapped by IPLANFOR bairro",
            "city_unknown_cvp_category_excluded_from_local_or_neighbor_fields":True,
            "feature_period":"prior 1 month and prior 3 vs earlier 3 months, never target month",
            "target":"CVLI count in upcoming calendar month per coarse region",
            "secondary_target":"heuristic CVLI >= 1.5× trailing3 mean + at least approx 1 case",
            "source_region_count":len(AIS),
            "neighbor_graph":"shared official neighborhood borders >=50m, 18 undirected edges",
            "arms":list(LEVELS),
            "poisson_regularization_alpha":ALPHA,
            "train_2024":"target months Jul-Dec2023",
            "train_2025":"target months Jul2023-Dec2024",
            "past_only_rolling_features":True,
            "2024_2025_previously_inspected":True,
            "no_historical_ground_truth_for_rupture":True,
            "no_individual_or_area_rankings_exported":True,
        },
        "validation":{
          "year_2024":eval_holdout(X,y,meta,threshold,labels,
                                  train_end_year=2023,test_year=2024),
          "year_2025":eval_holdout(X,y,meta,threshold,labels,
                                  train_end_year=2024,test_year=2025)
        },
        "negative_control":permutation_probe(cvli,cvp,w,y,meta,threshold,labels),
        "limitations":[
           "2024/25 already inspected across CRTF; these tests cannot be called prospectively validated.",
           "The xlsx supplies event date and AIS only; borough distribution within each AIS for CVP remains unknowable.",
           "AIS historical meanings cross-referenced to published 2024/25 PDF; 2026 excluded due change of administrative map.",
           "CVP unidentified AIS, though counted in official city totals, has no allowable local/vizinho placement.",
           "Targets are observed future CVLI COUNTS and growth proxies, not expert-confirmed regime ruptures.",
           "Poisson count uncertainty may be overdispersed; deviance is a benchmark not calibrated operational probability.",
           "CVP-CVLI association could reflect reporting, policing intensity, seasonality or confounding, not causality.",
           "Spatial diffusion / contagion is not established, and no individual-level inference is performed.",
        ],
        "deployment_allowed":False,
    }
    if save:
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf8")
    return result
if __name__=="__main__":
    r=run()
    print(json.dumps({
      "integrity":r["integrity"],
      "validation":r["validation"],
      "negative_control":r["negative_control"]},ensure_ascii=False))
