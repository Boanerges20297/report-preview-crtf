"""R6.10 PRIMARY (30/30) uncertainty & real geography permutation checks.

Evaluates ONLY predeclared primary protocol 30d CVP before, 30d CVLI
future, in 2024/2025. Score differences are paired by identical
forecast cutoffs, with whole-city cutoffs as dependent block units.
No test data used for fitting models or choosing graph/hyperparams.
Do not treat block bootstrap as formal 95% confidence after prior
exploration of 2024/25. Placebo graph permutation does not preserve
territory-degree by geographic label; it is negative control only.
"""
from __future__ import annotations
from pathlib import Path
import json
import sys
import numpy as np
from sklearn.metrics import mean_poisson_deviance
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.r610_cvp_lagged_future_cvli import (
    data_matrices,design,fit_predict,loss,
    TEMPORAL_PLACEBO_SHIFT)
OUT=ROOT/"data/runtime/research/r610_primary_uncertainty_placebos.json"
B=2000
PERMUTATIONS=48
SEED=610610


def block_uncertainty(y,meta,train,test,a,b,rng):
    pred_a=fit_predict(a,y,train,test)
    pred_b=fit_predict(b,y,train,test)
    gain=loss(y[test],pred_a)-loss(y[test],pred_b)
    # Group all 10 areas for each cutoff: avoid false independence.
    cut=meta.loc[test,"cutoff_day"].to_numpy()
    times=np.unique(cut)
    blocks=np.array([gain[cut==day].mean() for day in times])
    if len(times)<6:raise ValueError("Insufficient independent cutoff blocks")
    draws=[]
    for _ in range(B):
        starts=rng.integers(0,len(times),size=int(np.ceil(len(times)/3)))
        inds=np.concatenate([
            (np.arange(start,start+3)%len(times)) for start in starts
        ])[:len(times)]
        draws.append(float(blocks[inds].mean()))
    return {
        "mean_deviance_gain_per_area_window":round(float(gain.mean()),6),
        "descriptive_circular_block95pct":list(np.round(np.quantile(draws,[.025,.975]),6)),
        "n_monthly_cutoff_blocks":len(times),
        "block_length_cutoffs":3,
        "method":"Re-sample already-computed paired losses by cutoff, no refitting",
    }


def run(save=True):
    cvli,cvp,w,integrity=data_matrices()
    x,y,meta,lab=design(cvli,cvp,w,lookback=30,horizon=30)
    x_old,yo,mo,lo=design(cvli,cvp,w,lookback=30,horizon=30,
                          cvp_shift=TEMPORAL_PLACEBO_SHIFT)
    assert np.array_equal(y,yo)
    rng=np.random.default_rng(SEED)
    result={}
    for year in (2024,2025):
        train=(meta.year<year).to_numpy()
        test=(meta.year==year).to_numpy()
        pairings={
           "municipal_after_cvli":("cvli_only","municipal_cvp"),
           "local_after_municipal":("municipal_cvp","local_cvp"),
           "neighbor_after_local":("local_cvp","neighbor_cvp"),
           "all_cvp_vs_cvli_only":("cvli_only","neighbor_cvp"),
        }
        comparisons={label:block_uncertainty(
            y,meta,train,test,x[a],x[b],rng)
              for label,(a,b) in pairings.items()}
        comparisons["recent_cvP_after_older_cvP_temporal_specificity"]=block_uncertainty(
            y,meta,train,test,x_old["neighbor_cvp"],x["neighbor_cvp"],rng)
        expected=fit_predict(x["neighbor_cvp"],y,train,test)
        observed=float(mean_poisson_deviance(y[test],expected))
        trials=[]
        for _ in range(PERMUTATIONS):
            indices=rng.permutation(w.shape[0])
            false_graph=w[indices,:][:,indices]
            alt,al,am,labels=design(cvli,cvp,false_graph,
                                   lookback=30,horizon=30)
            if not np.array_equal(al,y):raise AssertionError("Permuted target changed")
            surrogate=fit_predict(alt["neighbor_cvp"],y,train,test)
            trials.append(float(mean_poisson_deviance(y[test],surrogate)))
        comparisons["geography_relabeling_placebo"]={
            "n_graph_permutations":PERMUTATIONS,
            "true_graph_deviance":round(observed,6),
            "median_false_graph_deviance":round(float(np.median(trials)),6),
            "false_graphs_better_than_real":int((np.asarray(trials)<observed).sum()),
            "uncertainty":"Permutation diagnostic, not formal spatial-null p-value; area degree is not preserved.",
        }
        result[str(year)]=comparisons
    audit={
        "schema":"crtf-r610-primary-30day-block-uncertainty-v1",
        "status":"RESEARCH_EXPLORATORY_NOT_INDEPENDENT_HOLDOUT",
        "primary_lookback_days":30,
        "primary_target_horizon_days":30,
        "bootstraps":B,
        "bootstrap_resampling_unit":"all 10 territory predictions from a single 30d cutoff",
        "block_length_cutoffs":3,
        "analysis_years":[2024,2025],
        "same_training_and_temporal_splits_for_all_arms":True,
        "prescribed_geographic_permutations":PERMUTATIONS,
        "results":result,
        "limitations":[
            "These are descriptive bootstrap intervals on previously inspected 2024 and 2025. No blinded validation.",
            "Only 12 independent target windows/year; 3-window bootstrap may misestimate uncertainty.",
            "Spatial permutations alter degree assignments; not exchangeability proof or valid spatial p-value.",
            "A retrospective graph or lag placebo does not establish CVP causing CVLI.",
            "No real regime ground truth, no decision products or locations exported."
        ],
        "deployment_allowed":False,
    }
    if save:
        OUT.write_text(json.dumps(audit,indent=2,ensure_ascii=False),encoding="utf8")
    return audit


if __name__=="__main__":
    q=run()
    print(json.dumps(q["results"],ensure_ascii=False))
