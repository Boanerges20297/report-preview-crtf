"""R6.3 ranking benchmark on strictly future *sustained* territorial changes.

Retrospective exploratory only. Fixed KMeans35 geometry trained exclusively
on 2023 official CVLI. Models train on 2024 forward 60d proxy labels ending
in 2024. Geography-vs-neighbor features are strictly as-of cutoff;
2025 already inspected and 2026B1 is a sensitivity, not a blind holdout.

This models provisional future sustained spatial SHARE increase, NOT
facilitation of crime, factions, confirmed regime or individual victim risk.
"""
from __future__ import annotations

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

from catboost import CatBoostRanker,Pool
import lightgbm as lgb
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.cluster import KMeans
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import average_precision_score
from shapely.geometry import shape
from shapely.ops import transform
from pyproj import Transformer
from xgboost import XGBRanker

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.r63_auditar_rotulos_regime import (
    SOURCE,K,SEED,WINDOW,BASE_DAYS,interval_counts,
    sustained_shift_labels,cutoffs_for_provisional_test)
from src.crtf.arte.config import ARTEConfig
from src.crtf.arte.geometry import ARTEGeometry
from src.crtf.arte.operational import ARTEOperationalTrainer
from src.crtf.arte.tension_objective import rank_discount_gain
from src.crtf.boundary import load_fortaleza_boundary

OUT=ROOT/"data/runtime/research/r63_sustained_shift_rankers.json"
TOP_FRACTION=.20


def fixed_spatial_graph(events):
    """Only first (2023) year defines geometry AND neighbor topology."""
    anchor=events.loc[events.event_time.lt(pd.Timestamp("2024-01-01"))]
    if len(anchor)!=737 or not anchor.year.eq(2023).all():
        raise ValueError("Geographic anchor must use verified 2023 alone")
    cfg=ARTEConfig(k=K,seed=SEED,kmeans_n_init=10,
                   development_start_year=2023,development_end_year=2024,
                   evaluation_year=2025)
    boundary=load_fortaleza_boundary()
    centroids=KMeans(n_clusters=K,n_init=10,random_state=SEED).fit(
        anchor[["lon","lat"]].to_numpy(dtype=float)).cluster_centers_
    centroids=ARTEOperationalTrainer._centroids_inside_boundary(
        centroids,anchor[["lon","lat"]].to_numpy(),shape(boundary))
    geometry=ARTEGeometry.from_centroids(
        centroids,config=cfg,study_boundary_geojson=boundary,
        geometry_version="R63_FIXED_2023_ONLY")
    metric=Transformer.from_crs("EPSG:4326","EPSG:31984",always_xy=True).transform
    polys=[transform(metric,shape(x["geometry"])) for x in geometry.geojson["features"]]
    graph=np.zeros((K,K),dtype=float)
    for i in range(K):
        for j in range(i+1,K):
            shared=float(polys[i].boundary.intersection(polys[j].boundary).length)
            if shared>=50.:  # no point-touch-only adjacency
                graph[i,j]=graph[j,i]=1.
    degrees=graph.sum(axis=1)
    # No self-loop fallback masquerading as neighboring influence.
    weights=np.divide(graph,degrees[:,None],out=np.zeros_like(graph),
                      where=degrees[:,None]>0)
    return centroids,weights,{
        "undirected_edges":int(graph.sum()/2),
        "isolated_regions":int((degrees==0).sum()),
        "minimum_edge_shared_boundary_m":50,
        "anchor_is_2023_only":True}


def asof_counts(events,assign,t,days,*,offset=0):
    end=pd.Timestamp(t)-pd.Timedelta(days=offset)
    start=end-pd.Timedelta(days=days)
    if events.event_time.ge(pd.Timestamp(t)).any():
        raise ValueError("Future observations supplied to feature extraction")
    return interval_counts(events,assign,start,end)


def features_asof(events,assign,t,W):
    """Two materialized feature views, strictly past-only."""
    t=pd.Timestamp(t)
    past=events.loc[events.event_time.lt(t)].copy()
    old=[asof_counts(past,assign[past.index],t,d,offset=o).astype(float)
         for d,o in ((14,0),(30,0),(30,30),(60,0),(60,60),(120,0))]
    c14,c30,p30,c60,p60,c120=old
    city30=max(1,c30.sum());city_prev=max(1,p30.sum());city120=max(1,c120.sum())
    share30=(c30+.5)/(c30.sum()+K*.5)
    shareprev=(p30+.5)/(p30.sum()+K*.5)
    share120=(c120+.5)/(c120.sum()+K*.5)
    momentum=np.log(share30/shareprev)
    longchange=np.log(share30/share120)
    base=np.column_stack([
        np.log1p(c14),np.log1p(c30),np.log1p(p30),
        np.log1p(c60),np.log1p(p60),np.log1p(c120),
        share30,shareprev,share120,
        momentum,longchange,
        np.arcsinh(c30-p30),
        np.arcsinh((c30-p30)-(p30-p60/2)),
        np.full(K,t.month/12.),
        np.full(K,np.log1p(city30)),
        np.full(K,np.log1p(city120)),
    ])
    neighbor=np.column_stack([
        W@share30,W@shareprev,W@momentum,W@longchange,
        W@np.log1p(c30),W@np.log1p(c120),
        np.maximum(0,W@momentum),
    ])
    simple_volume=c30+.25*p30
    simple_trend=momentum
    return base,np.column_stack([base,neighbor]),simple_volume,simple_trend


def build_query(events,assigned,W,t):
    """Future label is constructed AFTER isolating the past-only features."""
    t=pd.Timestamp(t)
    x,xn,vol,trend=features_asof(events,assigned,t,W)
    earlier=interval_counts(events,assigned,t-pd.Timedelta(days=BASE_DAYS),t)
    next30=interval_counts(events,assigned,t,t+pd.Timedelta(days=WINDOW))
    next60=interval_counts(events,assigned,t+pd.Timedelta(days=WINDOW),
                           t+pd.Timedelta(days=2*WINDOW))
    positive,decline=sustained_shift_labels(earlier,next30,next60)
    if positive.any() and (positive&decline).any():
        raise AssertionError("Contradictory future label")
    return {
        "date":str(t.date()),"X_base":x,"X_graph":xn,
        "volume":vol,"trend":trend,
        "y":positive.astype(int),
        "future_declines":int(decline.sum()),
        "future_rises":int(positive.sum()),
    }


def train_models(queries):
    if any(not q["date"].startswith("2024") for q in queries):
        raise ValueError("Supervised training must use ONLY 2024 labels")
    n=K
    labels=np.concatenate([q["y"] for q in queries])
    if len(labels)!=n*len(queries) or labels.sum()<10:
        raise ValueError("Insufficient independent past development target")
    X=np.vstack([q["X_base"] for q in queries])
    Xg=np.vstack([q["X_graph"] for q in queries])
    query_ids=np.repeat(np.arange(len(queries)),n)
    grouped=[n]*len(queries)
    opts=dict(objective="rank_xendcg",n_estimators=90,
              learning_rate=.04,num_leaves=7,max_depth=3,
              min_child_samples=12,random_state=SEED,n_jobs=2,verbosity=-1)
    fixed=lgb.LGBMRanker(**opts).fit(X,labels,group=grouped)
    neighbor=lgb.LGBMRanker(**opts).fit(Xg,labels,group=grouped)
    xgb=XGBRanker(
        objective="rank:ndcg",n_estimators=90,learning_rate=.04,
        max_depth=3,min_child_weight=8,subsample=.9,
        colsample_bytree=.9,tree_method="hist",n_jobs=2,
        random_state=SEED,lambdarank_pair_method="mean",
        lambdarank_num_pair_per_sample=2
    )
    xgb.fit(Xg,labels,qid=query_ids)
    cb=CatBoostRanker(
        loss_function="YetiRank",iterations=90,depth=3,
        learning_rate=.04,l2_leaf_reg=7,random_seed=SEED,
        verbose=False,allow_writing_files=False,thread_count=2)
    cb.fit(Pool(Xg,label=labels,group_id=query_ids))
    # Deliberately SMALL MLP, not STID or a calibrated probability model.
    mlp=make_pipeline(StandardScaler(),
        MLPClassifier(hidden_layer_sizes=(12,),alpha=5.,max_iter=500,
                      solver="lbfgs",random_state=SEED))
    mlp.fit(Xg,labels)
    return dict(
        lightgbm_xendcg_no_neighbors=fixed,
        lightgbm_xendcg_with_neighbors=neighbor,
        xgboost_lambdamart_with_neighbors=xgb,
        catboost_yetirank_with_neighbors=cb,
        small_mlp_with_neighbors=mlp)


def rank_scores(q,models):
    return {
        "recent_volume":q["volume"],
        "relative_momentum":q["trend"],
        "lightgbm_xendcg_no_neighbors":models["lightgbm_xendcg_no_neighbors"].predict(q["X_base"]),
        "lightgbm_xendcg_with_neighbors":models["lightgbm_xendcg_with_neighbors"].predict(q["X_graph"]),
        "xgboost_lambdamart_with_neighbors":models["xgboost_lambdamart_with_neighbors"].predict(q["X_graph"]),
        "catboost_yetirank_with_neighbors":models["catboost_yetirank_with_neighbors"].predict(q["X_graph"]),
        "small_mlp_with_neighbors":models["small_mlp_with_neighbors"].predict_proba(q["X_graph"])[:,1],
    }


def metrics_for_rank(scores,y):
    scores=np.asarray(scores,dtype=float)
    labels=np.asarray(y,dtype=int)
    if scores.shape!=(K,) or labels.shape!=(K,) or not np.isfinite(scores).all() or (labels<0).any():
        raise ValueError("Incompatible score/label shapes")
    k=int(np.ceil(K*TOP_FRACTION))
    top=np.lexsort((np.arange(K),-scores))[:k]
    selected=int(labels[top].sum());positives=int(labels.sum())
    return {
        "positive_count":positives,
        "hits_top20":selected,
        "precision_at20":round(float(selected/k),6),
        "recall_at20":round(float(selected/positives),6) if positives else None,
        "ndcg_at20":round(rank_discount_gain(scores,labels,top_fraction=TOP_FRACTION),6) if positives else None,
        "ap":round(float(average_precision_score(labels,scores)),6) if positives else None,
        "false_alert_fraction_top":round(float((k-selected)/k),6),
    }


def evaluate_group(queries,models):
    records=[]
    for q in queries:
        scoring=rank_scores(q,models)
        row={
            "date":q["date"],"positive_sustained_rise":q["future_rises"],
            "negative_sustained_decline":q["future_declines"],
            "methods":{method:metrics_for_rank(score,q["y"])
                       for method,score in scoring.items()},
        }
        records.append(row)
    names=list(records[0]["methods"])
    fields=("precision_at20","recall_at20","ndcg_at20","ap","false_alert_fraction_top")
    mean_score={}
    for m in names:
        mean_score[m]={
            metric:(round(float(np.mean(values)),6) if values else None)
            for metric in fields
            for values in [[r["methods"][m][metric] for r in records
                            if r["methods"][m][metric] is not None]]
        }
    return {"monthly_queries":len(records),"total_positive_territory_queries":sum(q["future_rises"] for q in queries),
            "scores":mean_score,"individual_month_metrics":records}


def run(*,save=False):
    cfg=ARTEConfig(k=K,seed=SEED,development_start_year=2023,
                   development_end_year=2024,evaluation_year=2025)
    events=ARTEOperationalTrainer(cfg).load_events_csv(SOURCE)
    years={int(k):int(v) for k,v in events.groupby("year").size().items()}
    if years!={2023:737,2024:834,2025:743,2026:168}:
        raise ValueError("Official source provenance/volume mismatch")
    # Deliberately restore simple index to guarantee label-vector alignment.
    events=events.reset_index(drop=True)
    center,W,topology=fixed_spatial_graph(events)
    assignments=ARTEOperationalTrainer._assign(
        events[["lon","lat"]].to_numpy(dtype=float),center)
    groups={
        key:[build_query(events,assignments,W,decision) for decision in dates]
        for key,dates in cutoffs_for_provisional_test().items()}
    train=groups["2024_development"]
    models=train_models(train)
    scored={
        "2025_retrospective":evaluate_group(groups["2025_retrospective"],models),
        "2026B1_sensitivity":evaluate_group(groups["2026B1_sensitivity"],models),
    }
    result={
        "schema":"crtf-r63-provisional-sustained-rise-ranker-benchmark-v1",
        "status":"EXPLORATORY_RETROSPECTIVE_ABSTAIN_OPERATIONS",
        "source_hash":sha256(SOURCE.read_bytes()).hexdigest(),
        "protocol":{
            "training":"2024-05 to 2024-11, labels until 2024-12-31",
            "evaluations":"2025 January-November; 2026B1 Jan-March sensitivity",
            "fixed_geometry":"KMeans35 from verified 2023 only",
            "feature_leakage":"every ranking feature is event_time < monthly cutoff",
            "label":"two future consecutive 30d windows both >=1.35x preceding 120d city-share, each with >=2 CVLI",
            "label_kind":"candidate persistent relative share rise, not a true crime regime",
            "top_fraction":TOP_FRACTION,
            "search_policy":"HYPERPARAMETERS FROZEN; no tuning after looking at 2025/2026 results",
            "source_2022_used":False,"faction_history_used":False,
            "2027_holdout_accessed":False,
            "geometry_dynamic":False},
        "graph":topology,
        "training":{
            "queries":len(train),
            "territory_queries":K*len(train),
            "positive_sustained_rise":sum(q["future_rises"] for q in train),
        },
        "evaluation":scored,
        "limitations":[
            "Only seven chronological training queries and 22 positive labels; too sparse for deep supervised regime network.",
            "2025 and 2026B1 previously inspected; no blind prospective evidence.",
            "Predefined sustained-rise label is an unvalidated PROXY and overlapping 60d targets are serially dependent.",
            "Neighborhood graph encodes geographic adjacency, NOT faction relationships, contagion or causality.",
            "No per-territory localization or operational probability exported.",
            "2027 holdout reserved; no MySQL, Screenshot, Git remote or deployment."],
        "publish":False,
    }
    if save:
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding="utf8")
    return result


if __name__=="__main__":
    outcome=run(save=True)
    print(json.dumps({key:{m:v for m,v in data["scores"].items()}
        for key,data in outcome["evaluation"].items()},ensure_ascii=False))
