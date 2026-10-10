"""R6.5 sensitivity using ONLY 2023-derived Dirichlet concentration φ=75.

2023 H2 helped select this working nuisance assumption, so this is
not a blind holdout. Evaluate new independent synthetic scenarios,
no calibration/tuning on the 2025/26 actual history.
"""
from __future__ import annotations

import json
from pathlib import Path
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.r65_multiscale_hierarchical_audit import (
    SOURCE,ARTEConfig,ARTEOperationalTrainer,initial_geometry_and_rates,
    complete_bins,MultiscalePolicy,scoring_windows,extract_alarms,
    evaluate_trajectory,aggregate_metrics,ONSET,N_EVAL,T,AVG_CITY_EVENTS)
OUT=ROOT/"data/runtime/research/r65_2023_calibrated_multiscale_audit.json"
PHI=75.
NULL_CALIB_PER_TYPE=128
REP=32
TARGET_FWER=.05


def generate(rng,shares,target,scenario):
    n=rng.poisson(AVG_CITY_EVENTS,size=T)
    if scenario=="city_surge":
        n[ONSET:]=rng.poisson(AVG_CITY_EVENTS*1.8,size=T-ONSET)
    changing=shares.copy()
    if scenario in ("up","down","up_overdisp"):
        changing[target]*=3. if scenario!="down" else .3
        changing/=changing.sum()
    mat=np.empty((T,len(shares)),dtype=int)
    for t in range(T):
        normal=shares if t<ONSET else changing
        if scenario in ("overdispersed_null","up_overdisp"):
            p=rng.dirichlet(PHI*normal)
        else:
            p=normal
        mat[t]=rng.multinomial(int(n[t]),p)
    return mat


def run(save=True):
    # Read the 2023-only fitting audit to ensure φ was selected on history
    earlier=ROOT/"data/runtime/research/r65_2023_dispersion_grid.json"
    prior=json.loads(earlier.read_text(encoding="utf8"))
    if float(prior["closest_simulated_median_phi"])!=PHI:
        raise ValueError("Working φ no longer matches 2023-only fit")
    cfg=ARTEConfig(k=35,seed=42,development_start_year=2023,
                   development_end_year=2024,evaluation_year=2025)
    events=ARTEOperationalTrainer(cfg).load_events_csv(SOURCE)
    centers,rates,target=initial_geometry_and_rates(events)
    policy=MultiscalePolicy(
        prior_strength=20.,overdispersion_concentration=PHI)
    rng=np.random.default_rng(650075)
    null_max=[]
    for style in ("null","overdispersed_null"):
        for _ in range(NULL_CALIB_PER_TYPE):
            mat=generate(rng,rates,target,style)
            s=scoring_windows(mat,rates,policy)
            null_max.append(float(np.abs(s["signed_scores"]).max()))
    threshold=float(np.quantile(null_max,.95,method="higher"))
    if threshold<=0 or not np.isfinite(threshold):
        raise ValueError("No viable threshold")
    evaluation={}
    rng=np.random.default_rng(650076)
    for style in ("null","overdispersed_null","city_surge","up","down","up_overdisp"):
        rows=[]
        label=("up" if style.startswith("up") else
               "down" if style=="down" else "null")
        for _ in range(REP):
            data=generate(rng,rates,target,style)
            rows.append(evaluate_trajectory(
                data,rates,policy,threshold,scenario=label,target=target))
        evaluation[style]=aggregate_metrics(rows,label)
    labels=ARTEOperationalTrainer._assign(
        events[["lon","lat"]].to_numpy(),centers)
    real,end=complete_bins(events,labels,"2024-01-01","2026-05-01")
    reported=extract_alarms(scoring_windows(real,rates,policy),threshold=threshold)
    result={
        "schema":"crtf-r65-2023-prior-based-multiscale-phi75-v1",
        "status":"RESEARCH_ONLY_SYNTHETIC_SENSITIVITY_NO_GROUND_TRUTH",
        "phi_2023_working_value":PHI,
        "2023_geometry_already_fit_on_all_2023":True,
        "2023H2_informally_fitted_phi":True,
        "calibration_paths":NULL_CALIB_PER_TYPE*2,
        "calibrated_across_all_scales_regions_and_looks":True,
        "threshold":round(threshold,5),
        "synthetic_evaluation":evaluation,
        "real_retrospective_observed":{
            "city_events":int(real.sum()),
            "bins":len(real),
            "full_bins_end_exclusive":str(end.date()),
            "flags":len(reported["events"]),
            "episodes":len(reported["episodes"]),
            "up":sum(x["direction"]=="up" for x in reported["episodes"]),
            "down":sum(x["direction"]=="down" for x in reported["episodes"]),
            "truth_unknown":True},
        "limitations":[
            "φ=75 chosen with 2023H2 discrepancy: empirical-Bayes heuristic, NOT a validated time-stable dispersion parameter.",
            "Synthetic calibrations condition on idealized Dirichlet-multinomial null; no anytime-valid distribution-free alarm guarantee.",
            "2025/26 labels never seen for this threshold but inspected in prior iterations of other models; NO blinded validation.",
            "Simulated changes do not prove future operational territorial forecasting.",
            "2027 holdout untouched, production outputs forbidden."],
        "operational_allowed":False,
    }
    if save:
        OUT.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf8")
    return result

if __name__=="__main__":
    x=run()
    print(json.dumps({"phi":x["phi_2023_working_value"],
                      "threshold":x["threshold"],
                      "synthetic_evaluation":x["synthetic_evaluation"],
                      "real_retrospective_observed":x["real_retrospective_observed"]},ensure_ascii=False))
