"""R6.6 retrospective GLOBAL-FIRST compositional change experiment.

Original verified SSPDS CVLI input. Fixed fine K35 from 2023 only.
K10 and K15 are deterministic nested aggregations of same fine
regions (not separate geography changes masquerading as crime shifts).
Thresholds from 2023 anchor proportions, predeclared Dirichlet phi75.

All synthetic episodes have known onset; real records lack external
episode truth. Under no condition is this a real-world risk map.
"""
from __future__ import annotations

import json
from hashlib import sha256
from pathlib import Path
import sys
from collections import Counter

import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

from scripts.r65_multiscale_hierarchical_audit import (
    SOURCE,ARTEConfig,ARTEOperationalTrainer,
    initial_geometry_and_rates,complete_bins)
from src.crtf.global_composition import (
    GlobalPolicy,nested_partition,global_scan,global_alarms,
    aggregate_levels)
from src.crtf.multiscale_change import (
    MultiscalePolicy,scoring_windows,extract_alarms)

OUT=ROOT/"data/runtime/research/r66_citywide_composition_multiresolution.json"
WINDOWS=64            # >=60 observed complete fortnight bins
ONSET=32
CITY_FORTNIGHT_MEAN=28
CALIBRATION_PER_NULL=96
EVALUATION_PER_SCENARIO=40
FIT_PHI=75.          # selected ONLY in R6.5 with 2023, not 2025/26
NOMINAL_FWER=.05
SEED_CALIB=660660
SEED_EVAL=661661
POLICY=GlobalPolicy()
LOCAL_POLICY=MultiscalePolicy(prior_strength=20.,
                                overdispersion_concentration=FIT_PHI)


def make_settings(events):
    centers,proportions,target=initial_geometry_and_rates(events)
    anchor=events.loc[events.event_time.lt("2024-01-01")]
    labels=ARTEOperationalTrainer._assign(
        anchor[["lon","lat"]].to_numpy(dtype=float),centers)
    fine=np.bincount(labels,minlength=35)
    mapping=nested_partition(centers,fine,seed=42)
    if list(mapping)!=[10,15,35]:
        raise AssertionError("Missing prespecified spatial resolutions")
    coarser=aggregate_levels(fine[None,:],mapping)
    if any(x.sum()!=fine.sum() for x in coarser.values()):
        raise AssertionError("Nonconservative spatial projection")
    # One spatially coherent macro-area fixed from 2023 training only.
    macro10=coarser[10].reshape(-1).argmax()
    coherent_mask=np.asarray(mapping[10])==macro10
    if coherent_mask.sum()<2:
        raise ValueError("Coherent macro-group is singleton")
    return centers,proportions,int(target),mapping,coherent_mask


def simulate(rng,rates,*,scenario,target,coherent_mask):
    supported={
        "stationary_iid","stationary_phi75","stationary_phi35",
        "city_surge_phi75","single_up_3x","macro_up_2_5x",
        "macro_down_0_3x","macro_up_2_5x_phi75"}
    if scenario not in supported:
        raise ValueError("Invalid synthetic scenario")
    n=rng.poisson(CITY_FORTNIGHT_MEAN,size=WINDOWS)
    if scenario=="city_surge_phi75":
        n[ONSET:]=rng.poisson(CITY_FORTNIGHT_MEAN*1.8,size=WINDOWS-ONSET)
    changed=rates.copy()
    if scenario=="single_up_3x":
        changed[target]*=3.
    elif scenario.startswith("macro_up_2_5x"):
        changed[coherent_mask]*=2.5
    elif scenario=="macro_down_0_3x":
        changed[coherent_mask]*=.3
    changed/=changed.sum()
    phi=(35. if scenario=="stationary_phi35" else
         FIT_PHI if (scenario.endswith("phi75") or
              scenario=="macro_up_2_5x_phi75") else
         None)
    series=np.zeros((WINDOWS,35),dtype=int)
    for t,city in enumerate(n):
        p=changed if t>=ONSET else rates
        if phi is not None:
            p=rng.dirichlet(phi*p)
        series[t]=rng.multinomial(int(city),p)
    return series


def calibration(rates,target,maps,coherent_mask):
    """Global MAX null calibration across K/scales and all 64 sequential looks.

    Calibrate each method at the WORST 95th percentile across iid and
    overdispersed null groups, not pooled mixture that underprotects
    the harder null family. The subsequent evaluation uses a new seed.
    """
    rng=np.random.default_rng(SEED_CALIB)
    records={"global":{},"local_r65":{}}
    for scenario in ("stationary_iid","stationary_phi75","city_surge_phi75"):
        g=[];l=[]
        for _ in range(CALIBRATION_PER_NULL):
            arr=simulate(rng,rates,scenario=scenario,
                         target=target,coherent_mask=coherent_mask)
            g.append(float(global_scan(arr,maps,POLICY)["global_stats"].max()))
            l.append(float(np.max(np.abs(scoring_windows(
                arr,rates,LOCAL_POLICY)["signed_scores"]))))
        records["global"][scenario]=g
        records["local_r65"][scenario]=l
    thresholds={}
    qa={}
    for name,distribution in records.items():
        pct={kind:float(np.quantile(vals,1-NOMINAL_FWER,
                 method="higher")) for kind,vals in distribution.items()}
        thresholds[name]=max(pct.values())
        qa[name]={key:round(val,5) for key,val in pct.items()}
    if any(thresholds[m]<=0 for m in thresholds):
        raise RuntimeError("Null distribution too degenerate to calibrate")
    return thresholds,qa


def global_for(arr,maps,threshold):
    scanned=global_scan(arr,maps,POLICY)
    alerts=global_alarms(scanned,threshold,POLICY,allow_localization=True)
    return alerts,scanned


def outcome(alerts,scenario,*,is_global):
    episodes=alerts["episodes"]
    indices=[int(e["first_bin_index"]) for e in episodes]
    before=sum(t<ONSET for t in indices)
    if scenario in ("stationary_iid","stationary_phi75",
                    "stationary_phi35","city_surge_phi75"):
        return {"any_false":int(bool(indices)),
                "false_episodes":len(indices),
                "detected_after_known_start":None,
                "delay_days_detected":None}
    after=[t for t in indices if t>=ONSET]
    # A global test detects distributional change, not which specific
    # city region shifted. R65 local is compared on ANY alarm, not
    # credit for correctly localizing an affected territory.
    earliest=min(after,default=None)
    return {"any_false":int(before>0),
            "false_episodes":before,
            "detected_after_known_start":int(earliest is not None),
            "delay_days_detected":14*(earliest-ONSET+1) if earliest is not None else None}


def score_evaluation(rates,target,maps,coherent_mask,thresholds):
    rng=np.random.default_rng(SEED_EVAL)
    cases=("stationary_iid","stationary_phi75",
           "city_surge_phi75","stationary_phi35",
           "single_up_3x","macro_up_2_5x",
           "macro_down_0_3x","macro_up_2_5x_phi75")
    results={}
    for scenario in cases:
        data={"global":[],"local_r65":[]}
        winning=Counter()
        for _ in range(EVALUATION_PER_SCENARIO):
            arr=simulate(rng,rates,scenario=scenario,
                         target=target,coherent_mask=coherent_mask)
            global_results,scan=global_for(arr,maps,thresholds["global"])
            local=extract_alarms(scoring_windows(
                arr,rates,LOCAL_POLICY),threshold=thresholds["local_r65"])
            data["global"].append(outcome(global_results,scenario,is_global=True))
            data["local_r65"].append(outcome(local,scenario,is_global=False))
            for flag in global_results["events"]:
                winning[flag["winning_k"]]+=1
        report={}
        for model,rows in data.items():
            hit=[r["detected_after_known_start"] for r in rows
                 if r["detected_after_known_start"] is not None]
            delays=[r["delay_days_detected"] for r in rows
                    if r["delay_days_detected"] is not None]
            report[model]={
                "replications":len(rows),
                "any_false_series":sum(r["any_false"] for r in rows),
                "false_episode_count":sum(r["false_episodes"] for r in rows),
                "correct_direction_not_asserted":True,
                "post_onset_any_alarm_series":sum(hit) if hit else (0 if hit==[] and "up" in scenario or "down" in scenario else None),
                "median_detection_delay_days_successes_only":float(np.median(delays)) if delays else None,
            }
        report["global_alarms_winning_k_counts"]={str(k):int(v) for k,v in winning.items()}
        results[scenario]=report
    return results


def observed(events,centers,maps,thresholds,rates):
    assignments=ARTEOperationalTrainer._assign(
        events[["lon","lat"]].to_numpy(dtype=float),centers)
    arr,end=complete_bins(events,assignments,"2024-01-01","2026-05-01")
    if len(arr)>WINDOWS:
        raise ValueError("Calibration must cover entire real monitoring horizon")
    ge,score=global_for(arr,maps,thresholds["global"])
    le=extract_alarms(scoring_windows(arr,rates,LOCAL_POLICY),
                       threshold=thresholds["local_r65"])
    return {
        "observed_14_day_bins":len(arr),
        "last_complete_bin_end_exclusive":str(end.date()),
        "real_city_cvli_included":int(arr.sum()),
        "global_candidate_flags":len(ge["events"]),
        "global_candidate_episodes":len(ge["episodes"]),
        "global_winning_resolution_counts":{
            str(k):sum(e["winning_k"]==k for e in ge["events"])
            for k in maps},
        "local_r65_candidate_episodes":len(le["episodes"]),
        "global_max_statistic":round(float(max(score["global_stats"])),4),
        "threshold_from_2023_synthetic_only":round(float(thresholds["global"]),4),
        "real_episode_onset_truth_unknown":True,
        "risk_scores_or_location_exported":False,
    }


def run(*,save=True):
    prev=ROOT/"data/runtime/research/r65_2023_dispersion_grid.json"
    if not prev.is_file():
        raise FileNotFoundError("2023-only phi choice must be documented")
    prior=json.loads(prev.read_text(encoding="utf8"))
    if float(prior["closest_simulated_median_phi"])!=FIT_PHI:
        raise ValueError("Dispersion not based on frozen 2023 hypothesis")
    if not SOURCE.is_file():
        raise FileNotFoundError("Verified official CVLI missing")
    cfg=ARTEConfig(k=35,seed=42,
                   development_start_year=2023,
                   development_end_year=2024,evaluation_year=2025)
    events=ARTEOperationalTrainer(cfg).load_events_csv(SOURCE)
    yearly={int(y):int(n) for y,n in events.groupby("year").size().items()}
    if yearly!={2023:737,2024:834,2025:743,2026:168}:
        raise ValueError("Verified cohort altered")
    centers,rates,target,maps,mask=make_settings(events)
    thresholds,q=calibration(rates,target,maps,mask)
    synthetic=score_evaluation(rates,target,maps,mask,thresholds)
    real=observed(events,centers,maps,thresholds,rates)
    result={
        "schema":"crtf-r66-global-composition-multiresolution-v1",
        "status":"EXPLORATORY_CITY_COMPOSITION_NOT_VALIDATED_REGIME",
        "sha256_verified_official_source":sha256(SOURCE.read_bytes()).hexdigest(),
        "yearly_official_counts":{str(k):int(v) for k,v in yearly.items()},
        "protocol":{
            "base_k":35,"nested_levels":[10,15,35],
            "2023_fixed_centers_only":True,
            "coarse_levels_are_unions_of_fixed_K35_not_independent_kmeans":True,
            "scales_days":[28,56,84],"baseline_days":168,
            "monitor_every_days":14,
            "max_repeated_look_horizon_days":WINDOWS*14,
            "fitted_working_dispersion_phi_2023_only":FIT_PHI,
            "calibration_synthetic_null_trajectories_each":CALIBRATION_PER_NULL,
            "calibration_null_types":["stationary_iid","stationary_phi75","city_surge_phi75"],
            "global_score":"multinomial G2 divided by K-1 free parameters",
            "calibration_joint_max_over":["coarse_resolutions","temporal_scales","repeated_looks"],
            "conservative_max_of_two_null_thresholds":True,
            "synthetic_evaluation_independent_rng":True,
            "synthetic_evaluation_replications_per_scenario":EVALUATION_PER_SCENARIO,
            "synthetic_rupture_onset_bin":ONSET,
            "global_first_no_territorial_pvalues":True,
            "real_onset_ground_truth":False,
            "faccoes_used":False,
            "2027B1_blind_holdout_accessed":False
        },
        "thresholds":{k:round(float(v),5) for k,v in thresholds.items()},
        "calibration_95pct_per_null":q,
        "synthetic_evaluation":synthetic,
        "observed_retrospective":real,
        "limitations":[
            "Two-sample multinomial G2/(K-1) plus Monte Carlo, NOT a fitted hierarchical Dirichlet-multinomial Bayes factor.",
            "Model-based 5% FWER for fixed 64-bin simulation horizon only, NOT distribution-free or calendar-unbounded.",
            "phi75 is an empirical sensitivity assumption fitted on 2023 H2, NOT validated stable process variance.",
            "IID conditional multinomial and independent per-bin Dirichlet-multinomial may miss serial dependence, slow drift, geocoding/reporting heterogeneity.",
            "Different K resolutions are nesting of 2023 K35 cells, not distinct adaptive real polygons.",
            "2025/2026 already examined historically; no blinded or expert-confirmed real transition onsets.",
            "Localized contributor fraction is descriptive only and no area identifiers are exported.",
            "No operational alert, no prediction of imminent CVLI, no enforcement decisions."],
        "deployment_allowed":False,
    }
    if save:
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding="utf8")
    return result


if __name__=="__main__":
    r=run(save=True)
    compact={
        "thresholds":r["thresholds"],
        "synthetic_evaluation":r["synthetic_evaluation"],
        "observed_retrospective":r["observed_retrospective"],
    }
    print(json.dumps(compact,ensure_ascii=False))
