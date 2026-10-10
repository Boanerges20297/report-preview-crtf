"""R6.7 a-priori-unfitted STRONG temporal dependence stress sensitivity.

After first serial sensitivity displayed weak OBSERVED lag-correlation
despite latent rho=.75, this EXTRA arm tests area-coherent persistent
AR1 (rho=.9, stationary log-share sd=.85).
These stress assumptions are post hoc to the initial R6.7 SIMULATIONS,
NOT calibrated from observed 2025/26 crime series. Report as SENSITIVITY,
not preregistered prospectively; do not claim formal FWER.
"""
from __future__ import annotations
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.r67_temporal_null_audit import (
    SOURCE,ARTEConfig,ARTEOperationalTrainer,make_settings,complete_bins,
    POLICY,PREVIOUS,OUT as BASE_OUT,
    scenario_path,global_scan,global_alarms,
    temporal_corr_of_city_share,ONSET,WINDOWS)
OUT=ROOT/"data/runtime/research/r67_persistent_macro_temporal_stress.json"
N_CAL=128
N_EVAL=80
Q=.95


def run(save=True):
    original=json.loads(BASE_OUT.read_text(encoding="utf8"))
    cfg=ARTEConfig(k=35,seed=42,development_start_year=2023,
                   development_end_year=2024,evaluation_year=2025)
    events=ARTEOperationalTrainer(cfg).load_events_csv(SOURCE)
    center,rates,target,maps,macro=make_settings(events)
    rng=np.random.default_rng(670099)
    maxima=[];corrs=[]
    for _ in range(N_CAL):
        mat=scenario_path(rng,rates,macro,
                          mode="persistent_macro_ar1_phi75",
                          bins=WINDOWS,onset=ONSET)
        maxima.append(float(global_scan(mat,maps,POLICY)["global_stats"].max()))
        corrs.append(temporal_corr_of_city_share(mat,macro))
    strong=float(np.quantile(maxima,Q,method="higher"))
    prior=float(original["r67_new_threshold"])
    threshold=max(prior,strong)
    old=float(original["r66_old_threshold"])

    rng=np.random.default_rng(670100)
    scenarios=("persistent_macro_ar1_phi75","macro_abrupt_serial","macro_down_serial")
    report={}
    for mode in scenarios:
        trials={"r66_old":[],"r67_moderate":[],"r67_persistent_stress":[]}
        co=[]
        for _ in range(N_EVAL):
            mat=scenario_path(rng,rates,macro,mode=mode,bins=WINDOWS,onset=ONSET)
            co.append(temporal_corr_of_city_share(mat,macro))
            scan=global_scan(mat,maps,POLICY)
            for name,limit in (("r66_old",old),("r67_moderate",prior),
                               ("r67_persistent_stress",threshold)):
                result=global_alarms(scan,limit,POLICY)
                indices=[e["first_bin_index"] for e in result["episodes"]]
                after=[idx for idx in indices if idx>=ONSET]
                trials[name].append({
                    "any":int(bool(indices)),
                    "pre":int(any(idx<ONSET for idx in indices)),
                    "detected":int(bool(after)),
                    "delay":(min(after)-ONSET+1)*14 if after else None,
                })
        report[mode]={
            "replications":N_EVAL,
            "median_observed_macro_lag1_corr":round(float(np.median(co)),4),
            "methods":{}}
        for name,series in trials.items():
            delay=[t["delay"] for t in series if t["delay"] is not None]
            report[mode]["methods"][name]={
                "series_with_any_alarm":sum(x["any"] for x in series),
                "series_pre_onset_alarm":sum(x["pre"] for x in series),
                "post_onset_detection":sum(x["detected"] for x in series)
                    if mode!="persistent_macro_ar1_phi75" else None,
                "median_delay_days_detected_only":float(np.median(delay))
                    if delay and mode!="persistent_macro_ar1_phi75" else None,
            }

    labels=ARTEOperationalTrainer._assign(
        events[["lon","lat"]].to_numpy(dtype=float),center)
    observed,end=complete_bins(events,labels,"2024-01-01","2026-05-01")
    scan=global_scan(observed,maps,POLICY)
    historical={}
    for name,lim in (("r66_old",old),("r67_moderate",prior),
                     ("r67_persistent_stress",threshold)):
        alert=global_alarms(scan,lim,POLICY)
        historical[name]=len(alert["episodes"])
    result={
        "schema":"crtf-r67-strong-persistent-macro-null-stress-v1",
        "status":"POST_HOC_SIMULATION_STRESS_NOT_VALIDATED_REAL_CHANGE",
        "source_2023_prior":True,
        "strong_temporal_process":{"rho":.90,"macro_log_share_stationary_sd":.85,
            "dirichlet_phi":75.,"fixed_k":"2023 K35 + nested K15/K10"},
        "strong_null_calibration_trajectories":N_CAL,
        "strong_null_95pct":round(strong,6),
        "prior_r67_threshold":prior,
        "combined_worst_null_threshold":round(threshold,6),
        "median_observed_autocorrelation_of_strong_null":round(float(
            np.median([v for v in corrs if v is not None])),4),
        "independent_synthetic_evaluation":report,
        "real_retrospective_episode_count_by_threshold":historical,
        "real_observed_max":round(float(scan["global_stats"].max()),6),
        "interpretation":"Any real candidate vanishing under strong temporally correlated null is NOT evidence of absence of crime redistribution.",
        "limitations":[
            "This post-hoc exploratory robustness stress follows inspection of earlier R6.7 results; cannot be presented as blinded model selection.",
            "Strong rho=.9 and latent sd=.85 are deliberately hypothetical, not fit to real years.",
            "Stationary latent temporal fluctuations in shares may be indistinguishable from genuine slow movement without independent labels.",
            "No universal sequential error control or prospective performance established.",
            "No local rankings, geographic identifiers, operational alert or 2027 outcomes exported."],
        "deployment_allowed":False,
    }
    if save:
        OUT.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf8")
    return result


if __name__=="__main__":
    obj=run()
    print(json.dumps({
        "strong_null_95pct":obj["strong_null_95pct"],
        "strong_null_visible_acf":obj["median_observed_autocorrelation_of_strong_null"],
        "new_threshold":obj["combined_worst_null_threshold"],
        "simulation":obj["independent_synthetic_evaluation"],
        "historical":obj["real_retrospective_episode_count_by_threshold"],
        "observed_max":obj["real_observed_max"]},ensure_ascii=False))
