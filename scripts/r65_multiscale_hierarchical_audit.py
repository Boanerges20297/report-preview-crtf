"""R6.5 controlled calibration/evaluation, same source and future embargo.

This screen has no frequentist anytime guarantee. Model-based empirical
maximum calibration guards against selection across 35 regions, FOUR
correlated scales and all repeated looks only UNDER NULL SIMULATOR.
Evaluation is independent of those calibration paths. Never tune on
2025 or 2026 real outcomes, or claim true regime detection.
"""
from __future__ import annotations

import json
from hashlib import sha256
from pathlib import Path
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.r64_bocpd_poisson_backtest import (
    SOURCE,ARTEConfig,ARTEOperationalTrainer,
    initial_geometry_and_rates,complete_bins,P as R64_POLICY,
    ONSET,event_metrics)
from src.crtf.multiscale_change import (
    MultiscalePolicy,scoring_windows,extract_alarms)

OUT=ROOT/"data/runtime/research/r65_multiscale_hierarchical_audit.json"
RNG_CALIB=650005
RNG_EVAL=650042
N_CALIB_PER_NULL=96
N_EVAL=32
T=48
AVG_CITY_EVENTS=28
TARGET_FWER=.05
CALIB_DISPERSION=18.


def sample_null(rng,shares,*,overdisp=False,city_surge=False):
    n=rng.poisson(AVG_CITY_EVENTS,size=T)
    if city_surge:
        n[ONSET:]=rng.poisson(AVG_CITY_EVENTS*1.8,size=T-ONSET)
    arr=np.empty((T,len(shares)),dtype=int)
    for t in range(T):
        if overdisp:
            p=rng.dirichlet(CALIB_DISPERSION*shares)
        else:
            p=shares
        arr[t]=rng.multinomial(int(n[t]),p)
    return arr


def sample_shift(rng,shares,target,*,direction="up",overdisp=False):
    if direction not in ("up","down"):
        raise ValueError("Invalid synthetic direction")
    n=rng.poisson(AVG_CITY_EVENTS,size=T)
    shifted=shares.copy()
    shifted[target]*=3. if direction=="up" else .3
    shifted/=shifted.sum()
    arr=np.empty((T,len(shares)),dtype=int)
    for t in range(T):
        p=shifted if t>=ONSET else shares
        if overdisp:
            p=rng.dirichlet(CALIB_DISPERSION*p)
        arr[t]=rng.multinomial(int(n[t]),p)
    return arr


def variants():
    return {
        "one_scale_unpooled_binomial":MultiscalePolicy(
            scales_bins=(1,),prior_strength=0.,
            overdispersion_concentration=1e12),
        "multiscale_unpooled_binomial":MultiscalePolicy(
            prior_strength=0.,overdispersion_concentration=1e12),
        "multiscale_hierarchical_binomial":MultiscalePolicy(
            prior_strength=20.,overdispersion_concentration=1e12),
        "multiscale_hierarchical_overdispersed":MultiscalePolicy(
            prior_strength=20.,overdispersion_concentration=35.),
    }


def evaluate_trajectory(counts,rates,policy,threshold,*,scenario,target=None):
    result=extract_alarms(scoring_windows(counts,rates,policy),
                          threshold=threshold,
                          cooldown_bins=policy.episode_cooldown_bins)
    ep=result["episodes"]
    if scenario.startswith("up"):
        mode="up"
    elif scenario.startswith("down"):
        mode="down"
    else:
        mode="null"
    if target is None:
        target=0
    return event_metrics(ep,target=target,onset=ONSET,scenario=mode)


def calculate_thresholds(rates,models):
    """Calibrate scan maximum per trajectory, never per individual look."""
    rng=np.random.default_rng(RNG_CALIB)
    maxima={name:[] for name in models}
    for overdisp in (False,True):
        for _ in range(N_CALIB_PER_NULL):
            path=sample_null(rng,rates,overdisp=overdisp)
            for name,policy in models.items():
                result=scoring_windows(path,rates,policy)
                maxima[name].append(float(np.abs(result["signed_scores"]).max()))
    thresholds={
        name:float(np.quantile(scores,1-TARGET_FWER,method="higher"))
        for name,scores in maxima.items()}
    if any(v<=0 or not np.isfinite(v) for v in thresholds.values()):
        raise ValueError("Uninformative null calibration")
    return thresholds,maxima


def aggregate_metrics(rows,kind):
    delays=[r["delay_days"] for r in rows if r["delay_days"] is not None]
    out={
        "replicates":len(rows),
        "spurious_episodes":int(sum(r["spurious_episodes"] for r in rows)),
        "any_spurious_fraction":round(float(np.mean(
            [r["spurious_episodes"]>0 for r in rows])),4),
    }
    if kind in ("up","down"):
        success=sum(r["detected"] for r in rows)
        out["correct_direction_detected"]=int(success)
        out["detection_fraction"]=round(success/len(rows),4)
        out["median_delay_days_detected_only"]=(
            float(np.median(delays)) if delays else None)
        out["mean_delay_days_detected_only"]=(
            round(float(np.mean(delays)),3) if delays else None)
    return out


def evaluate_synthetic(rates,target,models,thresholds):
    rng=np.random.default_rng(RNG_EVAL)
    scenarios={
        "stationary_multinomial_null":("null",False,False),
        "overdispersed_stationary_null":("null",True,False),
        "citywide_surge_no_share_shift":("city_surge",False,True),
        "upward_territorial_shift":("up",False,False),
        "downward_territorial_shift":("down",False,False),
        "overdispersed_upward_shift":("up",True,False),
    }
    reports={}
    for label,(kind,overdisp,city_surge) in scenarios.items():
        trials={name:[] for name in models}
        for _ in range(N_EVAL):
            if kind in ("up","down"):
                mat=sample_shift(rng,rates,target,direction=kind,
                                 overdisp=overdisp)
            else:
                mat=sample_null(rng,rates,overdisp=overdisp,
                                city_surge=city_surge)
            for name,policy in models.items():
                trials[name].append(evaluate_trajectory(
                    mat,rates,policy,thresholds[name],
                    scenario=kind,target=target))
        reports[label]={m:aggregate_metrics(rows,kind)
                        for m,rows in trials.items()}
    return reports


def real_audit(events,centers,rates,models,thresholds):
    assignments=ARTEOperationalTrainer._assign(
        events[["lon","lat"]].to_numpy(dtype=float),centers)
    mat,end=complete_bins(events,assignments,"2024-01-01","2026-05-01")
    results={}
    for name,policy in models.items():
        alarms=extract_alarms(scoring_windows(mat,rates,policy),
                              threshold=thresholds[name],
                              cooldown_bins=policy.episode_cooldown_bins)
        episodes=alarms["episodes"]
        results[name]={
            "candidate_flags":len(alarms["events"]),
            "candidate_episodes":len(episodes),
            "up":sum(x["direction"]=="up" for x in episodes),
            "down":sum(x["direction"]=="down" for x in episodes),
        }
    return {
        "start":"2024-01-01",
        "complete_bins_end_exclusive":str(end.date()),
        "days_per_atomic_bin":14,
        "full_bins":len(mat),
        "city_events":int(mat.sum()),
        "methods":results,
        "no_real_ground_truth":True,
    }


def run(*,save=True):
    if not SOURCE.is_file():
        raise FileNotFoundError("Official CVLI individual source missing")
    cfg=ARTEConfig(k=35,seed=42,development_start_year=2023,
                   development_end_year=2024,evaluation_year=2025)
    events=ARTEOperationalTrainer(cfg).load_events_csv(SOURCE)
    years={int(k):int(v) for k,v in events.groupby("year").size().items()}
    if years!={2023:737,2024:834,2025:743,2026:168}:
        raise ValueError("Source admission mismatch")
    centers,rates,target=initial_geometry_and_rates(events)
    models=variants()
    thresholds,maxima=calculate_thresholds(rates,models)
    result={
        "schema":"crtf-r65-multiscale-hierarchical-serial-null-audit-v1",
        "status":"NON_OPERATIONAL_EXPLORATORY_NO_REAL_REGIME_TRUTH",
        "source_sha256":sha256(SOURCE.read_bytes()).hexdigest(),
        "source_years":{str(k):int(v) for k,v in years.items()},
        "protocol":{
            "geometry":"KMeans35 fixed with verified 2023 CVLI only",
            "baseline_bins":12,
            "atomic_bin_days":14,
            "timescales_days":[14,28,56,84],
            "2023_rate_prior_only":True,
            "hierarchical_shrinkage_pseudoevents":20,
            "conditional_overdisp_concentration_assumed":35,
            "stress_null_dirichlet_concentration":CALIB_DISPERSION,
            "null_calibration_paths":2*N_CALIB_PER_NULL,
            "null_types_for_calibration":["iid multinomial","Dirichlet-multinomial variable shares"],
            "nominal_null_FWER_for_48_bins":TARGET_FWER,
            "threshold_stat":"MAX absolute standardized signed evidence across 35 regions, all scales, every repeated 14d decision",
            "synthetic_evaluation_replicates_each_scenario":N_EVAL,
            "synthetic_shift_target":"third most frequent 2023 territory (not tuned to 2025/26)",
            "shock_start_bin":ONSET,
            "factions_used":False,"2027_holdout_accessed":False,
        },
        "calibrated_thresholds":{k:round(v,5) for k,v in thresholds.items()},
        "synthetic":evaluate_synthetic(rates,target,models,thresholds),
        "real_retrospective_observed":real_audit(
            events,centers,rates,models,thresholds),
        "limitations":[
            "This is a heuristic, variance-adjusted empirical-Bayes scan, NOT a fitted hierarchical NB or a formal anytime-valid e-process.",
            "Threshold controls repeated looks ONLY within simulated stationary iid/Dirichlet null assumptions; no distribution-free operational claim.",
            "Overdispersion φ=35 is sensitivity assumption; no fitted overdispersion parameter validated.",
            "14/28/56/84 days approximate requested 14/30/60/90d exactly from nonoverlapping 14d atomic bins.",
            "The 2023 anchor supplies a territorial prior that might encode lasting hotspots, not actual future transition probabilities.",
            "2025/26 already inspected; episodes lack independent expert-validated ground truth; cannot claim historical lead-time.",
            "2027B1 blind holdout untouched; no API/deploy/push/public alert."],
        "deployment_allowed":False,
    }
    if save:
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding="utf8")
    return result


if __name__=="__main__":
    x=run()
    print(json.dumps({
        "calibrated_thresholds":x["calibrated_thresholds"],
        "synthetic":x["synthetic"],
        "real_retrospective_observed":x["real_retrospective_observed"]},
         ensure_ascii=False))
