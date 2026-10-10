"""R6.7: recalibrate R6.6 against autocorrelated territorial composition.

Do not tune on 2025/26. A model-based finite-horizon null-calibrated
audit: IID/Dirichlet phi75, a pure citywide surge, and stationary
latent-AR1 Dirichlet-multinomial. Evaluate on independent synthetic
paths, including smooth drift and recording artifact as CHALLENGES.

A real data recording artifact changes the observed city distribution,
so a composition-only detector cannot know whether the cause was a
territorial event or change in measurement. No real causal claims.
"""
from __future__ import annotations

import json
from hashlib import sha256
from pathlib import Path
import sys

import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.r66_global_composition_audit import (
    SOURCE,ARTEConfig,ARTEOperationalTrainer,
    make_settings,complete_bins,global_scan,global_alarms,
    POLICY,WINDOWS,ONSET,
)
from src.crtf.temporal_nulls import (
    RHO,LATENT_SD,DISPERSION,
    GRADUAL_MULTIPLIER,GRADUAL_START,GRADUAL_DURATION,
    MISCLASSIFY_FRACTION,scenario_path,temporal_corr_of_city_share
)

PREVIOUS=ROOT/"data/runtime/research/r66_citywide_composition_multiresolution.json"
OUT=ROOT/"data/runtime/research/r67_temporal_dependence_null_audit.json"
CALIB_PER_NULL=120
EVAL_PER_SCENARIO=60
Q=.95
NULL_MODES=("iid_phi75","city_surge_phi75","serial_ar1_phi75")
STRESS_MODES=("iid_phi75","city_surge_phi75","serial_ar1_phi75",
    "gradual_spatial_drift","geocoding_shift",
    "macro_abrupt_iid","macro_abrupt_serial","macro_down_serial")
RNG_CAL=670067
RNG_TEST=670068


def max_statistic(counts,maps):
    return float(global_scan(counts,maps,POLICY)["global_stats"].max())


def calibrate(rates,maps,macro):
    rng=np.random.default_rng(RNG_CAL)
    maxima={}
    for mode in NULL_MODES:
        vals=[]
        for _ in range(CALIB_PER_NULL):
            c=scenario_path(rng,rates,macro,mode=mode,bins=WINDOWS,onset=ONSET)
            vals.append(max_statistic(c,maps))
        maxima[mode]=vals
    upper={key:float(np.quantile(xs,Q,method="higher"))
           for key,xs in maxima.items()}
    return float(max(upper.values())),upper


def run_synthetic(rates,maps,macro,previous_threshold,new_threshold):
    rng=np.random.default_rng(RNG_TEST)
    result={}
    for mode in STRESS_MODES:
        methods={"r66_independent_bins":[],"r67_serial_robust":[]}
        corr=[]
        for _ in range(EVAL_PER_SCENARIO):
            mat=scenario_path(rng,rates,macro,mode=mode,bins=WINDOWS,onset=ONSET)
            corr.append(temporal_corr_of_city_share(mat,macro))
            scan=global_scan(mat,maps,POLICY)
            for label,threshold in (
                ("r66_independent_bins",previous_threshold),
                ("r67_serial_robust",new_threshold)):
                alerts=global_alarms(scan,threshold,POLICY)
                episodes=alerts["episodes"]
                onsets=[int(x["first_bin_index"]) for x in episodes]
                prospective=[t for t in onsets if t>=ONSET]
                methods[label].append({
                    "total":len(episodes),
                    "any":int(bool(onsets)),
                    "pre_onset":sum(t<ONSET for t in onsets),
                    "post_onset":int(bool(prospective)),
                    "delay_days":14*(min(prospective)-ONSET+1) if prospective else None,
                })
        is_abrupt=mode in ("macro_abrupt_iid","macro_abrupt_serial","macro_down_serial")
        result[mode]={
            "replications":EVAL_PER_SCENARIO,
            "median_macro_share_lag1_autocorrelation":round(float(
                np.median([x for x in corr if x is not None])),4),
            "abrupt_change_injected":is_abrupt,
            "true_spatial_share_stationary":mode in NULL_MODES,
            "recording_artifact_only":mode=="geocoding_shift",
            "gradual_true_share_drift":mode=="gradual_spatial_drift",
            "methods":{},
        }
        for label,rows in methods.items():
            delay=[r["delay_days"] for r in rows if r["delay_days"] is not None]
            result[mode]["methods"][label]={
                "series_with_any_alarm":int(sum(r["any"] for r in rows)),
                "total_alarm_episodes":int(sum(r["total"] for r in rows)),
                "series_with_pre_onset_alarm":int(sum(r["pre_onset"]>0 for r in rows)),
                "post_onset_alarm_detected":int(sum(r["post_onset"] for r in rows))
                    if is_abrupt else None,
                "median_delay_days_given_detection":float(np.median(delay))
                    if is_abrupt and delay else None,
            }
    return result


def real_audit(events,centers,maps,macro,old,new):
    assign=ARTEOperationalTrainer._assign(
        events[["lon","lat"]].to_numpy(dtype=float),centers)
    data,end=complete_bins(events,assign,"2024-01-01","2026-05-01")
    if len(data)>WINDOWS:
        raise AssertionError("Synthetic calibration shorter than real monitoring")
    global_result=global_scan(data,maps,POLICY)
    winner={}
    for tag,value in (("r66_original",old),("r67_serial_robust",new)):
        alarms=global_alarms(global_result,value,POLICY)
        winner[tag]={
            "observed_flags":len(alarms["events"]),
            "observed_candidate_episodes":len(alarms["episodes"]),
            # Do not expose territories or start dates as actionable risk maps.
            "winner_resolution_counts":{
                str(k):sum(x["winning_k"]==k for x in alarms["events"])
                for k in maps},
        }
    return {
        "complete_14d_bins":len(data),
        "complete_bins_end_exclusive":str(end.date()),
        "real_cvli_total":int(data.sum()),
        "observed_macro_share_lag1_correlation":temporal_corr_of_city_share(data,macro),
        "max_statistic":round(max_statistic(data,maps),6),
        "threshold_sensitivity":winner,
        "no_external_ground_truth":True,
    }


def run(*,save=True):
    previous=json.loads(PREVIOUS.read_text(encoding="utf8"))
    if previous["schema"]!="crtf-r66-global-composition-multiresolution-v1":
        raise ValueError("Expected R6.6 auditable baseline")
    earlier=ROOT/"data/runtime/research/r65_2023_dispersion_grid.json"
    phi=json.loads(earlier.read_text(encoding="utf8"))
    if phi["closest_simulated_median_phi"]!=DISPERSION:
        raise ValueError("Synthetic prior dispersion must come from 2023")
    config=ARTEConfig(k=35,seed=42,development_start_year=2023,
                       development_end_year=2024,evaluation_year=2025)
    events=ARTEOperationalTrainer(config).load_events_csv(SOURCE)
    volumes={int(k):int(v) for k,v in events.groupby("year").size().items()}
    if volumes!={2023:737,2024:834,2025:743,2026:168}:
        raise ValueError("Source cohort changes invalidated audit")
    centers,rates,target,maps,macro=make_settings(events)
    old=float(previous["thresholds"]["global"])
    new,critical=calibrate(rates,maps,macro)
    if new<=0:
        raise AssertionError("Non-positive threshold")
    synthetic=run_synthetic(rates,maps,macro,old,new)
    historical=real_audit(events,centers,maps,macro,old,new)
    result={
        "schema":"crtf-r67-temporally-dependent-null-global-change-v1",
        "status":"SYNTHETIC_STRESS_TEST_WITHOUT_REAL_REGIME_GROUND_TRUTH",
        "source_verified_sha256":sha256(SOURCE.read_bytes()).hexdigest(),
        "verified_years":{str(k):v for k,v in volumes.items()},
        "protocol":{
            "baseline":"R6.6 global G2/(K-1) calibrated without temporal dependence",
            "geometry":"K35 fitted with 2023 and K10/K15 nested coarsenings",
            "monitor_bins":WINDOWS,"bin_days":14,
            "temporal_lag_rho_assumption":RHO,
            "stationary_latent_sd_assumption":LATENT_SD,
            "dirichlet_concentration_2023_working_value":DISPERSION,
            "null_family":list(NULL_MODES),
            "null_replications_each":CALIB_PER_NULL,
            "null_critical_quantile":Q,
            "critical_policy":"maximum of per-null 95% of whole-trajectory max over time × space × scale",
            "synthetic_evaluation_replications_per_scenario":EVAL_PER_SCENARIO,
            "onset":ONSET,
            "gradual_drift_multiplier":GRADUAL_MULTIPLIER,
            "gradual_drift_start":GRADUAL_START,
            "gradual_drift_duration_bins":GRADUAL_DURATION,
            "geocoding_artifact_reallocation_fraction":MISCLASSIFY_FRACTION,
            "2025_2026_used_for_null_hyperparameters":False,
            "2027_blind_holdout_accessed":False,
        },
        "r66_old_threshold":old,
        "r67_new_threshold":round(new,6),
        "calibration_critical_values_per_null":{
            k:round(v,6) for k,v in critical.items()},
        "synthetic_outcomes":synthetic,
        "observed_retrospective":historical,
        "limitations":[
            "This is a synthetic AR1 logistic-normal latent variation, not an estimated DARMA or fitted temporal process.",
            "The null is conditioned on assumed rho=.75, latent_sd=.35 and phi75; robustness to other unknown processes not established.",
            "Gradual true composition drift and geocoding-artifact changes are deliberately NOT stationary nulls; their alarms are ambiguous, not necessarily pure Type I errors.",
            "The full 2023 spatial geometry partly shares observations used for deriving the 2023 spatial rates and phi; no geographic blinding.",
            "Calibration only spans 64 14-day bins and is not an anytime-valid guarantee.",
            "2025/26 were examined before in prior experiments; a real candidate cannot certify a criminal regime or validate false alert frequency.",
            "No territorial identifier or coordinates exported; no product or operational integration.",
        ],
        "deployment_allowed":False,
    }
    if save:
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding="utf8")
    return result


if __name__=="__main__":
    r=run()
    print(json.dumps({
        "old_threshold":r["r66_old_threshold"],
        "new_threshold":r["r67_new_threshold"],
        "critical":r["calibration_critical_values_per_null"],
        "synthetic":r["synthetic_outcomes"],
        "real":r["observed_retrospective"]},
        ensure_ascii=False))
