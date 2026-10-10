"""CRTF genetic geometry adaptation: multi-quadrimester causal walk-forward.

Experimental comparison against one COMMON target: future CVLI events in
the same 121 official bairros, NOT geography-dependent criticality labels.
No source mutation, activation, DB writes, uploads or Telegram messaging.

Frozen parameters and 35-zone KMeans anchor established in 2023-24;
candidate GA evolves sequentially using only pre-cutoff information.
Evaluation quadrimesters: all fully observed 2025B1/B2/B3 and 2026B1.
"""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path
import json
import sys

import numpy as np
import pandas as pd
from shapely.geometry import shape
from sklearn.cluster import KMeans
from sklearn.metrics import roc_auc_score

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

from src.crtf.arte.adaptive_ga import GAPolicy,km_distance,propose_adaptive_ga
from src.crtf.arte.config import ARTEConfig
from src.crtf.arte.operational import ARTEOperationalTrainer
from src.crtf.boundary import load_fortaleza_boundary
from src.crtf.state_engine import StateEngine
from scripts.sspds.neighborhoods import official_bairros,bairro_fortaleza

SOURCE=ROOT/"data/raw/sspds_cvli_cvp_verificados.csv"
OUTPUT=ROOT/"data/runtime/research/ga_walkforward_2025_2026.json"
CALENDAR=(
    ("2025B1","2025-01-01","2025-04-30"),
    ("2025B2","2025-05-01","2025-08-31"),
    ("2025B3","2025-09-01","2025-12-31"),
    ("2026B1","2026-01-01","2026-04-30"),
)
SEEDS=(7,19,42)
CHECKPOINTS=(14,30,60)
TOP_FRACTION=.20
DEVELOPMENT=("2023-01-01","2024-12-31")
CONFIG=ARTEConfig(k=35,kmeans_n_init=10,seed=42,
                  development_start_year=2023,development_end_year=2024,
                  evaluation_year=2025)


def month_end(date_str):
    return pd.Timestamp(date_str)+pd.Timedelta(days=1)-pd.Timedelta(microseconds=1)


def build_fixed_reference(events,city_boundary):
    training=events.loc[(events.event_time>=pd.Timestamp(DEVELOPMENT[0]))&
                        (events.event_time<=month_end(DEVELOPMENT[1]))]
    if len(training)<1000:
        raise ValueError("Insufficient development events to anchor comparison")
    controls=KMeans(n_clusters=CONFIG.k,random_state=42,n_init=10).fit(
        training[["lon","lat"]].to_numpy()
    ).cluster_centers_
    controls=ARTEOperationalTrainer._centroids_inside_boundary(
        controls,training[["lon","lat"]].to_numpy(),shape(city_boundary)
    )
    return controls


def attach_fixed_bairros(events):
    """Resolve exact point-in-polygon once, with no nearest-area guessing."""
    out=events.copy()
    names,codes,polys,_=official_bairros()
    out["official_bairro"]=[
        bairro_fortaleza(row.lat,row.lon) for row in out.itertuples()
    ]
    if out["official_bairro"].isna().any():
        raise ValueError("CVLI with unassigned official bairro: refuse common-target test")
    centers=np.array([list(g.representative_point().coords)[0] for g in polys])
    return out,tuple(names),centers


def _rank_by_territory(events_before_checkpoint,centroids,trainer):
    coords=events_before_checkpoint[["lon","lat"]].to_numpy(dtype=float)
    counts=np.bincount(trainer._assign(coords,centroids),minlength=len(centroids))
    keys=[f"A{i+1:02d}" for i in range(len(centroids))]
    ranks=StateEngine.percentile_ranks(dict(zip(keys,counts)))
    return np.array([ranks[key] for key in keys],dtype=float)


def common_target_checkpoint(events,bairros,representative_points,centroids,
                             start,end,days,*,trainer=None):
    """All methods evaluated against the exact same future 121-bairro labels."""
    trainer=trainer or ARTEOperationalTrainer(CONFIG)
    start=pd.Timestamp(start)
    end=month_end(end)
    checkpoint=start+pd.Timedelta(days=days)-pd.Timedelta(microseconds=1)
    if checkpoint>=end:
        raise ValueError("Checkpoint is not strictly before the quadrimester end")
    past=events.loc[(events.event_time>=start)&(events.event_time<=checkpoint)]
    future=events.loc[(events.event_time>checkpoint)&(events.event_time<=end)]
    recent90=events.loc[(events.event_time>=checkpoint-pd.Timedelta(days=90))&
                        (events.event_time<=checkpoint)]
    future_counts=future.official_bairro.value_counts()
    prev_counts=recent90.official_bairro.value_counts()
    future_array=np.array([int(future_counts.get(b,0)) for b in bairros])
    prev90=np.array([int(prev_counts.get(b,0)) for b in bairros])
    assert future_array.sum()==len(future)
    assert all(v>=0 for v in future_array)
    target=(future_array>0).astype(int)
    territories=trainer._assign(representative_points,centroids)
    region_ranks=_rank_by_territory(past,centroids,trainer)
    scores=region_ranks[territories]
    # Territory score is primary; true PRE-CHECKPOINT 90d bairro volume
    # breaks ties. Lexical official geojson order breaks exact ties.
    ordered=np.lexsort((np.arange(len(bairros)),-prev90,-scores))
    baseline_order=np.lexsort((np.arange(len(bairros)),-prev90))
    k=int(np.ceil(len(bairros)*TOP_FRACTION))
    def measure(order,values):
        top=order[:k]
        return {
            "capture_future_events_top20pct":round(
                float(future_array[top].sum()/future_array.sum()),5
            ) if future_array.sum() else None,
            "precision_future_any_top20pct":round(float(target[top].mean()),5),
            "hits_future_events":int(future_array[top].sum()),
            "future_occupied_bairros_in_top":int(target[top].sum()),
            "roc_auc_future_any":round(float(roc_auc_score(target,values)),5)
                       if 0<target.sum()<len(target) else None,
        }
    return {
        "checkpoint_day":days,
        "future_events_total":int(future_array.sum()),
        "future_positive_bairros":int(target.sum()),
        "observed_events_to_checkpoint":len(past),
        "top_bairros_count":k,
        "territory_rank":measure(ordered,scores),
        "prior90_bairro_volume":measure(baseline_order,prev90),
    }


def study(*,source=SOURCE,seeds=SEEDS,ga_threshold=.005,save=False,output=OUTPUT):
    source=Path(source)
    data_bytes=source.read_bytes()
    fingerprint=sha256(data_bytes).hexdigest()
    loader=ARTEOperationalTrainer(CONFIG)
    events=loader.load_events_csv(source)
    events,bairros,representative_points=attach_fixed_bairros(events)
    boundary=load_fortaleza_boundary()
    fixed=build_fixed_reference(events,boundary)
    if events.event_time.max()<month_end(CALENDAR[-1][2]):
        raise ValueError("Final evaluation quadrimester incomplete")
    trainer=ARTEOperationalTrainer(CONFIG)
    experiments=[]
    for seed in seeds:
        policy=GAPolicy(seed=int(seed),population=8,generations=4,elite=2,
                        max_shift_km=.8,mutation_sd_km=.24,
                        max_reassignment_fraction=.15,move_penalty=.02,
                        relabel_penalty=.03,min_adjusted_gain=ga_threshold)
        incumbent=fixed.copy()
        for period,start,end in CALENDAR:
            decision=pd.Timestamp(start)-pd.Timedelta(microseconds=1)
            ga=propose_adaptive_ga(events,incumbent,boundary,cutoff=decision,
                                  policy=policy,config=CONFIG)
            candidate=ga["geometry_proposal"]
            if ga["accepted_training_gate"]:
                incumbent=candidate.copy()
            map_assign_fixed=trainer._assign(representative_points,fixed)
            map_assign_current=trainer._assign(representative_points,incumbent)
            migrations=int((map_assign_fixed!=map_assign_current).sum())
            checkpoints=[]
            for days in CHECKPOINTS:
                constant=common_target_checkpoint(events,bairros,representative_points,
                                                   fixed,start,end,days,trainer=trainer)
                adaptive=common_target_checkpoint(events,bairros,representative_points,
                                                   incumbent,start,end,days,trainer=trainer)
                if constant["future_events_total"]!=adaptive["future_events_total"]:
                    raise AssertionError("Target leakage or unequal comparison population")
                checkpoints.append({
                    "day":days,
                    "future_cvli":constant["future_events_total"],
                    "future_positive_bairros":constant["future_positive_bairros"],
                    "top_count":constant["top_bairros_count"],
                    "fixed":constant["territory_rank"],
                    "adaptive":adaptive["territory_rank"],
                    "recent90_baseline":constant["prior90_bairro_volume"],
                })
            experiments.append({
                "seed":int(seed),"quadrimester":period,"cutoff":decision.isoformat(),
                "events_visible_at_decision":ga["events_visible"],
                "candidate_training_gate_accepted":ga["accepted_training_gate"],
                "training_adjusted_gain":ga["adjusted_gain"],
                "mean_centroid_move_this_step_km":ga["average_movement_km"],
                "historical_reassign_fraction_this_step":ga["changed_assignment_fraction"],
                "representative_bairros_reassigned_vs_fixed":migrations,
                "checkpoint_results":checkpoints,
            })
    captures={}
    for seed in seeds:
        recs=[r for r in experiments if r["seed"]==int(seed)]
        flattened=[p for r in recs for p in r["checkpoint_results"]]
        captures[str(seed)]={
            "proposed_updates_accepted":sum(r["candidate_training_gate_accepted"] for r in recs),
            "abstentions":sum(not r["candidate_training_gate_accepted"] for r in recs),
            "mean_capture_at20_fixed":round(float(np.mean([
               v["fixed"]["capture_future_events_top20pct"] for v in flattened])),5),
            "mean_capture_at20_adaptive":round(float(np.mean([
               v["adaptive"]["capture_future_events_top20pct"] for v in flattened])),5),
            "mean_capture_at20_recent90":round(float(np.mean([
               v["recent90_baseline"]["capture_future_events_top20pct"] for v in flattened])),5),
            "mean_roc_auc_fixed":round(float(np.mean([
               v["fixed"]["roc_auc_future_any"] for v in flattened])),5),
            "mean_roc_auc_adaptive":round(float(np.mean([
               v["adaptive"]["roc_auc_future_any"] for v in flattened])),5),
        }
    result={
        "experiment":"Causal genetic geography multi-quadrimester walk-forward",
        "source_sha256":fingerprint,
        "source_cvli_events_used":len(events),
        "development":DEVELOPMENT,
        "fixed_reference":"KMeans35 (2023-2024), not thesis ARTE and not fully reconciled 2022",
        "seeds":[int(x) for x in seeds],
        "checkpoints":list(CHECKPOINTS),
        "common_external_target":"CVLI observed AFTER checkpoint until B end, by same 121 official Fortaleza bairros",
        "score":"Region current-period rank using only events up to checkpoint; bairro past90 breaks ties",
        "top20":int(np.ceil(len(bairros)*TOP_FRACTION)),
        "GA_training_gate_min_gain":ga_threshold,
        "windows":len(CALENDAR),
        "rows":experiments,
        "summaries_by_seed":captures,
        "status":"EXPLORATORY_NOT_INDEPENDENT_VALIDATION",
        "limitations":[
            "2022 canonical development missing; historical 2025/2026 repeatedly inspected in past.",
            "Same 121 bairro future events enable arm comparison but not independent generalization claim.",
            "Only Fortaleza; no RMF/interior; CVP excluded because source incomplete.",
            "Source missing August and September 2026 so only complete quadrimesters through Apr 2026.",
            "This evaluates future event concentration, not calibrated probability of territorial regime transition.",
            "No test data used to accept an earlier GA geometry; training-gate updates still require prospective validation.",
            "No production activation, DB writes, Telegram or screenshot publishing.",
        ],
    }
    if save:
        output=Path(output)
        output.parent.mkdir(parents=True,exist_ok=True)
        output.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf8")
    return result


if __name__=="__main__":
    r=study(save=True)
    print(json.dumps({"summary":r["summaries_by_seed"],"windows":r["windows"],
                      "source_events":r["source_cvli_events_used"],
                      "status":r["status"]},ensure_ascii=False,indent=2))
