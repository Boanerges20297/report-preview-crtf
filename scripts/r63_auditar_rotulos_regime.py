"""R6.3: independent sustained future-shift label feasibility.

This is NOT a trained predictor. Defines provisional external regime
episodes from two consecutive future 30-day windows, compared with prior
120-day territory share of city CVLI, on FIXED KMeans-35 geography.
Data 2023 verified anchors geometry. All labels kept separately from
past-only features and never used in geometry learning or evaluation fit.

Thresholds are hypotheses, *not* selected by 2025/26 outcomes.
"""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import sys
import pandas as pd
import numpy as np
from sklearn.cluster import KMeans
from shapely.geometry import shape

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.avaliar_ga_walkforward import SOURCE
from src.crtf.arte.config import ARTEConfig
from src.crtf.arte.operational import ARTEOperationalTrainer
from src.crtf.boundary import load_fortaleza_boundary

OUT=ROOT/"data/runtime/research/r63_regime_label_feasibility.json"
WINDOW=30
BASE_DAYS=120
RATIO=1.35
MIN_EVENTS_PER_PERIOD=2
SEED=42
K=35

def interval_counts(events,assign,start,end,k=K):
    mask=(events.event_time.ge(pd.Timestamp(start))&
          events.event_time.lt(pd.Timestamp(end))).to_numpy()
    return np.bincount(assign[mask],minlength=k).astype(int)


def sustained_shift_labels(past,first,second,*,ratio=RATIO,min_events=MIN_EVENTS_PER_PERIOD):
    """Both future windows must maintain increased relative CITY share."""
    old=np.asarray(past,dtype=int)
    f=np.asarray(first,dtype=int)
    s=np.asarray(second,dtype=int)
    if old.shape!=f.shape or f.shape!=s.shape or (old<0).any() or (f<0).any() or (s<0).any():
        raise ValueError("Bad or inconsistent absolute CVLI counts")
    if old.sum()==0 or f.sum()==0 or s.sum()==0:
        raise ValueError("No municipal evidence for time periods")
    # Beta(0.5,0.5) smoothed empirical relative share avoids
    # calling 0->1 a 100%+ territory regime increase.
    baseline=(old+.5)/(old.sum()+len(old)*.5)
    shares1=(f+.5)/(f.sum()+len(f)*.5)
    shares2=(s+.5)/(s.sum()+len(s)*.5)
    ups=(f>=min_events)&(s>=min_events)&(shares1>=ratio*baseline)&(shares2>=ratio*baseline)
    downs=(old>=2*min_events)&(shares1<=baseline/ratio)&(shares2<=baseline/ratio)
    return ups,downs


def cutoffs_for_provisional_test():
    dev=tuple(pd.date_range("2024-05-01","2024-11-01",freq="MS"))
    test=tuple(pd.date_range("2025-01-01","2025-11-01",freq="MS"))
    sensitive=tuple(pd.date_range("2026-01-01","2026-03-01",freq="MS"))
    return {"2024_development":dev,"2025_retrospective":test,"2026B1_sensitivity":sensitive}


def run(*,save=False):
    cfg=ARTEConfig(k=K,seed=SEED,kmeans_n_init=10,
                   development_start_year=2023,development_end_year=2024,
                   evaluation_year=2025)
    events=ARTEOperationalTrainer(cfg).load_events_csv(SOURCE)
    actual={int(k):int(v) for k,v in events.groupby("year").size().items()}
    if actual!={2023:737,2024:834,2025:743,2026:168}:
        raise ValueError("Verified data counts changed")
    historical=events.loc[events.event_time.lt(pd.Timestamp("2024-01-01"))]
    if len(historical)!=737:
        raise ValueError("Baseline geo may see only 2023")
    boundary=shape(load_fortaleza_boundary())
    centers=KMeans(n_clusters=K,n_init=10,random_state=SEED).fit(
        historical[["lon","lat"]].to_numpy()).cluster_centers_
    centers=ARTEOperationalTrainer._centroids_inside_boundary(
        centers,historical[["lon","lat"]].to_numpy(),boundary)
    assign=ARTEOperationalTrainer._assign(
        events[["lon","lat"]].to_numpy(),centers)
    periods={}
    for period,decisions in cutoffs_for_provisional_test().items():
        details=[]
        for t in decisions:
            t=pd.Timestamp(t)
            a=interval_counts(events,assign,t-pd.Timedelta(days=BASE_DAYS),t)
            b=interval_counts(events,assign,t,t+pd.Timedelta(days=WINDOW))
            c=interval_counts(events,assign,t+pd.Timedelta(days=WINDOW),t+pd.Timedelta(days=2*WINDOW))
            # Clinical meaning requires stronger independent validation;
            # operational input would be unknown future at decision date.
            rise,decline=sustained_shift_labels(a,b,c)
            details.append({
                "cutoff":str(t.date()),
                "base_120d_events":int(a.sum()),
                "future_30d_events":int(b.sum()),
                "future_31_60d_events":int(c.sum()),
                "rise_labels":int(rise.sum()),
                "decline_labels":int(decline.sum()),
                "both_labels":int((rise & decline).sum()),
            })
        periods[period]={
            "monthly_queries":len(details),
            "territory_queries":len(details)*K,
            "sustained_rise_labels":sum(x["rise_labels"] for x in details),
            "sustained_decline_labels":sum(x["decline_labels"] for x in details),
            "per_month":details,
        }
    result={
        "schema":"crtf-r63-provisional-future-regime-label-feasibility-v1",
        "status":"PROVISIONAL_LABEL_STUDY_NOT_REGIME_GROUND_TRUTH",
        "source_verified_sha256":sha256(SOURCE.read_bytes()).hexdigest(),
        "settings":{
            "k":K,"seed":SEED,"anchor_year":2023,
            "baseline_days":BASE_DAYS,"sustain_future_days":60,
            "future_nonoverlap_bins":2,"increase_share_ratio":RATIO,
            "minimum_future_events_each_30d":MIN_EVENTS_PER_PERIOD,
            "label_criterion":"both consecutive future30d territorial proportions >=1.35 of pre-cutoff 120d; candidate sustained rise, not certified regime",
            "faction_history_used":False,"GA_used":False,
        },
        "results":periods,
        "caveats":[
            "Overlapping forward 60d labels across monthly cutoffs are NOT independent.",
            "2025/26 have already been inspected: NOT blinded, zero future claim.",
            "This study only counts candidate episodes; NO predictor trained.",
            "No temporal change point ground truth exists; criteria are sensitivity assumptions.",
            "If development positives sparse, STOP deep supervised regime ranking."],
        "deployment_allowed":False,
    }
    if save:
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding="utf8")
    return result


if __name__=="__main__":
    result=run(save=True)
    print(json.dumps({k:{"queries":v["monthly_queries"],
                         "rise":v["sustained_rise_labels"],
                         "decline":v["sustained_decline_labels"]}
                      for k,v in result["results"].items()},ensure_ascii=False,indent=2))
