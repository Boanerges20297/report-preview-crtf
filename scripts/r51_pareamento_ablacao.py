"""R5.1 -- training-only matched spatial nulls and genuine temporal ablation.

Matched nulls start from independent spatial KMeans, never from SA centers.
Selection uses ONLY 2022-24 training area and aggregate event support
distributions; NO 2025/26 labels/scores are inspected before selection.
Ablation removes second historical lag, not just a redundant delta.
Research only. No MySQL, API, active geometry, screenshot or Git remote.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import linear_sum_assignment
from shapely.geometry import Point, shape

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.r4_2022_candidate_placebos import SEEDS, load_research_cohort
from scripts.r4_area_suporte_bairros import area_support_signature
from scripts.r5_independent_transitions import (
    YEARS, direct_period_history, projected_period_history,
    independent_kmeans_centroids, feature_target, score_binary,
    transition_labels)
from scripts.sspds.neighborhoods import official_bairros
from src.crtf.arte.bairro_crosswalk import build_bairro_crosswalk
from src.crtf.arte.config import ARTEConfig
from src.crtf.arte.geometry import ARTEGeometry
from src.crtf.arte.trainer import ARTETrainer, _km_to_lonlat_delta
from src.crtf.boundary import load_fortaleza_boundary
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

OUT=ROOT/"data/runtime/research/r51_matched_ablation.json"
# Research protocol tolerances are declared up front, never adapted to future outcomes.
AREA_L1_LIMIT=.08
SUPPORT_L1_LIMIT=.16
WEIGHT_AREA=.5
WEIGHT_SUPPORT=.5


def spatial_signature_gap(reference, candidate):
    """L1 distance between sorted area and support shares. NO ID matching."""
    a=float(np.abs(np.sort(reference[0])-np.sort(candidate[0])).sum())
    b=float(np.abs(np.sort(reference[1])-np.sort(candidate[1])).sum())
    return a,b


def spatial_only_loss(reference, candidate):
    a,b=spatial_signature_gap(reference,candidate)
    return WEIGHT_AREA*a/AREA_L1_LIMIT+WEIGHT_SUPPORT*b/SUPPORT_L1_LIMIT


def exact_geometry(centroids, cfg, boundary, label):
    return ARTEGeometry.from_centroids(
        centroids,config=cfg,study_boundary_geojson=boundary,
        geometry_version=label)


def matched_independent_controls(development, trainer, boundary, reference_geometry,
                                 *, seed, wanted=2, starts=6, moves_per_start=24):
    """Independent KMeans starts and train-only marginal matching.

    A control is accepted ONLY if area AND support histogram L1 meet
    frozen thresholds; the reference SA is queried ONLY for marginal
    distributions. Centers cannot originate from or be pulled toward SA.
    Do not relax criteria after observing future performance.
    """
    if development.empty or not development.year.between(2022,2024).all():
        raise ValueError("Independent matching requires ONLY 2022-24")
    if starts<1 or moves_per_start<0 or wanted<1:
        raise ValueError("Invalid matching budget")
    cfg=trainer.config
    reference_sig=area_support_signature(reference_geometry,development,trainer)
    city=shape(boundary)
    rng=np.random.default_rng(int(seed)+5102026)
    results=[]
    best_gap=None
    candidates_evaluated=0
    failures=0
    for start in range(starts):
        km_seed=500_000+int(seed)*100+start
        init=independent_kmeans_centroids(development,seed=km_seed,k=cfg.k)
        current=init.copy()
        def measure(centers,suffix):
            geo=exact_geometry(centers,cfg,boundary,
                               f"R51_TRAIN_MATCH_{seed}_{start}_{suffix}")
            sig=area_support_signature(geo,development,trainer)
            return geo,spatial_signature_gap(reference_sig,sig)
        try:
            current_geo,current_gap=measure(current,0)
            candidates_evaluated+=1
        except (ValueError,RuntimeError) as exc:
            failures+=1
            continue
        best_centers=current.copy()
        best_geo=current_geo
        best_score=spatial_only_loss(reference_sig,area_support_signature(current_geo,development,trainer))
        best_gaps=current_gap
        for step in range(moves_per_start):
            proposal=current.copy()
            for _ in range(int(rng.integers(1,4))):
                i=int(rng.integers(0,cfg.k))
                dist=float(rng.uniform(.15,1.2))
                angle=float(rng.uniform(0,2*np.pi))
                dx,dy=_km_to_lonlat_delta(dist,angle,float(proposal[i,1]))
                candidate_point=Point(float(proposal[i,0]+dx),float(proposal[i,1]+dy))
                if city.covers(candidate_point):
                    proposal[i]+=np.array([dx,dy])
            try:
                geo,gaps=measure(proposal,step+1)
                candidates_evaluated+=1
            except (ValueError,RuntimeError):
                failures+=1
                continue
            score=WEIGHT_AREA*gaps[0]/AREA_L1_LIMIT+WEIGHT_SUPPORT*gaps[1]/SUPPORT_L1_LIMIT
            # Training-only greedy search; NO inference about future.
            if score < best_score-1e-12:
                best_score=score
                best_geo=geo
                best_gaps=gaps
                best_centers=proposal.copy()
                current=proposal
        if best_gap is None or sum(best_gaps)<sum(best_gap):
            best_gap=best_gaps
        area_l1,support_l1=best_gaps
        if area_l1<=AREA_L1_LIMIT and support_l1<=SUPPORT_L1_LIMIT:
            # Different IDs and distributions: centroid distance not used
            # in acceptance, but diagnostic rejects literal SA clones.
            s=np.asarray(reference_geometry.centroids)
            n=np.asarray(best_centers)
            delta=np.sqrt(((n[:,None,:]-s[None,:,:])**2).sum(axis=2))
            ri,ci=linear_sum_assignment(delta)
            separation_km=float(np.mean(delta[ri,ci])*110.5)
            if separation_km<.005:
                raise ValueError("Independent null unexpectedly duplicates SA")
            results.append({
                "geometry":best_geo,
                "source_kmeans_seed":km_seed,
                "training_area_sorted_L1":round(area_l1,6),
                "training_support_sorted_L1":round(support_l1,6),
                "center_assignment_distance_km":round(separation_km,4)})
        if len(results)>=wanted:
            break
    audit={
        "requested":wanted,"accepted":len(results),
        "starts_examined":start+1,"candidates_evaluated":candidates_evaluated,
        "invalid_candidates":failures,
        "closest_training_gaps":([round(v,6) for v in best_gap] if best_gap else None),
        "comparison_permitted":len(results)>=wanted,
    }
    return results,audit


def historical_columns(geometry_features, history_mode):
    """History ablation is information-removing, unlike dropping x_t-x_(t-1)
    while preserving both x_t and x_(t-1) (algebraic redundancy).
    """
    if history_mode=="two_lags":
        return tuple(range(10 if geometry_features else 7))
    if history_mode=="one_lag":
        return (1,3,5,6,8) if geometry_features else (1,3,5,6)
    raise ValueError("Unknown history mode")


def paired_temporal_ablation(direct, regions=None, *, mode="two_lags"):
    geom=regions is not None
    cols=historical_columns(geom,mode)
    xt,yt,_=feature_target(direct,regions,target_year=2024)
    if np.unique(yt).size!=2:
        raise ValueError("No training class diversity")
    model=make_pipeline(StandardScaler(),
                        LogisticRegression(C=1.0,max_iter=500,random_state=0))
    model.fit(xt[:,cols],yt)
    output={}
    for year,quarters,name in ((2025,(1,2,3),"2025"),(2026,(1,),"2026B1")):
        x,y,prior=feature_target(direct,regions,target_year=year,quarters=quarters)
        p=model.predict_proba(x[:,cols])[:,1]
        state=transition_labels(prior,y)
        h=~prior
        c=prior
        output[name]={
            "critical":score_binary(y,p),
            "heating":score_binary(y[h],p[h]),
            "cooling":score_binary(1-y[c],1-p[c]),
            "transition_counts":{key:int((state==i).sum())
                                 for i,key in enumerate(
                                    ("stable_low","heating","consolidated","cooling"))}}
    return output


def evaluate_r51(*, seeds=SEEDS, iterations=500, wanted=2, starts=6,
                 moves_per_start=24, save=False):
    if not seeds or len(set(seeds))!=len(seeds):
        raise ValueError("Unique seed list required")
    events,source=load_research_cohort()
    development=events.loc[events.year.between(2022,2024)].copy()
    boundary=load_fortaleza_boundary()
    names,codes,polygons,_=official_bairros()
    bairros=list(zip(codes,names,polygons))
    output=[]
    for seed in seeds:
        cfg=ARTEConfig(k=35,seed=int(seed),kmeans_n_init=10,
                       development_start_year=2022,development_end_year=2024,
                       evaluation_year=2025,annealing_iterations=iterations)
        trainer=ARTETrainer(cfg)
        sa=trainer.fit(events,study_boundary_geojson=boundary,
                       geometry_version=f"R51_ARTE_{seed}").geometry
        eligible=build_bairro_crosswalk(sa,bairros).bairro_coverage_fraction>=.98
        if int(eligible.sum())!=120:
            raise ValueError("Unexpected official bairro mask")
        controls,match=matched_independent_controls(
            development,trainer,boundary,sa,seed=seed,
            wanted=wanted,starts=starts,moves_per_start=moves_per_start)
        # Fail closed: do not evaluate unconstrained controls as "matched".
        if not match["comparison_permitted"]:
            print(f"SEED {seed}: only {match['accepted']}/{wanted} eligible controls; "
                  "paired spatial comparison BLOCKED",flush=True)
        else:
            print(f"SEED {seed}: {match['accepted']}/{wanted} "
                  f"eligible controls over {match['candidates_evaluated']} "
                  "training-only proposals",flush=True)
        direct=direct_period_history(events,bairros,coverage=eligible)
        baseline={mode:paired_temporal_ablation(direct,mode=mode)
                  for mode in ("one_lag","two_lags")}
        sa_history=projected_period_history(events,sa,bairros,coverage=eligible)
        sa_scores={mode:paired_temporal_ablation(direct,sa_history,mode=mode)
                   for mode in ("one_lag","two_lags")}
        results=[]
        if match["comparison_permitted"]:
            for null in controls:
                values=projected_period_history(
                    events,null["geometry"],bairros,coverage=eligible)
                scores={mode:paired_temporal_ablation(direct,values,mode=mode)
                        for mode in ("one_lag","two_lags")}
                results.append({**{k:v for k,v in null.items() if k!="geometry"},
                                "scores":scores})
        output.append({"seed":int(seed),"match_audit":match,
                       "baseline":baseline,"sa":sa_scores,
                       "matched_nulls":results})
        for mode in ("one_lag","two_lags"):
            value=sa_scores[mode]["2025"]["critical"]["brier"]
            basic=baseline[mode]["2025"]["critical"]["brier"]
            line=f" {mode}: bairro={basic:.6f} SA={value:.6f}"
            if results:
                values=[r["scores"][mode]["2025"]["critical"]["brier"] for r in results]
                line+=f" matched mean={np.mean(values):.6f} SA-wins={sum(value<v for v in values)}/{len(values)}"
            print(f"SEED {seed}"+line,flush=True)
    finished={
        "status":"R51_EXPLORATORY_MATCHED_TRAIN_ONLY_NO_BLIND_HOLDOUT",
        "source":source,
        "settings":{"seeds":list(map(int,seeds)),"sa_iterations":iterations,
                    "wanted_controls_per_seed":wanted,
                    "kmeans_starts_per_seed":starts,
                    "spatial_greedy_moves_per_start":moves_per_start,
                    "area_sorted_L1_max":AREA_L1_LIMIT,
                    "support_sorted_L1_max":SUPPORT_L1_LIMIT,
                    "eligible_bairros":120,
                    "selection_uses_future":False,
                    "control_start":"KMeans n_init=1 spatial 2022-24 ONLY",
                    "control_fit":"training area/support marginals ONLY; neither ARTE centroid geometry nor temporal fitness",
                    "ablation":"one_lag = current historical year only; two_lags = previous and current historical years + delta",
                    "training_label_year":2024,
                    "evaluation_years":["2025","2026B1 sensitivity"]},
        "results":output,
        "limitations":[
            "Candidate 2022 lacks official JSON event-level provenance.",
            "2025 and 2026 have already been inspected in earlier studies: NOT blind holdout.",
            "Sorted marginal matching is NOT spatial adjacency/topological matching.",
            "Controls condition on ARTE training area/support histograms; not wholly independent of ARTE summary information.",
            "Region centroids differ: matching tolerances do NOT guarantee equal locations or spatial support.",
            "Seeds and bairro quadrimesters are NOT independent samples.",
            "Relative P75 labels are NOT calibrated probabilities of CVLI.",
            "Paired comparison blocked on any seed without required matched controls."],
        "publication_allowed":False}
    if save:
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(finished,ensure_ascii=False,indent=2),encoding="utf8")
    return finished


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--seeds",nargs="+",type=int,default=list(SEEDS))
    ap.add_argument("--iterations",type=int,default=500)
    ap.add_argument("--wanted",type=int,default=2)
    ap.add_argument("--starts",type=int,default=6)
    ap.add_argument("--moves",type=int,default=24)
    ap.add_argument("--save-research",action="store_true")
    x=ap.parse_args()
    result=evaluate_r51(seeds=x.seeds,iterations=x.iterations,
                        wanted=x.wanted,starts=x.starts,
                        moves_per_start=x.moves,save=x.save_research)
    print(json.dumps({"status":result["status"],
                     "accepted_total":sum(r["match_audit"]["accepted"] for r in result["results"]),
                     "matched_seeds":sum(r["match_audit"]["comparison_permitted"] for r in result["results"]),
                     "publication_allowed":result["publication_allowed"]}))
