"""R6.8: online logistic-normal filter vs static & exponentially smoothed DM.

All hyperparameters are FROZEN in code before inspecting synthetic
benchmark outputs or retrospective 2025/26 outcomes. 2023 is the only
source of anchor spatial rates, partition and working dispersion phi=75.

This is a RESEARCH PROTOCOL, not registered prospective validation.
Split 2024, 2025 and Jan-Apr 2026 for transparent retrospective
description. Reference K10 grouping was already investigated in R6.6;
do not imply it was prospectively selected or a blinded geography.

Synthetic null calibration: 3 families, each max over ALL repeated
forecast looks; real forecasting improvement DOES NOT validate crime
regime or operational warning probabilities.
"""
from __future__ import annotations
from hashlib import sha256
from pathlib import Path
import json
import sys

import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.r66_global_composition_audit import (
    SOURCE,ARTEConfig,ARTEOperationalTrainer,make_settings,complete_bins)
from src.crtf.global_composition import aggregate_levels
from src.crtf.temporal_nulls import scenario_path
from src.crtf.logistic_normal_filter import (
    DynamicPolicy,prequential_log_scores,rolling_dynamic_evidence,
    alarm_episodes)

OUT=ROOT/"data/runtime/research/r68_logistic_normal_composition.json"
P=DynamicPolicy(rho=.90,stationary_sd=.50,concentration=75.,
                particles=256,resample_ess_fraction=.50,
                forgetting=.80,prior_strength=35.)
K=10
LOOKS=64
ONSET=32
RNG_CAL=680001
RNG_TEST=680002
N_CAL_PER_NULL=40
N_TEST_PER_SCENARIO=36
MONITOR_WINDOW=4
WARMUP=12
Q=.95
NULLS=("iid_phi75","city_surge_phi75","persistent_macro_ar1_phi75")
TEST_SCENARIOS=(
    "iid_phi75","city_surge_phi75","persistent_macro_ar1_phi75",
    "gradual_spatial_drift","geocoding_shift",
    "macro_abrupt_iid","macro_abrupt_serial",
    "macro_down_serial")


def make_groups(events):
    centers,rates35,target,maps,macro=make_settings(events)
    # CRITICAL: build K10 anchor proportions from exact 2023 counts
    # rather than rounded floating-point scaling.
    anchor=events.loc[events.event_time.lt("2024-01-01")]
    assigned=ARTEOperationalTrainer._assign(
        anchor[["lon","lat"]].to_numpy(dtype=float),centers)
    anchor_counts=np.bincount(assigned,minlength=35)
    anchor10=aggregate_levels(anchor_counts[None,:],{K:maps[K]})[K][0]
    rates10=(anchor10+.5)/(anchor10.sum()+K*.5)
    return centers,rates35,rates10,target,maps,macro


def coarsen(fine,maps):
    return aggregate_levels(np.asarray(fine,dtype=np.int64),
                            {K:maps[K]})[K]


def score_summary(forecast):
    rows=forecast["scores"]
    start=WARMUP
    if len(rows)<=start:
        raise ValueError("Not enough completed bins")
    names=("static_dm","discounted_dm","logistic_normal_pf_dm")
    n=sum(r["n_city_events"] for r in rows[start:])
    if n<=0:
        raise ValueError("Missing city counts")
    total={m:sum(r[m] for r in rows[start:]) for m in names}
    return {
        "evaluated_bins":len(rows)-start,
        "evaluated_city_events":int(n),
        "mean_log_prob_per_event":{m:round(float(total[m]/n),7)
                                   for m in names},
        "dynamic_gain_logscore_per_event_vs_static":round(
            float((total["logistic_normal_pf_dm"]-total["static_dm"])/n),7),
        "dynamic_gain_logscore_per_event_vs_discounted":round(
            float((total["logistic_normal_pf_dm"]-total["discounted_dm"])/n),7),
        "particle_resamples":forecast["particle_resamples"],
        "minimum_ess":forecast["minimum_ess"],
    }


def score_path(fine,maps,rates10,seed):
    data=coarsen(fine,maps)
    result=prequential_log_scores(data,rates10,P,seed=seed)
    evidence=rolling_dynamic_evidence(result,periods=MONITOR_WINDOW,
                                      warmup=WARMUP)
    return result,score_summary(result),float(evidence.max()),evidence


def calibrate(rates35,rates10,target,maps,macro):
    """Whole-trajectory synthetic maxima, no future 2025/26 thresholds."""
    rng=np.random.default_rng(RNG_CAL)
    maxscores={}
    for scenario in NULLS:
        vals=[]
        for rep in range(N_CAL_PER_NULL):
            fine=scenario_path(rng,rates35,macro,mode=scenario,
                               bins=LOOKS,onset=ONSET)
            _,_,mx,_=score_path(fine,maps,rates10,seed=680100+rep)
            vals.append(mx)
        maxscores[scenario]=vals
    upper={mode:float(np.quantile(v,Q,method="higher"))
           for mode,v in maxscores.items()}
    threshold=float(max(upper.values()))
    if not np.isfinite(threshold) or threshold<=0:
        raise ValueError("No usable synthetic model-evidence calibration")
    return threshold,upper


def evaluate_synthetic(rates35,rates10,target,maps,macro,threshold):
    rng=np.random.default_rng(RNG_TEST)
    result={}
    for scenario in TEST_SCENARIOS:
        detected=[]
        pre=[]
        delays=[]
        gain_fixed=[]
        gain_adaptive=[]
        num_city=[]
        for rep in range(N_TEST_PER_SCENARIO):
            fine=scenario_path(rng,rates35,macro,mode=scenario,
                               bins=LOOKS,onset=ONSET)
            _,metrics,_,evidence=score_path(
                fine,maps,rates10,seed=680500+rep)
            alarm=alarm_episodes(evidence,threshold,cooldown_bins=3)
            heads=[int(x["first_bin_index"]) for x in alarm]
            later=[t for t in heads if t>=ONSET]
            detected.append(int(bool(later)))
            pre.append(int(any(t<ONSET for t in heads)))
            if later:
                delays.append((min(later)-ONSET+1)*14)
            gain_fixed.append(metrics["dynamic_gain_logscore_per_event_vs_static"])
            gain_adaptive.append(metrics["dynamic_gain_logscore_per_event_vs_discounted"])
            num_city.append(metrics["evaluated_city_events"])
        has_shock=scenario in ("macro_abrupt_iid","macro_abrupt_serial","macro_down_serial")
        result[scenario]={
            "replicates":N_TEST_PER_SCENARIO,
            "abrupt_change_injected":has_shock,
            "stationary_null":scenario in NULLS,
            "recording_artifact_only":scenario=="geocoding_shift",
            "median_dynamic_gain_per_event_vs_static":round(float(np.median(gain_fixed)),6),
            "median_dynamic_gain_per_event_vs_discounted":round(float(np.median(gain_adaptive)),6),
            "median_evaluated_city_count":int(np.median(num_city)),
            "series_with_any_pre_onset_alarm":sum(pre),
            "series_with_any_alarm":None if has_shock else sum(
                int(a or b) for a,b in zip(pre,detected)),
            "detection_after_known_shock":sum(detected) if has_shock else None,
            "median_delay_days_of_detected_only":float(np.median(delays))
                if delays and has_shock else None,
        }
    return result


def real_retrospective(events,centers,maps,rates10,threshold):
    assigns=ARTEOperationalTrainer._assign(
        events[["lon","lat"]].to_numpy(dtype=float),centers)
    complete,exclusive=complete_bins(events,assigns,"2024-01-01","2026-05-01")
    # One continuous prequential series: DO NOT reinitialize at a year boundary.
    from datetime import datetime,timedelta
    byyear={}
    all_forecast,summary,mx,evidence=score_path(complete,maps,rates10,seed=681111)
    last=all_forecast["scores"]
    for year in (2024,2025,2026):
        idx=[t for t in range(WARMUP,len(complete))
             if (datetime(2024,1,1)+timedelta(days=t*14)).year==year]
        if idx:
            n=sum(last[i]["n_city_events"] for i in idx)
            names=("static_dm","discounted_dm","logistic_normal_pf_dm")
            score={name:sum(last[i][name] for i in idx) for name in names}
            byyear[str(year)]={
                "evaluated_bins":len(idx),"city_events":n,
                "mean_log_prob_per_city_event":{
                    name:round(score[name]/n,7) for name in names},
                "pf_gain_per_event_vs_static":round(
                    (score["logistic_normal_pf_dm"]-score["static_dm"])/n,7),
                "pf_gain_per_event_vs_discounted":round(
                    (score["logistic_normal_pf_dm"]-score["discounted_dm"])/n,7),
            }
    epis=alarm_episodes(evidence,threshold)
    return {
        "first_bin_start":"2024-01-01",
        "last_full_bin_end_exclusive":str(exclusive.date()),
        "completed_bins":len(complete),
        "official_city_events":int(complete.sum()),
        "overall":summary,
        "by_year_retrospective":byyear,
        "maximum_dynamic_evidence_score":round(mx,6),
        "threshold_frozen_from_2023_synthetic_nulldesign":round(threshold,6),
        "candidate_global_nonstationarity_episodes":len(epis),
        "regime_onset_confirmed":False,
    }


def run(save=True):
    cfg=ARTEConfig(k=35,seed=42,development_start_year=2023,
                   development_end_year=2024,evaluation_year=2025)
    events=ARTEOperationalTrainer(cfg).load_events_csv(SOURCE)
    actual={int(y):int(n) for y,n in events.groupby("year").size().items()}
    if actual!={2023:737,2024:834,2025:743,2026:168}:
        raise ValueError("Verified cohort changed")
    centers,r35,r10,target,maps,macro=make_groups(events)
    cut,quantiles=calibrate(r35,r10,target,maps,macro)
    synthetic=evaluate_synthetic(r35,r10,target,maps,macro,cut)
    historical=real_retrospective(events,centers,maps,r10,cut)
    out={
        "schema":"crtf-r68-logistic-normal-online-composition-v1",
        "status":"RESEARCH_ONLY_PARTICLE_FILTER_NO_OPERATIONAL_VALIDATION",
        "source_sha256":sha256(SOURCE.read_bytes()).hexdigest(),
        "historical_year_counts":{str(k):v for k,v in actual.items()},
        "protocol":{
            "geography":"K10 unions of 2023-only K35 cells, previously tested in R6.6",
            "series_bin_days":14,
            "conditioned_on_observed_city_total":True,
            "prior_rates_source_year":2023,
            "emission":"Dirichlet-multinomial conditional count composition",
            "dynamic_state":"logistic-normal AR1 bootstrap particle filter",
            "rho":P.rho,"stationary_sd":P.stationary_sd,
            "concentration_phi":P.concentration,
            "particles":P.particles,
            "discounted_baseline_decay":P.forgetting,
            "discounted_baseline_pseudoevents":P.prior_strength,
            "three_comparison_models":["static_dm","discounted_dm","logistic_normal_pf_dm"],
            "alarm_score":"max(0,sum(last four log_predictive(PF)-log_predictive(static DM)))",
            "calibration_assumptions":["stationary iid DM phi75","citywide surge phi75","persistent macroscopic log-share AR1"],
            "calibration_max_over_64_bins":True,
            "calibration_null_trajectories_per_family":N_CAL_PER_NULL,
            "nominal_synthetic_FWER":.05,
            "independent_synthetic_evaluation_replicates":N_TEST_PER_SCENARIO,
            "no_hyperparameter_selection_using_2025_2026":True,
            "2027_blind_holdout_accessed":False,
        },
        "synthetic_threshold":round(cut,6),
        "calibration_quantile_per_null":{x:round(y,6) for x,y in quantiles.items()},
        "synthetic_evaluation":synthetic,
        "real_retrospective":historical,
        "limitations":[
            "K10 resolution investigated before; this is not prospectively selected or a blind holdout.",
            "PF is a simple bootstrap filter with fixed AR1 hyperparameters, not fitted Fenrir MLN-DLM or B-DARMA.",
            "Forecast conditional on realized city total is ONLY compositional forecast, not operational total CVLI forecast.",
            "Latent logistic-normal with DM emissions is an extension of MLN-DLM, not the exact multinomial likelihood studied in the referenced paper.",
            "A positive rolling predictive advantage over a fixed model is NOT confirmed regime change.",
            "Synthetic calibration is valid only for sampled null processes/horizon and lacks anytime guarantee.",
            "Real 2025/26 inspected during earlier work; no independent onset labels; no supervised operational prediction.",
            "Geocoding/artifact signals cannot be distinguished with only CVLI counts."],
        "deployment_allowed":False,
    }
    if save:
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding="utf8")
    return out


if __name__=="__main__":
    r=run()
    print(json.dumps({
        "calibration":r["synthetic_threshold"],
        "null_quantiles":r["calibration_quantile_per_null"],
        "synthetic":r["synthetic_evaluation"],
        "real":r["real_retrospective"],
    },ensure_ascii=False))
