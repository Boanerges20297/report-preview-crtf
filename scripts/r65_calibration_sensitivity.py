"""R6.5 sensitivity: stationary IID-only vs stress-robust null calibration.

No model selection using 2025/26 outcomes; thresholds only use synthetic
null with 2023-estimated stable territorial participation.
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
    scoring_windows,variants,sample_null,sample_shift,
    evaluate_trajectory,aggregate_metrics,N_EVAL,N_CALIB_PER_NULL,
    TARGET_FWER,ONSET,RNG_EVAL,OUT as MAIN_OUT)
OUTPUT=ROOT/"data/runtime/research/r65_calibration_sensitivity.json"


def run(*,save=True):
    primary=json.loads(MAIN_OUT.read_text(encoding="utf8"))
    cfg=ARTEConfig(k=35,seed=42,
                   development_start_year=2023,development_end_year=2024,
                   evaluation_year=2025)
    events=ARTEOperationalTrainer(cfg).load_events_csv(SOURCE)
    centers,rates,target=initial_geometry_and_rates(events)
    policy=variants()["multiscale_hierarchical_overdispersed"]
    rng=np.random.default_rng(650005)
    null_max=[]
    for _ in range(N_CALIB_PER_NULL):
        matrix=sample_null(rng,rates,overdisp=False)
        null_max.append(float(np.max(np.abs(scoring_windows(
            matrix,rates,policy)["signed_scores"]))))
    relaxed=float(np.quantile(null_max,.95,method="higher"))
    robust=primary["calibrated_thresholds"]["multiscale_hierarchical_overdispersed"]
    paths=np.random.default_rng(RNG_EVAL)
    outcomes={}
    for name,(mode,overdisp,surge) in {
        "stationary_multinomial_null":("null",False,False),
        "overdispersed_stationary_null":("null",True,False),
        "citywide_surge_no_share_shift":("null",False,True),
        "upward_territorial_shift":("up",False,False),
        "downward_territorial_shift":("down",False,False),
        "overdispersed_upward_shift":("up",True,False),
    }.items():
        views={"iid_null_threshold":[],"overdispersed_null_threshold":[]}
        for _ in range(N_EVAL):
            if mode in ("up","down"):
                matrix=sample_shift(paths,rates,target,direction=mode,
                                    overdisp=overdisp)
            else:
                matrix=sample_null(paths,rates,overdisp=overdisp,
                                   city_surge=surge)
            for label,threshold in (("iid_null_threshold",relaxed),
                                    ("overdispersed_null_threshold",robust)):
                views[label].append(evaluate_trajectory(
                    matrix,rates,policy,threshold,scenario=mode,target=target))
        outcomes[name]={key:aggregate_metrics(rows,mode)
                        for key,rows in views.items()}
    result={
        "schema":"crtf-r65-null-calibration-cost-of-sensitivity-v1",
        "warning":"IID-only threshold IS NOT VALID under territorial overdispersion",
        "synthetic_calibration_paths":N_CALIB_PER_NULL,
        "calibration_no_change_assumption":"2023 shares exactly stationary multinomial only",
        "iid_null_threshold":round(relaxed,5),
        "stress_robust_threshold":robust,
        "paired_synthetic":outcomes,
        "real_observations_in_threshold_selection":False,
        "operational_allowed":False,
    }
    if save:
        OUTPUT.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf8")
    return result

if __name__=="__main__":
    print(json.dumps(run(),ensure_ascii=False))
