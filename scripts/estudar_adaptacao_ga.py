"""Single preregistered exploratory CRTF geometry-adaptation experiment.

Development: Jan 2023-Dec 2024 SSPDS provenance-matched CVLI.
Adaptation information: through Aug 31 2025, no later.
Future diagnostic: 2025Q3 (Sep-Dec) D60 vs D120.
Both arms use their own geometry when defining regional critical-state
targets, so their AUC/Capture comparisons are exploratory, NOT an
independent proof of superior crime-risk forecasting.
No ARTE registry writes, MySQL writes, screenshot or Telegram sends.
"""
from __future__ import annotations

from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
import sys
import time

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import roc_auc_score
from shapely.geometry import shape

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.crtf.arte.adaptive_ga import GAPolicy,propose_adaptive_ga
from src.crtf.arte.config import ARTEConfig
from src.crtf.arte.operational import ARTEOperationalTrainer
from src.crtf.boundary import load_fortaleza_boundary
from src.crtf.state_engine import StateEngine

DEFAULT_SOURCE=ROOT/"data/raw/sspds_cvli_cvp_verificados.csv"
OUT=ROOT/"data/runtime/research/adaptive_ga_pilot_2025q3.json"
CUTOFF=pd.Timestamp("2025-08-31 23:59:59")
D60_END=pd.Timestamp("2025-10-30 23:59:59")
Q3_END=pd.Timestamp("2025-12-31 23:59:59")
TRAIN_END=pd.Timestamp("2024-12-31 23:59:59")


def score_d60_against_final(events,centroids,threshold=.75):
    """Later observation is exclusively read in evaluation, never adaptation."""
    frame=events.loc[(events.event_time>=pd.Timestamp("2025-09-01"))&
                     (events.event_time<=Q3_END)].copy()
    earlier=frame.loc[frame.event_time<=D60_END]
    n=len(centroids)
    if frame.empty or earlier.empty:
        raise ValueError("Insufficient future evaluation observations")
    trainer=ARTEOperationalTrainer(ARTEConfig(k=n,critical_threshold=threshold))
    def distribution(rows):
        labels=trainer._assign(rows[["lon","lat"]].to_numpy(),centroids)
        values=np.bincount(labels,minlength=n).astype(float)
        return StateEngine.percentile_ranks({f"A{i+1:02d}":x for i,x in enumerate(values)})
    early_ranks=distribution(earlier)
    final_ranks=distribution(frame)
    ids=sorted(early_ranks)
    y=np.array([1 if final_ranks[t]>=threshold else 0 for t in ids])
    x=np.array([early_ranks[t] for t in ids])
    auc=float(roc_auc_score(y,x)) if len(np.unique(y))==2 else None
    order=np.argsort(-x,kind="stable")
    top_n=int(np.ceil(n*.2))
    hits=int(y[order[:top_n]].sum())
    positives=int(y.sum())
    return {
        "future_quadrimester":"2025Q3",
        "checkpoint":"2025Q3 D60",
        "label":"Observed critical territorial rank at D120 (not future CVLI probability)",
        "territories":n,
        "events_observed_by_d60":len(earlier),
        "events_observed_at_d120":len(frame),
        "positive_territories":positives,
        "auc_d60_final_own_geometry":round(auc,5) if auc is not None else None,
        "capture_at_20pct":round(hits/positives,5) if positives else None,
        "hits_top_20pct":hits,
    }


def run(source=DEFAULT_SOURCE,*,out=OUT,generations=4,population=8,save=True):
    source=Path(source)
    if not source.is_file():
        raise FileNotFoundError(f"Validated source missing: {source}")
    raw=source.read_bytes()
    source_hash=sha256(raw).hexdigest()
    config=ARTEConfig(k=35,kmeans_n_init=10,seed=42,
                      development_start_year=2023,development_end_year=2024,
                      evaluation_year=2025)
    t=ARTEOperationalTrainer(config)
    events=t.load_events_csv(source)
    train=events.loc[(events.event_time>=pd.Timestamp("2023-01-01"))&
                     (events.event_time<=TRAIN_END)].copy()
    if len(train)<500 or len(events.loc[events.event_time<=CUTOFF])<500:
        raise ValueError("Insufficient real CVLI event history")
    baseline=KMeans(n_clusters=35,random_state=42,n_init=10).fit(
        train[["lon","lat"]].to_numpy()
    ).cluster_centers_
    city_boundary=load_fortaleza_boundary()
    baseline=ARTEOperationalTrainer._centroids_inside_boundary(
        baseline,train[["lon","lat"]].to_numpy(),shape(city_boundary)
    )
    future_days=events.loc[events.event_time>CUTOFF]
    if len(future_days)==0:
        raise ValueError("Independent future test period unavailable")
    policy=GAPolicy(population=population,generations=generations,
                    max_shift_km=.8,mutation_sd_km=.24,
                    max_reassignment_fraction=.15,
                    move_penalty=.02,relabel_penalty=.03,
                    min_adjusted_gain=.005,seed=42)
    start=time.monotonic()
    evolution=propose_adaptive_ga(events,baseline,city_boundary,
                                  cutoff=CUTOFF,config=config,policy=policy)
    adapted=evolution["geometry_proposal"]
    baseline_eval=score_d60_against_final(events,baseline)
    ga_eval=score_d60_against_final(events,adapted)
    result={
       "experiment":"CRTF genetic adaptation vs fixed-KMeans baseline (exploratory)",
       "method":"Genetic search of ARTE's observed-state temporal objective + churn penalties",
       "data_source_sha256":source_hash,
       "development_data_start":"2023-01-01",
       "development_data_end":"2024-12-31",
       "missing_canonical_2022":True,
       "adaptation_cutoff":CUTOFF.isoformat(),
       "training_visible_count":evolution["events_visible"],
       "fitness_evaluations_only_prior_to_cutoff":True,
       "reference_geometry":"fixed KMeans-35 fitted 2023–2024, not frozen dissertation ARTE",
       "ga_policy":asdict(policy),
       "accepted_by_training_gate":evolution["accepted_training_gate"],
       "training_fitness_baseline":evolution["baseline_training_score"],
       "training_fitness_candidate":evolution["candidate_training_score"],
       "training_adjusted_gain":evolution["adjusted_gain"],
       "mean_centroid_movement_km":evolution["average_movement_km"],
       "historical_event_reassignment":evolution["changed_assignment_fraction"],
       "time_seconds":round(time.monotonic()-start,2),
       "forward_exploratory_diagnostic":{
           "fixed":baseline_eval,
           "genetic_adaptive":ga_eval,
       },
       "scientific_status":"UNVALIDATED_EXPLORATORY",
       "limitations":[
          "Cannot compare AUC across regionalizations as identical target labels.",
          "D60 counts of Sep-Oct are evaluation inputs only, after adaptation cutoff.",
          "2025 has already been inspected in earlier studies; not a pristine holdout.",
          "No training data from canonical 2022 series; not a replication of dissertation.",
          "Only one checkpoint. No claim of generalized predictive gain.",
          "No operational registry mutation, screenshot publication, or Telegram send.",
       ]
    }
    if save:
        Path(out).parent.mkdir(parents=True,exist_ok=True)
        Path(out).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf8")
        # Research artifact only. It is NOT a registry snapshot or active map.
        draft={
          "status":"RESEARCH_CANDIDATE_NEVER_ACTIVATED",
          "source_fingerprint_sha256":source_hash,
          "decision_cutoff":CUTOFF.isoformat(),
          "prior_geometry_centroids_sha256":sha256(baseline.tobytes()).hexdigest(),
          "candidate_geometry_centroids_sha256":sha256(adapted.tobytes()).hexdigest(),
          "training_gate_accepted":evolution["accepted_training_gate"],
          "independent_forecasting_validation_passed":False,
          "production_eligible":False,
          "prior_centroids_lon_lat":baseline.tolist(),
          "candidate_centroids_lon_lat":adapted.tolist(),
          "limitations":result["limitations"],
        }
        Path(out).with_name("adaptive_ga_proposal_2025q3.json").write_text(
          json.dumps(draft,ensure_ascii=False,indent=2),encoding="utf8"
        )
    return result


if __name__=="__main__":
    print(json.dumps(run(),ensure_ascii=False,indent=2))
