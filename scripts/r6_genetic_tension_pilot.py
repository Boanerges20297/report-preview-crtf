"""R6 pilot: genetic tessellation fitness = concentration + historical tension.

This is a TRAINING-only bridge to LambdaRank, not a trained ranker or a
claim of prediction. No active registry updates or CVLI forecast output.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from shapely.geometry import shape

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.avaliar_ga_walkforward import SOURCE
from src.crtf.arte.adaptive_ga import GAPolicy,propose_adaptive_ga
from src.crtf.arte.config import ARTEConfig
from src.crtf.arte.operational import ARTEOperationalTrainer
from src.crtf.arte.tension_objective import TensionObjective
from src.crtf.boundary import load_fortaleza_boundary

OUTPUT=ROOT/"data/runtime/research/r6_tension_ga_pilot.json"


def study(*,seed=42,population=8,generations=3,save=False):
    if population<4 or generations<1:
        raise ValueError("Invalid genetic budget")
    if not SOURCE.is_file():
        raise FileNotFoundError("Verified SSPDS event source missing")
    loader=ARTEOperationalTrainer(ARTEConfig())
    events=loader.load_events_csv(SOURCE)
    observed_counts=events.groupby("year").size().to_dict()
    if observed_counts!={2023:737,2024:834,2025:743,2026:168}:
        raise ValueError("Official data source differs; reconcile before research")
    cutoff=pd.Timestamp("2024-12-31T23:59:59")
    development=events.loc[events.event_time.le(cutoff)].copy()
    if set(development.year.unique())!={2023,2024}:
        raise ValueError("Pilot must exclude 2022 and all future years")
    boundary=load_fortaleza_boundary()
    cfg=ARTEConfig(k=35,seed=42,kmeans_n_init=10,
                   development_start_year=2023,development_end_year=2024,
                   evaluation_year=2025)
    anchor=KMeans(n_clusters=35,random_state=42,n_init=10).fit(
        development[["lon","lat"]].to_numpy(dtype=float)).cluster_centers_
    anchor=ARTEOperationalTrainer._centroids_inside_boundary(
        anchor,development[["lon","lat"]].to_numpy(dtype=float),shape(boundary))
    obj=TensionObjective(development,cutoff,boundary,cfg,windows=10,window_days=60)
    control=obj.diagnostics(anchor)
    policy=GAPolicy(seed=int(seed),population=population,generations=generations,
                    elite=2,max_shift_km=.8,mutation_sd_km=.24,
                    max_reassignment_fraction=.15,move_penalty=.02,
                    relabel_penalty=.03,min_adjusted_gain=.005)
    result=propose_adaptive_ga(
        development,anchor,boundary,cutoff=cutoff,policy=policy,
        config=cfg,fitness=obj)
    proposed=obj.diagnostics(result["geometry_proposal"])
    output={
        "schema":"crtf-r6-genetic-tension-fitness-v1",
        "status":"RESEARCH_PILOT_TRAIN_ONLY_NOT_RANKER_NOT_OPERATIONAL",
        "source_2023_2024_verified_sha256":sha256(SOURCE.read_bytes()).hexdigest(),
        "training_cutoff":cutoff.isoformat(),
        "training_cvli_events":len(development),
        "genetic_seed":int(seed),
        "genetic_population":population,"genetic_generations":generations,
        "baseline_training":control,
        "chosen_training":proposed,
        "ga_gate_accepted":bool(result["accepted_training_gate"]),
        "ga_adjusted_gain":float(result["adjusted_gain"]),
        "average_centroid_movement_km":float(result["average_movement_km"]),
        "reassigned_event_fraction":float(result["changed_assignment_fraction"]),
        "training_only":True,
        "ranker_fit":False,
        "future_cvli_used_for_fitness":False,
        "2025_scored":False,
        "2026_scored":False,
        "2027_holdout_untouched":True,
        "publication_allowed":False,
        "limitations":[
            "Training-only proxy tests geometry ability to separate historic changes, not forecast skills.",
            "Regional ranking labels inside the fitness are historical relative redistributions.",
            "Data 2023-2024 only; 2022 candidate excluded and 2025/2026 unused.",
            "Need independently train and test LambdaRank on genuine external bairros and future outcomes.",
            "A successful training gate does NOT justify publishing scores or geometry."]}
    if save:
        OUTPUT.parent.mkdir(parents=True,exist_ok=True)
        OUTPUT.write_text(json.dumps(output,ensure_ascii=False,indent=2),encoding="utf8")
    return output


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--seed",type=int,default=42)
    ap.add_argument("--generations",type=int,default=3)
    ap.add_argument("--population",type=int,default=8)
    ap.add_argument("--save-research",action="store_true")
    a=ap.parse_args()
    print(json.dumps(study(seed=a.seed,generations=a.generations,
                           population=a.population,save=a.save_research),
                     ensure_ascii=False,indent=2))
