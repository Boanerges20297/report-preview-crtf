"""Independent spatial migration audit for successive GA geometries.

Uses exactly the same frozen policy/causal cutoffs as
scripts/avaliar_ga_walkforward.py, never fits on future events.
Every transition is measured against the official, common Fortaleza
boundary using the CRTF geometry engine and the crosswalk module.

Read-only source. Writes only private, ignored research audit JSON.
"""
from __future__ import annotations

import json
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

from scripts.avaliar_ga_walkforward import (CALENDAR,CONFIG,SEEDS,SOURCE,
                                             build_fixed_reference)
from src.crtf.arte.adaptive_ga import GAPolicy,propose_adaptive_ga
from src.crtf.arte.geometry import ARTEGeometry
from src.crtf.arte.crosswalk import build_crosswalk
from src.crtf.arte.operational import ARTEOperationalTrainer
from src.crtf.boundary import load_fortaleza_boundary

OUT=ROOT/"data/runtime/research/ga_crosswalk_2025_2026.json"


def analyze(*,source=SOURCE,seeds=SEEDS,save=False,output=OUT):
    source=Path(source)
    fingerprint=sha256(source.read_bytes()).hexdigest()
    engine=ARTEOperationalTrainer(CONFIG)
    events=engine.load_events_csv(source)
    boundary=load_fortaleza_boundary()
    initial=build_fixed_reference(events,boundary)
    results=[]
    for seed in seeds:
        previous_centroids=initial.copy()
        previous_version="base-KMeans35-dev2023-2024"
        policy=GAPolicy(seed=int(seed),population=8,generations=4,elite=2,
                        max_shift_km=.8,mutation_sd_km=.24,
                        max_reassignment_fraction=.15,move_penalty=.02,
                        relabel_penalty=.03,min_adjusted_gain=.005)
        for label,start,end in CALENDAR:
            end_known=pd.Timestamp(start)-pd.Timedelta(microseconds=1)
            observed=events.loc[events.event_time<=end_known]
            proposal=propose_adaptive_ga(events,previous_centroids,
                       boundary,cutoff=end_known,policy=policy,config=CONFIG)
            adapted=proposal["geometry_proposal"]
            next_version=f"GA_seed{seed}_{label}" if proposal["accepted_training_gate"] else previous_version
            previous=ARTEGeometry.from_centroids(
                previous_centroids,geometry_version=previous_version,config=CONFIG,
                study_boundary_geojson=boundary)
            following=ARTEGeometry.from_centroids(
                adapted,geometry_version=next_version,config=CONFIG,
                study_boundary_geojson=boundary)
            cross=build_crosswalk(previous,following,
                   event_points=observed[["lon","lat"]].to_numpy(dtype=float))
            step={
                "seed":int(seed),"quadrimester":label,
                "decision":end_known.isoformat(),
                "events_available_at_decision":len(observed),
                "train_gate_accepted":proposal["accepted_training_gate"],
                "training_adjusted_gain":proposal["adjusted_gain"],
                "old_version":previous_version,"new_version":next_version,
                "changed_study_area_fraction":round(cross.area_changed_fraction,7),
                "previous_territory_same_id_area_retained":round(cross.diagonal_old_retention,7),
                "past_event_reassignment_fraction":round(cross.event_changed_fraction,7),
                "overlap_edges":len(cross.to_dict()["overlap_edges"]),
                "max_from_old_area_share_to_different_id":round(float(
                    max((float(cross.old_to_new_area_fraction[i,j])
                          for i in range(CONFIG.k) for j in range(CONFIG.k)
                          if i!=j),default=0.)),7),
            }
            results.append(step)
            previous_centroids=adapted.copy()
            previous_version=next_version
    summary={}
    for seed in seeds:
        items=[r for r in results if r["seed"]==int(seed)]
        summary[str(seed)]={
            "updates":sum(r["train_gate_accepted"] for r in items),
            "abstentions":sum(not r["train_gate_accepted"] for r in items),
            "mean_changed_area_percent":round(
                np.mean([r["changed_study_area_fraction"] for r in items])*100,4),
            "max_changed_area_percent":round(
                max(r["changed_study_area_fraction"] for r in items)*100,4),
            "mean_event_reassignment_percent":round(
                np.mean([r["past_event_reassignment_fraction"] for r in items])*100,4)
        }
    report={
      "study":"CRTF GA evolution spatial crosswalk; source/target 35 areas",
      "schema":"crtf-spatial-crosswalk-research-v1",
      "source_sha256":fingerprint,
      "study_area":"IBGE Fortaleza polygon; share measured by geodetic overlay/projected EPSG:31984 area",
      "periods":[r[0] for r in CALENDAR],
      "seeds":list(seeds),
      "summary":summary,"rows":results,
      "scientific_status":"RESEARCH_ONLY_NO_VALIDATED_GAIN",
      "limitations":[
        "Event reassignment is not observed criminal displacement.",
        "Only cases known at decision cutoff used to compute area-event transition.",
        "Data 2022 missing; ARTE SA dissertation original not replicated here.",
        "KMeans35 initial geometry from 2023-24; revisions not valid as causal prediction.",
        "No effect of historical boundary change on crime burden has been estimated yet.",
        "No registry snapshot activated and no data published.",
      ],
    }
    if save:
        output=Path(output)
        output.parent.mkdir(parents=True,exist_ok=True)
        output.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    return report


if __name__=="__main__":
    result=analyze(save=True)
    print(json.dumps({"summary":result["summary"],"status":result["scientific_status"]},
                     ensure_ascii=False,indent=2))
