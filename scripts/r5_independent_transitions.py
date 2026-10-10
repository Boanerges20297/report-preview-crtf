"""R5 exploratory: independent spatial nulls and future bairro regime transitions.

No ARTE centroids are supplied to null generation. KMeans uses locations from
2022-2024 only, with NO temporal-fitness optimization. Observed future labels
are defined on the SAME official bairros, not on learned regions.
No source promotion, MySQL, operational registry, screenshot, or Git remote.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
from scipy.stats import rankdata
from sklearn.cluster import KMeans
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.r4_2022_candidate_placebos import SEEDS, load_research_cohort
from scripts.r4_area_suporte_bairros import area_support_signature
from scripts.sspds.neighborhoods import official_bairros, bairro_fortaleza
from src.crtf.arte.bairro_crosswalk import build_bairro_crosswalk
from src.crtf.arte.config import ARTEConfig
from src.crtf.arte.geometry import ARTEGeometry
from src.crtf.arte.trainer import ARTETrainer
from src.crtf.boundary import load_fortaleza_boundary

OUT=ROOT/"data/runtime/research/r5_independent_transition.json"
YEARS=(2022,2023,2024,2025,2026)
THRESHOLD=.75


def direct_period_history(events, bairros, *, coverage):
    """Observations from original bairro point-in-polygon, no learned geometry."""
    if len(bairros)!=len(coverage) or not coverage.any():
        raise ValueError("Invalid fixed bairro mask")
    selected=[name for (_,name,_),good in zip(bairros,coverage) if good]
    names=[bairro_fortaleza(r.lat,r.lon) for r in events.itertuples()]
    if any(name is None for name in names):
        raise ValueError("A study event has no official bairro")
    observed=events.assign(official_bairro=names)
    history={}
    for year in YEARS:
        for q in (1,2,3):
            if year==2026 and q>1:
                continue  # Incomplete later quadrimesters must NEVER enter R5.
            sample=observed.loc[observed.year.eq(year)&observed.quadrimester.eq(q),
                                "official_bairro"].value_counts()
            counts=np.array([sample.get(name,0) for name in selected],dtype=float)
            ranks=rankdata(counts,method="average")/len(selected)
            history[(year,q)]={"counts":counts,"ranks":ranks,
                               "critical":ranks>=THRESHOLD}
    return history


def projected_period_history(events, geometry, bairros, *, coverage):
    """Frozen true polygon-overlap projection onto the SAME 120 bairros."""
    cross=build_bairro_crosswalk(geometry,bairros)
    actual=cross.bairro_coverage_fraction>=.98
    if not np.array_equal(actual,coverage):
        raise ValueError("Independent geometry changed the common official bairro mask")
    centers=np.asarray(geometry.centroids,dtype=float)
    points=events[["lon","lat"]].to_numpy(dtype=float)
    assigned=ARTETrainer._assign(points,centers)
    history={}
    for year in YEARS:
        for q in (1,2,3):
            if year==2026 and q>1:
                continue
            mask=(events.year.eq(year)&events.quadrimester.eq(q)).to_numpy()
            counts=np.bincount(assigned[mask],minlength=len(centers))
            region_ranks=rankdata(counts,method="average")/len(centers)
            values=cross.project_region_ranks(region_ranks,min_bairro_coverage=.98)
            history[(year,q)]=rankdata(values[coverage],method="average")/sum(coverage)
    return history


def feature_target(direct, regions=None, *, target_year, quarters=(1,2,3)):
    """Features stop at target_year-1; ONLY labels read target_year."""
    if target_year<2024 or target_year>2026:
        raise ValueError("Insufficient history / future date outside study")
    xs=[];ys=[];prior_critical=[]
    for q in quarters:
        prev=direct[(target_year-2,q)]
        current=direct[(target_year-1,q)]
        later=direct[(target_year,q)]
        n=len(current["critical"])
        x=np.column_stack([
            np.log1p(prev["counts"]),np.log1p(current["counts"]),
            prev["ranks"],current["ranks"],
            current["ranks"]-prev["ranks"],
            np.full(n,q==1,dtype=float),np.full(n,q==2,dtype=float)])
        if regions is not None:
            a=regions[(target_year-2,q)]
            b=regions[(target_year-1,q)]
            x=np.column_stack([x,a,b,b-a])
        xs.append(x)
        ys.append(later["critical"].astype(int))
        prior_critical.append(current["critical"])
    return (np.vstack(xs),np.concatenate(ys),np.concatenate(prior_critical))


def transition_labels(prior, future):
    """0 stable_low, 1 heating, 2 consolidated, 3 cooling."""
    prior=np.asarray(prior,dtype=bool)
    future=np.asarray(future,dtype=bool)
    if prior.shape!=future.shape:
        raise ValueError("Mismatched regime dimensions")
    return np.where(~prior,np.where(future,1,0),np.where(future,2,3))


def score_binary(y,p):
    y=np.asarray(y,dtype=int);p=np.asarray(p,dtype=float)
    if len(y)!=len(p) or not np.isfinite(p).all() or (p<0).any() or (p>1).any():
        raise ValueError("Bad probability vector")
    return {
        "n":int(len(y)),"positives":int(y.sum()),
        "base_rate":round(float(y.mean()),6),
        "auc":round(float(roc_auc_score(y,p)),6) if len(np.unique(y))==2 else None,
        "ap":round(float(average_precision_score(y,p)),6) if y.any() else None,
        "brier":round(float(brier_score_loss(y,p)),6),
    }


def evaluate_transition_model(direct, regions=None):
    """One fixed model fit on 2022/2023 -> 2024, evaluated out of fit in 2025.

    Optional 2026B1 is sensitivity ONLY, not an untouched blind holdout.
    """
    x_train,y_train,_=feature_target(direct,regions,target_year=2024)
    if len(np.unique(y_train))!=2:
        raise ValueError("Both regimes are required in development")
    model=make_pipeline(StandardScaler(),
                        LogisticRegression(C=1.0,max_iter=500,random_state=0))
    model.fit(x_train,y_train)
    evaluated={}
    for year,qs,key in ((2025,(1,2,3),"2025"),(2026,(1,),"2026B1")):
        x,y,prior=feature_target(direct,regions,target_year=year,quarters=qs)
        scores=model.predict_proba(x)[:,1]
        state=transition_labels(prior,y)
        heating=~prior
        cooling=prior
        evaluated[key]={
            "next_critical":score_binary(y,scores),
            "heating_conditional":score_binary(y[heating],scores[heating]),
            "cooling_conditional":score_binary(1-y[cooling],1-scores[cooling]),
            "observed_transition_counts":{name:int((state==idx).sum()) for idx,name in
                                          enumerate(("stable_low","heating","consolidated","cooling"))},
            "past_data_cutoff":str(year-1)+"-12-31" if year==2025 else "2025-04-30",
            "fitted_labels_end_year":2024,
        }
    return evaluated


def independent_kmeans_centroids(development, *, seed, k=35):
    """Null generator receives only development coordinates, NOT ARTE geometry."""
    if development.empty or not development.year.between(2022,2024).all():
        raise ValueError("Null generator is development-only")
    points=development[["lon","lat"]].to_numpy(dtype=float)
    return KMeans(n_clusters=k,n_init=1,random_state=seed).fit(points).cluster_centers_


def signature_distances(reference, candidate):
    """Compare UNLABELED marginals; different region IDs cannot be compared."""
    # 1-Wasserstein in the region fraction distributions, NOT per-region TV.
    return {
        "area_sorted_L1":round(float(np.abs(np.sort(reference[0])-np.sort(candidate[0])).sum()),6),
        "support_sorted_L1":round(float(np.abs(np.sort(reference[1])-np.sort(candidate[1])).sum()),6),
    }


def run(*, seeds=SEEDS, nulls_per_seed=6, iterations=500, save=False):
    if not seeds or nulls_per_seed<1 or iterations<1:
        raise ValueError("Require research seeds, independent controls and iterations")
    events,provenance=load_research_cohort()
    dev=events.loc[events.year.between(2022,2024)].copy()
    boundary=load_fortaleza_boundary()
    names,codes,polys,_=official_bairros()
    bairros=list(zip(codes,names,polys))
    outcomes=[]
    for seed in seeds:
        cfg=ARTEConfig(k=35,seed=int(seed),kmeans_n_init=10,
                       development_start_year=2022,development_end_year=2024,
                       evaluation_year=2025,annealing_iterations=iterations)
        trainer=ARTETrainer(cfg)
        sa=trainer.fit(events,geometry_version=f"R5_SA_{seed}",
                       study_boundary_geojson=boundary).geometry
        cross=build_bairro_crosswalk(sa,bairros)
        mask=cross.bairro_coverage_fraction>=.98
        if int(mask.sum())!=120:
            raise ValueError("Unexpected common official bairro universe")
        direct=direct_period_history(events,bairros,coverage=mask)
        base=evaluate_transition_model(direct)
        learned=evaluate_transition_model(
            direct,projected_period_history(events,sa,bairros,coverage=mask))
        ref_sig=area_support_signature(sa,dev,trainer)
        controls=[]
        for n in range(nulls_per_seed):
            null_seed=100_000+int(seed)*100+n
            centroid=independent_kmeans_centroids(dev,seed=null_seed,k=35)
            alt=ARTEGeometry.from_centroids(
                centroid,geometry_version=f"R5_INDEPENDENT_{seed}_{n}",
                config=cfg,study_boundary_geojson=boundary)
            alt_mask=build_bairro_crosswalk(alt,bairros).bairro_coverage_fraction>=.98
            if not np.array_equal(mask,alt_mask):
                raise ValueError("Geometry disagrees about eligible bairros")
            res=evaluate_transition_model(
                direct,projected_period_history(events,alt,bairros,coverage=mask))
            sig=area_support_signature(alt,dev,trainer)
            controls.append({"generator_seed":null_seed,
                             "signature_gap":signature_distances(ref_sig,sig),
                             "scores":res})
        outcomes.append({"seed":int(seed),"common_bairros":int(mask.sum()),
                         "baseline":base,"sa":learned,"independent_controls":controls})
        sa_brier=learned["2025"]["next_critical"]["brier"]
        null_briers=[x["scores"]["2025"]["next_critical"]["brier"] for x in controls]
        print(f"SEED {seed}: 2025 Brier base={base['2025']['next_critical']['brier']:.4f} "
              f"SA={sa_brier:.4f} independent-null mean={np.mean(null_briers):.4f}; "
              f"SA better than {sum(sa_brier<b for b in null_briers)}/{len(null_briers)}",flush=True)
    response={
        "status":"R5_EXPLORATORY_NOT_CANONICAL",
        "schema":"crtf-r5-independent-transitions-v1",
        "source_provenance":provenance,
        "source_fingerprint":sha256(str(provenance).encode()).hexdigest(),
        "settings":{"seeds":[int(s) for s in seeds],
                    "independent_kmeans_controls_per_seed":nulls_per_seed,
                    "sa_iterations":iterations,"K":35,"official_bairro_universe":120,
                    "development":"2022-2024 (2022 candidate without individual JSON)",
                    "model_training":"2022/2023 inputs -> 2024 output",
                    "evaluation":"2023/2024 inputs -> 2025 output; 2026B1 sensitivity",
                    "threshold_relative_P75":THRESHOLD,
                    "control_generator":"pooled spatial KMeans n_init=1; temporal objective NEVER read",
                    "control_matching":"UNMATCHED; marginal area/support gaps are diagnostics, NOT matching"},
        "results":outcomes,
        "limitations":[
            "2022 is RESEARCH CANDIDATE and NOT provenance-validated individual JSON.",
            "The SA geometry itself is fitted through 2024; 2025 already inspected in previous experiments.",
            "Controls are independent of the SA training optimum but NOT area/support-matched.",
            "Seeds and quadrimesters share locations; NOT independent samples or p-values.",
            "P75 transitions are relative criticality, not event forecasting or calibrated crime risk.",
            "Logistic probabilities of NEXT critical label are exploratory, NOT externally calibrated.",
            "2026B1 has smaller observed sample and only first quadrimester.",
            "Do not interpret transitions as migration of criminal groups."
        ],
        "no_publication":True}
    if save:
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(response,indent=2,ensure_ascii=False),encoding="utf8")
    return response


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--seeds",nargs="+",type=int,default=list(SEEDS))
    parser.add_argument("--nulls-per-seed",type=int,default=6)
    parser.add_argument("--iterations",type=int,default=500)
    parser.add_argument("--save-research",action="store_true")
    a=parser.parse_args()
    result=run(seeds=a.seeds,nulls_per_seed=a.nulls_per_seed,
               iterations=a.iterations,save=a.save_research)
    print(json.dumps({"status":result["status"],
                      "seeds_completed":len(result["results"]),
                      "no_publication":result["no_publication"]},ensure_ascii=False))
