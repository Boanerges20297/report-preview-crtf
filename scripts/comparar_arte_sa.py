"""ARTE simulated annealing vs KMeans35: audit 2023-24 -> 2025.

Uses 500 official SA iterations, but *not* the canonical 2022-24 source,
which is missing from the SSPDS provenance set. Research-only diagnostics:
development-year inertia, 2025 holdout inertia, D60 AUC and stability.
No probability of absolute crime risk is inferred or published.
"""
from __future__ import annotations

from dataclasses import asdict,replace
from pathlib import Path
from hashlib import sha256
import json
import sys
import time

import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.crtf.arte.trainer import ARTETrainer
from src.crtf.arte.operational import ARTEOperationalTrainer
from src.crtf.arte.config import ARTEConfig
from src.crtf.arte.geometry import ARTEGeometry
from src.crtf.arte.crosswalk import build_crosswalk
from src.crtf.boundary import load_fortaleza_boundary
from scripts.avaliar_ga_walkforward import SOURCE

OUT=ROOT/"data/runtime/research/arte_sa_2023_2025_comparison.json"


def compare(*,source=SOURCE,seed=42,iterations=500,save=False,out=OUT):
    source=Path(source)
    signature=sha256(source.read_bytes()).hexdigest()
    config=ARTEConfig(k=35,seed=seed,
        kmeans_n_init=10,
        development_start_year=2023,development_end_year=2024,
        evaluation_year=2025,annealing_iterations=iterations)
    trainer=ARTETrainer(config)
    # Use exactly the operational, within-municipal-boundary CVLI events
    # used by the GA / common-target evaluation. A raw Fortaleza record
    # can still have coordinates outside the official municipal polygon.
    frame=ARTEOperationalTrainer(config).load_events_csv(source)
    boundary=load_fortaleza_boundary()
    initial=trainer.initialize_kmeans(frame)
    fixed=ARTEGeometry.from_centroids(initial,geometry_version=f"KMeans35_{seed}",
        config=config,study_boundary_geojson=boundary)
    start=time.perf_counter()
    sa=trainer.fit(frame,geometry_version=f"ARTE_SA_{seed}_{iterations}_experimental",
                   study_boundary_geojson=boundary)
    duration=time.perf_counter()-start
    development=trainer._development_frame(frame)
    objective_initial=trainer._evaluate_centroids(development,initial)
    objective_final=trainer._evaluate_centroids(
        development,np.asarray(sa.geometry.centroids))
    overlap=build_crosswalk(fixed,sa.geometry,event_points=
        development[["lon","lat"]].to_numpy())
    result={
       "experiment":"ARTE Simulated Annealing vs frozen KMeans35",
       "source_sha256":signature,
       "source_2022_complete":False,
       "development_years":[2023,2024],
       "evaluated_year":2025,
       "seed":seed,"sa_iterations":iterations,
       "elapsed_sec":round(duration,3),
       "development_size":len(development),
       "ga_involved":False,
       "objective_fixed":round(objective_initial.score,6),
       "objective_sa":round(objective_final.score,6),
       "training_inertia_2024":{
           "kmeans":trainer.evaluate_year(frame,fixed,2024)["inertia"],
           "sa":trainer.evaluate_year(frame,sa.geometry,2024)["inertia"],
       },
       "heldout_2025":{
           "kmeans":trainer.evaluate_year(frame,fixed,2025),
           "sa":trainer.evaluate_year(frame,sa.geometry,2025),
       },
       "spatial_crosswalk":{
          "area_changed_percent":round(overlap.area_changed_fraction*100,4),
          "training_events_reassigned_percent":round(overlap.event_changed_fraction*100,4),
          "same_id_area_retained_percent":round(overlap.diagonal_old_retention*100,4),
       },
       "moves_accepted":sa.accepted_moves,
       "moves_improving_best":sa.improving_moves,
       "status":"EXPLORATORY_INCOMPLETE_2022_NOT_CANONICAL",
       "limitations":[
           "Do not call this reproduction of the 2022-24 canonical thesis ARTE.",
           "2025 previously inspected; not independent blind testing.",
           "Training 2024 inertia is different from 2025 holdout inertia.",
           "Only one seed cannot support R4 correlation or broader generalization.",
           "CVP not included, no future probabilities calibrated.",
           "No ARTE registry update, external export, MySQL write or Git publication."
       ]
    }
    if save:
        out=Path(out)
        out.parent.mkdir(parents=True,exist_ok=True)
        out.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf8")
    return result


if __name__=="__main__":
    d=compare(save=True)
    print(json.dumps(d,ensure_ascii=False,indent=2))
