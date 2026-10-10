"""CRTF R5.2 -- train-only common-support/geometry-feasibility audit.

Generate multiple spatial-only control families, starting WITHOUT SA centers
or temporal objectives. Compare immutable area/support signatures of 2022-24.
Training-only marginal matching is reported separately from truly unconditioned
spatial controls. No future outcomes, event exports, publication or DB writes.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from pyproj import Transformer
from scipy.optimize import linear_sum_assignment
from shapely.geometry import Point, shape
from sklearn.cluster import KMeans

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.r4_2022_candidate_placebos import SEEDS, load_research_cohort
from scripts.r4_area_suporte_bairros import area_support_signature
from scripts.r51_pareamento_ablacao import (
    AREA_L1_LIMIT, SUPPORT_L1_LIMIT, spatial_signature_gap)
from src.crtf.arte.config import ARTEConfig
from src.crtf.arte.geometry import ARTEGeometry
from src.crtf.arte.trainer import ARTETrainer, _km_to_lonlat_delta
from src.crtf.boundary import load_fortaleza_boundary

OUTPUT=ROOT/"data/runtime/research/r52_spatial_overlap_feasibility.json"
PROJECT=Transformer.from_crs("EPSG:4326","EPSG:31984",always_xy=True)
ALPHAS=(0., .5, 1., 1.5)
GRIDS_KM=(.8,1.6)


def historical_only(frame):
    if frame.empty or not frame.year.between(2022,2024).all():
        raise ValueError("R5.2 takes ONLY 2022-24 development events")
    # Deterministic tie ordering, independent of later rows.
    return frame.sort_values(["event_time","lon","lat"],kind="mergesort").reset_index(drop=True)


def density_weights(development, grid_km, alpha):
    """Spatial-only inverse cell density; NEVER use year, class or quadrimester."""
    if grid_km<=0 or alpha<0:
        raise ValueError("Invalid spatial balancing parameters")
    coords=development[["lon","lat"]].to_numpy(dtype=float)
    east,north=PROJECT.transform(coords[:,0],coords[:,1])
    ix=np.floor(np.asarray(east)/(1000*grid_km)).astype("int64")
    iy=np.floor(np.asarray(north)/(1000*grid_km)).astype("int64")
    cells=np.column_stack([ix,iy])
    _,inverse,numbers=np.unique(cells,axis=0,return_inverse=True,return_counts=True)
    w=np.power(numbers[inverse].astype(float),-alpha)
    return w/w.mean()


def independent_spatial_centroids(dev, *, seed, alpha, grid_km, k=35):
    """KMeans with location-only weights. Does not accept SA centroid inputs."""
    if dev.empty or not dev.year.between(2022,2024).all():
        raise ValueError("Spatial initializers must be development-only")
    ordered=historical_only(dev)
    points=ordered[["lon","lat"]].to_numpy(dtype=float)
    weights=density_weights(ordered,grid_km,alpha)
    model=KMeans(n_clusters=k,random_state=int(seed),n_init=1)
    model.fit(points,sample_weight=weights)
    return np.asarray(model.cluster_centers_,dtype=float)


def uniform_city_centroids(city, *, seed,k=35):
    """Uniformly sampled mathematical tessellation independent of crime data."""
    polygon=shape(city)
    xmin,ymin,xmax,ymax=polygon.bounds
    rng=np.random.default_rng(int(seed))
    pts=[]
    for _ in range(k*2000):
        p=Point(float(rng.uniform(xmin,xmax)),float(rng.uniform(ymin,ymax)))
        if polygon.covers(p):
            pts.append((p.x,p.y))
            if len(pts)>=k:
                return np.asarray(pts,dtype=float)
    raise RuntimeError("Unable to sample municipal polygon")


def fit_signature(centers, cfg, boundary, dev, trainer, *, version):
    geometry=ARTEGeometry.from_centroids(
        centers,geometry_version=version,config=cfg,
        study_boundary_geojson=boundary)
    signature=area_support_signature(geometry,dev,trainer)
    return geometry,signature


def diagnostic_agreement(reference, candidate):
    """Permutation-invariant training event assignment agreement and distance."""
    ref=np.asarray(reference[2],dtype=int)
    control=np.asarray(candidate[2],dtype=int)
    if ref.shape!=control.shape:
        raise ValueError("Mismatched development event count")
    k=max(int(ref.max()),int(control.max()))+1
    contingency=np.zeros((k,k),dtype=int)
    np.add.at(contingency,(ref,control),1)
    i,j=linear_sum_assignment(-contingency)
    return round(float(contingency[i,j].sum()/len(ref)),6)


def centroid_alignment_km(a,b):
    xa,ya=PROJECT.transform(a[:,0],a[:,1])
    xb,yb=PROJECT.transform(b[:,0],b[:,1])
    p=np.column_stack((xa,ya));q=np.column_stack((xb,yb))
    cost=np.linalg.norm(p[:,None,:]-q[None,:,:],axis=2)
    i,j=linear_sum_assignment(cost)
    return round(float(cost[i,j].mean()/1000),5)


def permitted(gaps):
    return gaps[0]<=AREA_L1_LIMIT and gaps[1]<=SUPPORT_L1_LIMIT


def weighted_gap_objective(gaps):
    # Predeclared training-only normalized objective.
    return float(gaps[0]/AREA_L1_LIMIT + gaps[1]/SUPPORT_L1_LIMIT)


def optimize_marginals(start_centers, base_geo, base_sig, dev, trainer, boundary,
                       *, seed, moves=32):
    """Condition ONLY on the SA marginal signatures, NEVER SA coordinates.

    This conditioned family cannot be called independent of ALL ARTE output;
    it is independent of the SA *centroids* and future target information.
    """
    current=np.asarray(start_centers,dtype=float).copy()
    cfg=trainer.config
    polygon=shape(boundary)
    rng=np.random.default_rng(int(seed))
    geom,sig=fit_signature(current,cfg,boundary,dev,trainer,
                           version=f"R52_MATCH_START_{seed}")
    gap=spatial_signature_gap(base_sig,sig)
    best_value=weighted_gap_objective(gap)
    attempted=0
    valid=0
    for step in range(moves):
        proposed=current.copy()
        for _ in range(int(rng.integers(1,4))):
            idx=int(rng.integers(0,len(current)))
            radius=float(rng.uniform(.1,1.6))
            angle=float(rng.uniform(0,2*np.pi))
            dx,dy=_km_to_lonlat_delta(radius,angle,float(proposed[idx,1]))
            target=Point(float(proposed[idx,0]+dx),float(proposed[idx,1]+dy))
            if polygon.covers(target):
                proposed[idx]+=np.array([dx,dy])
        attempted+=1
        try:
            newgeo,newsig=fit_signature(
                proposed,cfg,boundary,dev,trainer,
                version=f"R52_MATCH_{seed}_{step}")
        except (ValueError,RuntimeError):
            continue
        valid+=1
        candidate_gap=spatial_signature_gap(base_sig,newsig)
        value=weighted_gap_objective(candidate_gap)
        if value<best_value-1e-12:
            current=proposed
            geom=newgeo
            sig=newsig
            gap=candidate_gap
            best_value=value
    return {
        "geometry":geom,"signature":sig,"gaps":gap,
        "attempted":attempted,"valid":valid,"accepted":permitted(gap),
        "training_assignment_agreement":diagnostic_agreement(base_sig,sig),
        "mean_matched_centroid_km":centroid_alignment_km(
            np.asarray(base_geo.centroids),np.asarray(geom.centroids))}


def audit_seed(dev,boundary, *, seed,iterations,raw_variants=2,top_starts=4,moves=32,return_geometries=False):
    dev=historical_only(dev)  # fail closed if a caller includes evaluation records
    cfg=ARTEConfig(k=35,seed=int(seed),kmeans_n_init=10,
                   development_start_year=2022,development_end_year=2024,
                   evaluation_year=2025,annealing_iterations=iterations)
    trainer=ARTETrainer(cfg)
    # Hard physical information barrier: pass ONLY development observations.
    sa=trainer.fit(dev,geometry_version=f"R52_SA_{seed}",
                   study_boundary_geojson=boundary).geometry
    ref=area_support_signature(sa,dev,trainer)
    candidate_ledger=[]
    raw_eligible_geometries=[]
    conditioned_eligible_geometries=[]
    starters=[]
    rejected=0
    for grid in GRIDS_KM:
        for alpha in ALPHAS:
            for repetition in range(raw_variants):
                null_seed=int(seed)*10000+int(grid*100)*100+int(alpha*10)*10+repetition
                centers=independent_spatial_centroids(
                    dev,seed=null_seed,alpha=alpha,grid_km=grid,k=35)
                label=f"weighted_spatial:grid{grid}:alpha{alpha}:rep{repetition}"
                starters.append((label,centers))
    # Second, genuinely data-independent generator, no temporal optimization.
    for repetition in range(raw_variants):
        null_seed=int(seed)*1000+990+repetition
        centers=uniform_city_centroids(boundary,seed=null_seed,k=35)
        starters.append((f"uniform_boundary:rep{repetition}",centers))
    for label,centers in starters:
        try:
            geo,sig=fit_signature(centers,cfg,boundary,dev,trainer,
                                  version=f"R52_START_{seed}_{len(candidate_ledger)}")
        except (ValueError,RuntimeError):
            rejected+=1
            continue
        gaps=spatial_signature_gap(ref,sig)
        if return_geometries and permitted(gaps):
            raw_eligible_geometries.append((label,geo))
        candidate_ledger.append({
            "family":label,"gap_area":round(gaps[0],6),
            "gap_support":round(gaps[1],6),
            "matching_feasible":permitted(gaps),
            "assignment_agreement":diagnostic_agreement(ref,sig),
            "centroid_alignment_km":centroid_alignment_km(
                np.asarray(sa.centroids),np.asarray(geo.centroids)),
            "score":weighted_gap_objective(gaps),
            "_start_centers":centers})
    # Training-only ranking, never select on 2025/26 performance.
    ordered=sorted(candidate_ledger,key=lambda x:x["score"])
    optimized=[]
    for i,entry in enumerate(ordered[:top_starts]):
        fit=optimize_marginals(entry["_start_centers"],sa,ref,dev,trainer,
                              boundary,seed=int(seed)*100+i,moves=moves)
        if return_geometries and fit["accepted"]:
            conditioned_eligible_geometries.append((entry["family"],fit["geometry"]))
        optimized.append({
            "from_family":entry["family"],
            "area_l1":round(fit["gaps"][0],6),
            "support_l1":round(fit["gaps"][1],6),
            "matching_feasible":fit["accepted"],
            "assignment_agreement":fit["training_assignment_agreement"],
            "centroid_alignment_km":fit["mean_matched_centroid_km"],
            "attempted":fit["attempted"],"valid":fit["valid"]})
    raw=[{k:v for k,v in x.items() if not k.startswith("_")} for x in candidate_ledger]
    raw_eligible=sum(x["matching_feasible"] for x in raw)
    tuned_eligible=sum(x["matching_feasible"] for x in optimized)
    best=ordered[0] if ordered else None
    min_area=min((x["gap_area"] for x in raw),default=None)
    min_support=min((x["gap_support"] for x in raw),default=None)
    print(f"SEED {seed}: raw={len(raw)}/{len(starters)}, raw-match={raw_eligible}, "
          f"optimized-match={tuned_eligible}/{len(optimized)}; "
          f"min raw gaps(area={min_area}, support={min_support}); "
          f"best joint="+(f"{best['gap_area']:.4f}/{best['gap_support']:.4f}" if best else "none"),
          flush=True)
    output={
        "seed":int(seed),
        "raw_attempted":len(starters),"raw_valid":len(raw),
        "raw_invalid":rejected,
        "raw_feasible":raw_eligible,
        "conditioned_feasible":tuned_eligible,
        "conditioned_attempted":sum(x["attempted"] for x in optimized),
        "best_raw_joint":{
            "area_l1":best["gap_area"],"support_l1":best["gap_support"],
            "family":best["family"]} if best else None,
        "min_raw_area_l1":min_area,
        "min_raw_support_l1":min_support,
        "raw_controls":raw,
        "conditioned_controls":optimized}
    if return_geometries:
        # In-memory only; caller MUST remove geometry objects before JSON output.
        output["_arte_geometry"]=sa
        output["_raw_eligible_geometries"]=raw_eligible_geometries
        output["_conditioned_eligible_geometries"]=conditioned_eligible_geometries
    return output


def execute(*,seeds=SEEDS,iterations=500,variants=2,top=4,moves=32,save=False):
    if not seeds or min(iterations,variants,top)<1 or moves<0:
        raise ValueError("Invalid study protocol")
    events,provenance=load_research_cohort()
    dev=historical_only(events.loc[events.year.between(2022,2024)].copy())
    boundary=load_fortaleza_boundary()
    records=[]
    for seed in seeds:
        records.append(audit_seed(dev,boundary,seed=seed,
                          iterations=iterations,raw_variants=variants,
                          top_starts=top,moves=moves))
    response={
        "schema":"crtf-r52-spatial-feasibility-v1",
        "status":"EXPLORATORY_TRAIN_ONLY_SUPPORT_AUDIT_NO_OUT_OF_SAMPLE_EVALUATION",
        "source_provenance":provenance,
        "settings":{
            "seeds":[int(s) for s in seeds],"iterations_sa":iterations,
            "k":35,"raw_variants_per_weighted_mode":variants,
            "weight_alphas":list(ALPHAS),"grid_km":list(GRIDS_KM),
            "boundary_uniform_variants":variants,
            "optimization_starts_per_seed":top,
            "optimization_moves_per_start":moves,
            "training_years":[2022,2023,2024],
            "fixed_area_l1_threshold":AREA_L1_LIMIT,
            "fixed_support_l1_threshold":SUPPORT_L1_LIMIT,
            "future_data_used_in_candidate_creation_or_selection":False},
        "aggregate":{
            "raw_generated":sum(r["raw_attempted"] for r in records),
            "raw_valid":sum(r["raw_valid"] for r in records),
            "raw_joint_feasible":sum(r["raw_feasible"] for r in records),
            "conditioned_generated":sum(r["conditioned_attempted"] for r in records),
            "conditioned_joint_feasible":sum(r["conditioned_feasible"] for r in records),
            "eligible_seeds":sum(r["conditioned_feasible"]>0 for r in records)},
        "results":records,
        "limits":[
            "2022 is aggregate-reconciled candidate WITHOUT event-level official JSON.",
            "SA references are trained on 2022-24; marginal conditioning inherits SA summary.",
            "Unconditioned families are independent of SA; matched conditioned controls are NOT fully independent.",
            "A feasible area/support histogram does NOT imply spatial position/adjacency matching.",
            "No evaluation on 2025, 2026, CVLI prediction, AUC, or operational claims.",
            "Finite random search cannot establish nonexistence or sufficient sample size.",
            "No sensitive event coordinates, identities, or individual rows exported."],
        "publication_allowed":False}
    if save:
        OUTPUT.parent.mkdir(parents=True,exist_ok=True)
        OUTPUT.write_text(json.dumps(response,ensure_ascii=False,indent=2),encoding="utf8")
    return response


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("--seeds",type=int,nargs="+",default=list(SEEDS))
    cli.add_argument("--iterations",type=int,default=500)
    cli.add_argument("--variants",type=int,default=2)
    cli.add_argument("--top",type=int,default=4)
    cli.add_argument("--moves",type=int,default=32)
    cli.add_argument("--save-research",action="store_true")
    opts=cli.parse_args()
    result=execute(seeds=opts.seeds,iterations=opts.iterations,
                   variants=opts.variants,top=opts.top,moves=opts.moves,
                   save=opts.save_research)
    print(json.dumps({"status":result["status"],
                      "aggregate":result["aggregate"],
                      "publication_allowed":result["publication_allowed"]},
                     ensure_ascii=False))
