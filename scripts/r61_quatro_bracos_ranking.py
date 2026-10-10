"""CRTF R6.1: four-arm retrospective territory × ranking ablation.

Two factors: fixed official bairro vs GA temporal regions (area crosswalk),
and transparent heuristic vs LightGBM LambdaRank. All measured against the
SAME future CVLI counts in 121 fixed official bairros. Labels are whole
calendar-month increases versus an exposure-adjusted preceding 30-day rate,
NOT P75 labels and NOT calibrated CVLI risks.
2024 train, 2025 retrospective exploratory, 2026B1 sensitivity.
2022 (unverified) excluded; 2027 untouched; NEVER product publication.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import average_precision_score
from shapely.geometry import shape

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.avaliar_ga_walkforward import SOURCE
from scripts.sspds.neighborhoods import official_bairros,bairro_fortaleza
from src.crtf.arte.adaptive_ga import GAPolicy,propose_adaptive_ga
from src.crtf.arte.bairro_crosswalk import build_bairro_crosswalk
from src.crtf.arte.config import ARTEConfig
from src.crtf.arte.geometry import ARTEGeometry
from src.crtf.arte.operational import ARTEOperationalTrainer
from src.crtf.arte.tension_objective import TensionObjective,rank_discount_gain
from src.crtf.boundary import load_fortaleza_boundary

OUT=ROOT/"data/runtime/research/r61_four_arm_lambdarank.json"
K=35
HORIZON=30
TOP_FRACTION=.20
GA_SEED=42
DEVELOPMENT_QUERIES=tuple(pd.date_range("2024-04-01","2024-12-01",freq="MS"))
REVIEW_2025=tuple(pd.date_range("2025-01-01","2025-12-01",freq="MS"))
REVIEW_2026B1=tuple(pd.date_range("2026-01-01","2026-04-01",freq="MS"))
CFG=ARTEConfig(k=K,seed=GA_SEED,kmeans_n_init=10,
               development_start_year=2023,development_end_year=2024,
               evaluation_year=2025)


def strictly_past_events(events,as_of):
    """Pass this filtered frame, NEVER full future source, to feature builders."""
    as_of=pd.Timestamp(as_of)
    if as_of.tzinfo is not None:
        raise ValueError("Local timezone-naive forecast cutoff required")
    out=events.loc[events.event_time.lt(as_of)].copy()
    if out.empty or out.event_time.ge(as_of).any():
        raise ValueError("No valid strictly prior observations")
    return out


def load_official_source():
    if not SOURCE.exists():
        raise FileNotFoundError("Verified SSPDS source absent")
    source_hash=sha256(SOURCE.read_bytes()).hexdigest()
    loader=ARTEOperationalTrainer(CFG)
    events=loader.load_events_csv(SOURCE)
    actual={int(k):int(v) for k,v in events.groupby("year").size().items()}
    if actual!={2023:737,2024:834,2025:743,2026:168}:
        raise ValueError(f"Unexpected verified research source: {actual}")
    names,ids,polys,_=official_bairros()
    label=[bairro_fortaleza(v.lat,v.lon) for v in events.itertuples()]
    if any(name is None for name in label):
        raise ValueError("An official CVLI event has no exact official bairro")
    events=events.assign(official_bairro=label)
    return events,list(zip(ids,names,polys)),source_hash


def official_30d_counts(events,names,end_exclusive,*,days,offset_days=0):
    """Only call with PAST-filtered events, never unknown future observations."""
    end=pd.Timestamp(end_exclusive)-pd.Timedelta(days=offset_days)
    start=end-pd.Timedelta(days=days)
    subset=events.loc[events.event_time.ge(start)&events.event_time.lt(end)]
    counts=subset.official_bairro.value_counts()
    return np.array([int(counts.get(name,0)) for name in names],dtype=float)


def future_target_for_audit(events,names,decision):
    """Guarded label construction, called AFTER all prediction features exist."""
    decision=pd.Timestamp(decision)
    # Civil months are contiguous (February has 28/29 days). Fixed 30-day
    # windows started every 1st would overlap or skip days.
    future_end=decision+pd.offsets.MonthBegin(1)
    month_days=int((future_end-decision).days)
    known=events.loc[events.event_time.ge(decision)&events.event_time.lt(future_end)]
    counts=known.official_bairro.value_counts()
    future=np.array([int(counts.get(x,0)) for x in names],dtype=int)
    # Deliberately distinct query; the past component must exclude decision.
    before=events.loc[events.event_time.lt(decision)]
    prev=official_30d_counts(before,names,decision,days=30).astype(int)
    delta=np.maximum(0,future-prev*(month_days/HORIZON))
    # Civil-month growth in event COUNT versus a rate-equivalent 30d
    # comparison, rounded to whole-victim units. Avoid spurious heating
    # solely from different calendar month durations.
    relevance=np.minimum(3,np.floor(delta+0.5).astype(int))
    return future,relevance


def prepare_bairro_features(past,bairros,decision):
    """Past-only feature matrix. No target labels or future values passed in."""
    if past.event_time.ge(decision).any():
        raise ValueError("Leakage: bairro features were supplied future events")
    names=[x[1] for x in bairros]
    c14=official_30d_counts(past,names,decision,days=14)
    c30=official_30d_counts(past,names,decision,days=30)
    prev30=official_30d_counts(past,names,decision,days=30,offset_days=30)
    c60=c30+prev30
    prev60=official_30d_counts(past,names,decision,days=60,offset_days=60)
    c90=official_30d_counts(past,names,decision,days=90)
    from pyproj import Transformer
    from shapely.ops import transform
    proj=Transformer.from_crs("EPSG:4326","EPSG:31984",always_xy=True).transform
    areas=np.array([transform(proj,item[2]).area/1e6 for item in bairros])
    if (areas<=0).any():
        raise ValueError("Nonpositive official bairro area")
    exposure=max(float(c30.sum()),1.)
    features=np.column_stack([
        np.log1p(c14),
        np.log1p(c30),
        np.log1p(c60),
        np.log1p(c90),
        np.log1p(prev30),
        np.log1p(prev60),
        np.arcsinh(c30-prev30),
        np.arcsinh((c30-prev30)-(prev30-prev60/2)),
        c30/exposure,
        np.log1p(c30/areas),
        np.log1p(areas),
        np.full(len(bairros),int(pd.Timestamp(decision).month)/12.),
    ])
    simple=c30+0.5*np.maximum(c30-prev30,0)+0.25*prev30
    return features,simple


def make_anchored_geom(events,boundary):
    """Initial 2023-only geographic development; no 2024 outcomes."""
    dev=strictly_past_events(events,"2024-01-01")
    if not dev.year.eq(2023).all():
        raise ValueError("Initial fixed geometry must be based on 2023 ONLY")
    centers=KMeans(n_clusters=K,random_state=42,n_init=10).fit(
        dev[["lon","lat"]].to_numpy(dtype=float)).cluster_centers_
    return ARTEOperationalTrainer._centroids_inside_boundary(
        centers,dev[["lon","lat"]].to_numpy(dtype=float),shape(boundary))


def nearest_quadrimester_start(ts):
    ts=pd.Timestamp(ts)
    q=(ts.month-1)//4
    return pd.Timestamp(year=ts.year,month=1+4*q,day=1)


def geometric_features(past,bairros,decision,geom,cross):
    """Project REGIONAL observed counts using true intersection AREA, not centers."""
    if past.event_time.ge(decision).any():
        raise ValueError("Leakage: region features were supplied future events")
    if len(bairros)!=len(cross.bairro_ids):
        raise ValueError("Crosswalk mismatch")
    if min(cross.bairro_coverage_fraction)<.97:
        raise ValueError("Official borough outside municipal geometry coverage")
    centroids=np.asarray(geom.centroids,dtype=float)
    k=len(centroids)
    def reg_counts(days,offset=0):
        end=pd.Timestamp(decision)-pd.Timedelta(days=offset)
        chosen=past.loc[past.event_time.ge(end-pd.Timedelta(days=days))&
                        past.event_time.lt(end)]
        loc=chosen[["lon","lat"]].to_numpy(dtype=float)
        assignments=ARTEOperationalTrainer._assign(loc,centroids) if len(loc) else np.array([],dtype=int)
        return np.bincount(assignments,minlength=k).astype(float)
    now=reg_counts(30)
    before=reg_counts(30,30)
    recent=reg_counts(60)
    # Area intersection yields per-bairro smoothed regional pressure;
    # this is descriptive and NOT true per-bairro event allocation.
    weights=cross.area_km2.T/np.maximum(cross.area_km2.sum(axis=0),1e-8)[:,None]
    total_area=np.maximum(cross.territory_area_km2,1e-5)
    region_now=weights@now
    region_before=weights@before
    region_rate=weights@(now/total_area)
    f=np.column_stack([
        np.log1p(region_now),
        np.log1p(weights@recent),
        np.log1p(region_before),
        np.arcsinh(region_now-region_before),
        np.log1p(region_rate),
        np.maximum(0,region_now-region_before),
        cross.bairro_coverage_fraction,
    ])
    simple=region_now+0.5*np.maximum(region_now-region_before,0)+0.25*region_before
    return f,simple


def choose_geometry_at_boundary(events,previous,boundary,decision,*,seed=42):
    """GA only receives records STRICTLY earlier than first day of its period."""
    cutoff=pd.Timestamp(decision)-pd.Timedelta(microseconds=1)
    past=strictly_past_events(events,decision)
    obj=TensionObjective(past,cutoff,boundary,CFG,windows=6,window_days=45)
    policy=GAPolicy(seed=int(seed),population=8,generations=3,
                    elite=2,max_shift_km=.8,mutation_sd_km=.24,
                    max_reassignment_fraction=.15,move_penalty=.02,
                    relabel_penalty=.03,min_adjusted_gain=.005)
    result=propose_adaptive_ga(past,previous,boundary,cutoff=cutoff,
                               config=CFG,policy=policy,fitness=obj)
    return result["geometry_proposal"],{
        "cutoff":cutoff.isoformat(),
        "accepted_training_gate":bool(result["accepted_training_gate"]),
        "average_movement_km":float(result["average_movement_km"]),
        "reassignment_fraction":float(result["changed_assignment_fraction"]),
        "events_before_cutoff":int(result["events_visible"]),
    }


def area_projection_geometry(centers,boundary,bairros,version):
    shape_geo=ARTEGeometry.from_centroids(
        centers,config=CFG,study_boundary_geojson=boundary,
        geometry_version=version)
    cw=build_bairro_crosswalk(shape_geo,bairros)
    if cw.bairro_coverage_fraction.min()<.97:
        raise ValueError("Insufficient common IPLANFOR coverage")
    return shape_geo,cw


def build_one_query(events,bairros,decision,geom,cross):
    """Single immutable feature view as of decision, plus held-out audit labels."""
    past=strictly_past_events(events,decision)
    base,simple=prepare_bairro_features(past,bairros,decision)
    geo,gsimple=geometric_features(past,bairros,decision,geom,cross)
    future,relevance=future_target_for_audit(
        events,[b[1] for b in bairros],decision)
    if base.shape[0]!=len(bairros) or geo.shape[0]!=len(bairros):
        raise AssertionError("Different borough denominators")
    return {
        "date":str(pd.Timestamp(decision).date()),
        "X_fixed":base,
        "X_ga":np.column_stack([base,geo]),
        "rank_simple_fixed":simple,
        "rank_simple_ga":gsimple,
        "relevance":relevance,
        "future_events":future,
        "positive_heating_bairros":int(np.count_nonzero(relevance)),
        "future_month_total":int(future.sum()),
    }


def ranker_fit(queries,*,features,seed=42):
    """Train ONLY 2024 audit labels grouped by decision date."""
    if not queries or any(not q["date"].startswith("2024-") for q in queries):
        raise ValueError("LambdaRank fit may inspect ONLY 2024 training targets")
    n=len(queries[0]["relevance"])
    if n<5 or any(len(q["relevance"])!=n for q in queries):
        raise ValueError("Invalid, inconsistent query groups")
    matrix=np.vstack([q[features] for q in queries])
    labels=np.concatenate([q["relevance"] for q in queries])
    groups=[n]*len(queries)
    if len(np.unique(labels))<2:
        raise ValueError("Only one ranking relevance class in development")
    estimator=lgb.LGBMRanker(
        objective="lambdarank",metric="ndcg",n_estimators=70,
        learning_rate=.04,num_leaves=7,max_depth=4,
        min_child_samples=15,max_bin=63,verbosity=-1,
        random_state=int(seed),n_jobs=2,
        lambdarank_truncation_level=int(np.ceil(n*TOP_FRACTION)),
        label_gain=[0,1,3,7],
    )
    estimator.fit(matrix,labels,group=groups)
    return estimator


def score_rank(scores,relevance,future):
    s=np.asarray(scores,dtype=float)
    y=np.asarray(relevance,dtype=int)
    f=np.asarray(future,dtype=int)
    if (not np.isfinite(s).all() or len(s)!=len(y) or len(f)!=len(y)
        or (y<0).any() or (f<0).any()):
        raise ValueError("Invalid ranking inputs")
    k=int(np.ceil(len(y)*TOP_FRACTION))
    order=np.lexsort((np.arange(len(s)),-s))
    top=order[:k]
    hits=int(f[top].sum())
    return {
        "ndcg_heating_at_20pct":round(rank_discount_gain(s,y,top_fraction=TOP_FRACTION),6),
        "ap_heating":round(float(average_precision_score(y>0,s)),6) if (y>0).any() else None,
        "capture_cvli_at_20pct":round(float(hits/f.sum()),6) if f.sum()>0 else None,
        "future_cvli_in_top":hits,
        "selected_bairros":k,
        "true_heating_bairros_in_top":int((y[top]>0).sum()),
        "false_alert_fraction_top":round(float((y[top]==0).mean()),6),
    }


def score_four(queries,fixed,ga):
    out=[]
    for q in queries:
        scores={
            "fixed_simple":q["rank_simple_fixed"],
            "fixed_lambdarank":fixed.predict(q["X_fixed"]),
            "ga_simple":q["rank_simple_ga"],
            "ga_lambdarank":ga.predict(q["X_ga"]),
        }
        out.append({
            "date":q["date"],"heating_bairros":q["positive_heating_bairros"],
            "future_month_cvli":q["future_month_total"],
            "scores":{name:score_rank(v,q["relevance"],q["future_events"])
                      for name,v in scores.items()}})
    return out


def summary(rows):
    names=("fixed_simple","fixed_lambdarank","ga_simple","ga_lambdarank")
    metrics=("ndcg_heating_at_20pct","ap_heating","capture_cvli_at_20pct",
             "false_alert_fraction_top")
    return {n:{metric:round(float(np.mean([
        q["scores"][n][metric] for q in rows
        if q["scores"][n][metric] is not None])),6)
        for metric in metrics} for n in names}


def evaluate(*,seed=GA_SEED,save=False):
    if seed!=42:
        raise ValueError("Fixed protocol seed=42; change requires NEW protocol version")
    events,bairros,fingerprint=load_official_source()
    boundary=load_fortaleza_boundary()
    initial=make_anchored_geom(events,boundary)
    queries=DEVELOPMENT_QUERIES+REVIEW_2025+REVIEW_2026B1
    current_centers=initial.copy()
    last_quad=None
    built=[]
    geometry_versions=[]
    for decision in queries:
        quad=nearest_quadrimester_start(decision)
        if quad!=last_quad:
            current_centers,ga_audit=choose_geometry_at_boundary(
                events,current_centers,boundary,quad,seed=seed)
            geom,cw=area_projection_geometry(
                current_centers,boundary,bairros,
                version=f"R61_GA_{quad.date()}_seed{seed}")
            geometry_versions.append({
                "quadrimester_start":str(quad.date()),**ga_audit})
            last_quad=quad
        q=build_one_query(events,bairros,decision,geom,cw)
        built.append(q)
        print(f"QUERY {q['date']}: future CVLI={q['future_month_total']}, "
              f"heated bairros={q['positive_heating_bairros']}",flush=True)
    training=built[:len(DEVELOPMENT_QUERIES)]
    testing=built[len(DEVELOPMENT_QUERIES):
                  len(DEVELOPMENT_QUERIES)+len(REVIEW_2025)]
    sensitive=built[len(DEVELOPMENT_QUERIES)+len(REVIEW_2025):]
    fixed_model=ranker_fit(training,features="X_fixed")
    ga_model=ranker_fit(training,features="X_ga")
    assessed={
        "2025_exploratory":score_four(testing,fixed_model,ga_model),
        "2026B1_sensitivity":score_four(sensitive,fixed_model,ga_model)}
    results={
        "schema":"crtf-r61-four-arm-ranking-v1",
        "status":"RETROSPECTIVE_EXPLORATORY_NOT_BLIND_NOT_OPERATIONAL",
        "source_verified_sha256":fingerprint,
        "source_year_count":{str(k):int(v) for k,v in events.groupby("year").size().items()},
        "protocol":{
            "fixed_bairros":len(bairros),"ga_regions":K,
            "training_query_dates":[str(x.date()) for x in DEVELOPMENT_QUERIES],
            "evaluation_dates_2025":[str(x.date()) for x in REVIEW_2025],
            "sensitivity_dates_2026b1":[str(x.date()) for x in REVIEW_2026B1],
            "target":"future whole-calendar-month CVLI count minus 30d prior rate scaled to month length; positive rounded increase clipped to 0..3, same fixed bairros",
            "prior_lookback_days":HORIZON,
            "evaluation_window":"contiguous full calendar months (28-31 days), no overlaps or missing days",
            "ranking_cutoff":"monthly first day 00:00; past strictly < cutoff; target until next first day",
            "geometry_update":"GA at first day of each quadrimester; strictly prior events; frozen within quadrimester",
            "ga_fitness":"6 x 45d historical internal NDCG + concentration regularization",
            "frozen_kmeans_anchor":"2023 only",
            "ranks_not_probabilities":True,
            "lightgbm_training":"2024 Apr-Dec groups only; same params, no 2025/2026 fitting",
            "area_crosswalk":"35 regions -> 121 IPLANFOR bairros via actual polygon intersection",
            "source_2022_candidate_rejected":True,
            "never_access_2027_target":True,
            "hyperparameters_predeclared_before_score":True,
        },
        "geometry_training_only_audit":geometry_versions,
        "models":{
            "fixed":"LGBMRanker 70 trees, learning rate .04, 7 leaves, 2024 nine groups",
            "ga":"same LGBMRanker hyperparameters with 7 GA features added"},
        "summary":{name:summary(rows) for name,rows in assessed.items()},
        "monthly_reports":assessed,
        "limitations":[
            "2025 and 2026B1 had been investigated in R5: NOT blinded prospective evaluation.",
            "2023-24 are two years, with just nine monthly model-training groups in 2024.",
            "Relative heating (positive count difference) is noisy for low-count bairros; rank NOT calibrated crime probability.",
            "GA used in-sample historical temporal ranking proxy; leakage barrier chronological, but overfit remains possible.",
            "Area crosswalk pressure assumes homogeneous activity inside each region; does NOT allocate real victim points to bairro.",
            "Four arms share samples and periods; no p-values; 2026B1 is only a single quadrimester.",
            "Product geometry not activated; no new CVLI source claims, no push, MySQL, Screenshot, Telegram."],
        "publication_allowed":False,
    }
    if save:
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(results,indent=2,ensure_ascii=False),encoding="utf8")
    return results


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--save-research",action="store_true")
    args=ap.parse_args()
    result=evaluate(save=args.save_research)
    print(json.dumps({"status":result["status"],
                      "summary":result["summary"],
                      "publication_allowed":False},ensure_ascii=False))
