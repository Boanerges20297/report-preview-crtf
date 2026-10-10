"""CRTF R4: training-only area/support-matched LOCAL geometric sensitivities,
and a common official-bairro overlay for observed territorial regime memory.

Caution: nearby-null geometries inherit the SA optimum. They are NOT
independent geometric nulls or a validation of predictive gain.
No MySQL, active geometry registry, PII export, screenshot or network.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd
from pyproj import Transformer
from scipy.stats import rankdata
from shapely.geometry import Point, shape
from shapely.ops import transform

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

from scripts.r4_2022_candidate_placebos import load_research_cohort, SEEDS
from scripts.sspds.neighborhoods import official_bairros, bairro_fortaleza
from src.crtf.arte.bairro_crosswalk import build_bairro_crosswalk
from src.crtf.arte.config import ARTEConfig
from src.crtf.arte.geometry import ARTEGeometry
from src.crtf.arte.trainer import ARTETrainer, _km_to_lonlat_delta
from src.crtf.boundary import load_fortaleza_boundary
from src.crtf.state_engine import StateEngine

OUT=ROOT/"data/runtime/research/r4_area_suporte_bairros.json"
TRANSFORM=Transformer.from_crs("EPSG:4326","EPSG:31984",always_xy=True).transform


def area_support_signature(geometry, development, trainer):
    """Training-only signature. Areas from actual projected Voronoi polygons."""
    areas=np.array([transform(TRANSFORM,shape(f["geometry"])).area/1e6
                    for f in geometry.geojson["features"]],dtype=float)
    if not np.isfinite(areas).all() or (areas<=0).any():
        raise ValueError("Invalid area in candidate geometry")
    assigned=trainer._assign(development[["lon","lat"]].to_numpy(dtype=float),
                            np.asarray(geometry.centroids))
    counts=np.bincount(assigned,minlength=trainer.config.k).astype(float)
    if (counts<0).any() or counts.sum()!=len(development):
        raise ValueError("Event support mismatch")
    return areas/areas.sum(),counts/counts.sum(),assigned


def comparison_distance(reference, candidate):
    """Total variation of SAME territory IDs (not just sorted histograms)."""
    return (float(np.abs(reference[0]-candidate[0]).sum()/2),
            float(np.abs(reference[1]-candidate[1]).sum()/2),
            float(np.mean(reference[2]!=candidate[2])))


def matched_local_controls(base, development, trainer, boundary, rng, *,
                           wanted=12, max_attempts=180,
                           area_tol=.03, support_tol=.04, min_churn=.004):
    """Jitter only training-fitted SA centroids. Reject by training signatures.
    NEVER examine any evaluation-year metric to generate or accept controls.
    A nearby null preserves part of learned training temporal structure.
    """
    if development.empty or not development["year"].between(
            trainer.config.development_start_year,
            trainer.config.development_end_year).all():
        raise ValueError("Matched null fitting must use development years only")
    boundary_shape=shape(boundary)
    baseline=area_support_signature(base,development,trainer)
    seed_centers=np.asarray(base.centroids,dtype=float)
    accepted=[]
    for attempt in range(max_attempts):
        centers=seed_centers.copy()
        ids=rng.choice(trainer.config.k,size=int(rng.integers(2,7)),replace=False)
        for i in ids:
            distance=float(rng.uniform(.15,.65))
            angle=float(rng.uniform(0,2*np.pi))
            dx,dy=_km_to_lonlat_delta(distance,angle,float(centers[i,1]))
            p=Point(float(centers[i,0]+dx),float(centers[i,1]+dy))
            if boundary_shape.covers(p):
                centers[i]+=np.array([dx,dy])
        try:
            geo=ARTEGeometry.from_centroids(
                centers,geometry_version=f"R4_LOCAL_NULL_{attempt}",
                config=trainer.config,study_boundary_geojson=boundary)
            signature=area_support_signature(geo,development,trainer)
        except (ValueError,RuntimeError):
            continue
        area_tv,support_tv,churn=comparison_distance(baseline,signature)
        if not(area_tv<=area_tol and support_tv<=support_tol and churn>=min_churn):
            continue
        accepted.append({"geometry":geo,
                         "training_area_total_variation":round(area_tv,6),
                         "training_support_total_variation":round(support_tv,6),
                         "training_reassignment_fraction":round(churn,6)})
        if len(accepted)>=wanted:
            break
    return accepted


def _ranks_for_period(events, centroids, year, q):
    mask=(events.year.eq(year)&events.quadrimester.eq(q)).to_numpy()
    pts=events.loc[mask,["lon","lat"]].to_numpy(dtype=float)
    labels=((pts[:,None,:]-centroids[None,:,:])**2).sum(axis=2).argmin(axis=1)
    counts=np.bincount(labels,minlength=len(centroids))
    ranks=StateEngine.percentile_ranks({
        f"A{i+1:02d}":float(v) for i,v in enumerate(counts)})
    return np.array([ranks[f"A{i+1:02d}"] for i in range(len(centroids))])


def critical_bairros_for_period(events,geometry,crosswalk,year,q):
    """Area-projected territory ranks; then rank same 120 covered bairros."""
    ranks=_ranks_for_period(events,np.asarray(geometry.centroids),year,q)
    values=crosswalk.project_region_ranks(ranks,min_bairro_coverage=.98)
    covered=np.isfinite(values)
    if covered.sum()<118:
        raise ValueError("Insufficient common municipal bairro coverage")
    rank=rankdata(values[covered],method="average")/int(covered.sum())
    flags=rank>=.75
    return covered,flags


def inertia_from_flags(pairs):
    before=np.concatenate([p[0] for p in pairs])
    after=np.concatenate([p[1] for p in pairs])
    if len(before)!=len(after) or not before.any() or before.all():
        raise ValueError("Need comparable critical and noncritical populations")
    return round(float(after[before].mean()-after[~before].mean()),6)


def projected_bairro_memory(events,geometry,bairros, *, before=2024, after=2025, quarters=(1,2,3)):
    crosswalk=build_bairro_crosswalk(geometry,bairros)
    pairs=[]
    covered_ref=None
    for q in quarters:
        c1,a=critical_bairros_for_period(events,geometry,crosswalk,before,q)
        c2,b=critical_bairros_for_period(events,geometry,crosswalk,after,q)
        if not np.array_equal(c1,c2):
            raise RuntimeError("Coverage changed across years for frozen geometry")
        if covered_ref is None:
            covered_ref=c1
        elif not np.array_equal(c1,covered_ref):
            raise RuntimeError("Coverage changed across quadrimesters")
        pairs.append((a,b))
    return {"inertia":inertia_from_flags(pairs),
            "comparable_bairros":int(covered_ref.sum()),
            "excluded_bairros":int((~covered_ref).sum()),
            "quarters":list(quarters),
            "projection":"area-weighted regional ranks, reranked among eligible bairros; descriptive NOT calibrated probabilities"}


def direct_bairro_memory(events,bairros, *, before=2024,after=2025,quarters=(1,2,3)):
    """Actual point-in-polygon bairro CVLI counts, same official common target."""
    names=[name for _,name,_ in bairros]
    sample=events.loc[events.year.isin([before,after])&
                      events.quadrimester.isin(quarters)].copy()
    sample["bairro"]=[bairro_fortaleza(row.lat,row.lon)
                       for row in sample.itertuples()]
    if sample.bairro.isna().any():
        raise RuntimeError("Direct bairro reference has unassigned events")
    pairs=[]
    for q in quarters:
        flags=[]
        for yr in (before,after):
            count=sample.loc[(sample.year==yr)&(sample.quadrimester==q),
                             "bairro"].value_counts()
            ranks=StateEngine.percentile_ranks({
                name:float(count.get(name,0)) for name in names})
            flags.append(np.array([ranks[name]>=.75 for name in names],dtype=bool))
        pairs.append(tuple(flags))
    return {"inertia":inertia_from_flags(pairs),"bairros":len(names),
            "source":"direct CVLI count by official IPLANFOR point-in-polygon; independent of CRTF geometry"}


def study(*, seeds=SEEDS,iterations=500,wanted=12,max_attempts=180,save=False):
    events,provenance=load_research_cohort()
    development=events.loc[events.year.between(2022,2024)].copy()
    boundary=load_fortaleza_boundary()
    names,codes,polygons,_=official_bairros()
    bairros=list(zip(codes,names,polygons))
    direct_2025=direct_bairro_memory(events,bairros)
    direct_2026=direct_bairro_memory(events,bairros,before=2025,after=2026,quarters=(1,))
    results=[]
    common_bairro_names=None
    for seed in seeds:
        cfg=ARTEConfig(k=35,seed=int(seed),kmeans_n_init=10,
                       development_start_year=2022,development_end_year=2024,
                       evaluation_year=2025,annealing_iterations=iterations)
        trainer=ARTETrainer(cfg)
        kmeans=trainer.initialize_kmeans(events)
        learned=trainer.fit(events,study_boundary_geojson=boundary,
                    geometry_version=f"R4_MATCHED_SA_{seed}").geometry
        fixed=ARTEGeometry.from_centroids(
            kmeans,geometry_version=f"R4_MATCHED_KMEANS_{seed}",config=cfg,
            study_boundary_geojson=boundary)
        coverage=build_bairro_crosswalk(fixed,bairros).bairro_coverage_fraction
        eligible_names=tuple(name for (_,name,_),keep in zip(bairros,coverage>=.98) if keep)
        if common_bairro_names is None:
            common_bairro_names=eligible_names
        elif common_bairro_names!=eligible_names:
            raise RuntimeError("Common official bairro mask depends on random seed")
        sa2025=projected_bairro_memory(events,learned,bairros)
        km2025=projected_bairro_memory(events,fixed,bairros)
        sa2026=projected_bairro_memory(events,learned,bairros,
                                      before=2025,after=2026,quarters=(1,))
        km2026=projected_bairro_memory(events,fixed,bairros,
                                      before=2025,after=2026,quarters=(1,))
        if sa2025["comparable_bairros"]!=km2025["comparable_bairros"]:
            raise RuntimeError("Unmatched eligible bairro universes")
        rng=np.random.default_rng(int(seed)+1102026)
        nulls=matched_local_controls(learned,development,trainer,boundary,rng,
                     wanted=wanted,max_attempts=max_attempts)
        null_inertia=[trainer.evaluate_year(events,n["geometry"],2025)["inertia"]
                     for n in nulls]
        sa_inertia=trainer.evaluate_year(events,learned,2025)["inertia"]
        data={"seed":int(seed),
              "territorial_inertia_2025_sa":round(float(sa_inertia),6),
              "projected_121_bairros_inertia_2025_sa":sa2025,
              "projected_121_bairros_inertia_2025_kmeans":km2025,
              "projected_121_bairros_inertia_2026b1_sa":sa2026,
              "projected_121_bairros_inertia_2026b1_kmeans":km2026,
              "local_nulls_accepted":len(nulls),"local_null_attempt_limit":max_attempts,
              "local_nulls_area_support":[{k:v for k,v in x.items() if k!="geometry"}
                                          for x in nulls],
              "local_nulls_2025_inertia":{
                  "mean":round(float(np.mean(null_inertia)),6) if nulls else None,
                  "q05":round(float(np.quantile(null_inertia,.05)),6) if nulls else None,
                  "q95":round(float(np.quantile(null_inertia,.95)),6) if nulls else None,
                  "sa_exceeds_fraction":round(float(np.mean(sa_inertia>np.array(null_inertia))),6) if nulls else None}}
        results.append(data)
        print(f"SEED {seed}: SA bairro25={sa2025['inertia']:.4f} KM bairro25={km2025['inertia']:.4f}; "
              f"bairro26B1 SA={sa2026['inertia']:.4f} KM={km2026['inertia']:.4f}; "
              f"local matched {len(nulls)}/{wanted}; local-null mean={data['local_nulls_2025_inertia']['mean']}",flush=True)
    if not results:
        raise ValueError("At least one research seed required")
    common_bairros=[row for row in bairros if row[1] in common_bairro_names]
    direct_120_2025=direct_bairro_memory(events,common_bairros)
    direct_120_2026=direct_bairro_memory(
        events,common_bairros,before=2025,after=2026,quarters=(1,))
    result={"status":"EXPLORATORY_2022_CANDIDATE_R4_AREA_SUPPORT_NOT_CANONICAL",
            "study":"SA35 2022-24 candidate sensitivity, 2025 and 2026B1; 121 official bairros and TRAINING-matched local nulls",
            "provenance":provenance,
            "settings":{"seeds":list(seeds),"annealing_iterations":iterations,
                        "local_null_target":wanted,"local_null_attempt_limit":max_attempts,
                        "training_area_TV_max":.03,"training_support_TV_max":.04,
                        "minimum_train_reassignment":.004,
                        "control_selection_on_future":False},
            "direct_121_bairros_reference_2025":direct_2025,
            "direct_121_bairros_reference_2026b1":direct_2026,
            "direct_same_120_bairros_reference_2025":direct_120_2025,
            "direct_same_120_bairros_reference_2026b1":direct_120_2026,
            "results":results,
            "summary":{
                "mean_projected_bairro_2025_sa":round(float(np.mean([r["projected_121_bairros_inertia_2025_sa"]["inertia"] for r in results])),6),
                "mean_projected_bairro_2025_kmeans":round(float(np.mean([r["projected_121_bairros_inertia_2025_kmeans"]["inertia"] for r in results])),6),
                "mean_projected_bairro_2026b1_sa":round(float(np.mean([r["projected_121_bairros_inertia_2026b1_sa"]["inertia"] for r in results])),6),
                "mean_projected_bairro_2026b1_kmeans":round(float(np.mean([r["projected_121_bairros_inertia_2026b1_kmeans"]["inertia"] for r in results])),6),
                "sa_better_than_kmeans_projected_2025":sum(r["projected_121_bairros_inertia_2025_sa"]["inertia"]>r["projected_121_bairros_inertia_2025_kmeans"]["inertia"] for r in results),
                "sa_better_than_kmeans_projected_2026b1":sum(r["projected_121_bairros_inertia_2026b1_sa"]["inertia"]>r["projected_121_bairros_inertia_2026b1_kmeans"]["inertia"] for r in results),
                "accepted_area_support_local_controls":sum(r["local_nulls_accepted"] for r in results),
                "sa_outperforms_median_local_null_seeds":sum(
                    r["local_nulls_2025_inertia"]["sa_exceeds_fraction"] is not None
                    and r["local_nulls_2025_inertia"]["sa_exceeds_fraction"]>.5 for r in results),
            },
            "limitations":[
              "Local controls are perturbed from the SA-trained optimum: they inherit its learned temporal information; NOT an independent geometric null.",
              "Area and support are approximate per-ID total-variation matches over training years only; no future outcome enters acceptance.",
              "Projection compares relative regime rank on common official bairros, NOT future event capture/probability.",
              "Same-year spatial hotspot persistence is not separated from learned transitions by bairro projection alone.",
              "2022 has only aggregate public reconciliation, not individual official JSON provenance; it remains research-only.",
              "2025 and 2026B1 were inspected before and are not blind holdouts.",
              "The 2026B1 metric uses only one quadrimester and is not on exactly the same sample size as 2025 annual memory.",
              "No MySQL write, geometry activation, screenshot, Telegram or remote Git operations."]}
    if save:
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding="utf8")
    return result


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--iterations",type=int,default=500)
    ap.add_argument("--seeds",nargs="+",type=int,default=list(SEEDS))
    ap.add_argument("--wanted",type=int,default=12)
    ap.add_argument("--attempts",type=int,default=180)
    ap.add_argument("--save-research",action="store_true")
    a=ap.parse_args()
    r=study(seeds=a.seeds,iterations=a.iterations,wanted=a.wanted,
            max_attempts=a.attempts,save=a.save_research)
    print(json.dumps({"status":r["status"],
                      "bairros_direct_2025":r["direct_121_bairros_reference_2025"],
                      "bairros_direct_2026b1":r["direct_121_bairros_reference_2026b1"]},
                     ensure_ascii=False,indent=2))
