"""R6.6 K10/K15/K35 global composition ablation, same synthetic paths.

Each K is nested coarsening from 2023 K35; explicitly compare K levels
WITHOUT post-hoc optimization on 2025/26. Each isolated K gets its
own synthetic max-over-scales/time null threshold. The jointly
searched multiresolution arm is reported by r66_global_composition_audit.
"""
from __future__ import annotations

import json
from pathlib import Path
import sys
from collections import defaultdict
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.r66_global_composition_audit import (
    SOURCE,ARTEConfig,ARTEOperationalTrainer,make_settings,
    simulate,global_scan,global_alarms,
    POLICY,WINDOWS,ONSET,
    CALIBRATION_PER_NULL,EVALUATION_PER_SCENARIO,
    complete_bins,FIT_PHI)
OUT=ROOT/"data/runtime/research/r66_K10_K15_K35_ablation.json"
LEVELS=(10,15,35)
NULLS=("stationary_iid","stationary_phi75","city_surge_phi75")
CASES=("stationary_iid","stationary_phi75","city_surge_phi75",
       "stationary_phi35","single_up_3x",
       "macro_up_2_5x","macro_down_0_3x","macro_up_2_5x_phi75")


def run(save=True):
    cfg=ARTEConfig(k=35,seed=42,
        development_start_year=2023,development_end_year=2024,evaluation_year=2025)
    events=ARTEOperationalTrainer(cfg).load_events_csv(SOURCE)
    centers,rates,target,maps,macro=make_settings(events)
    rng=np.random.default_rng(660660)
    cal={k:{null:[] for null in NULLS} for k in LEVELS}
    for null in NULLS:
        for _ in range(CALIBRATION_PER_NULL):
            series=simulate(rng,rates,scenario=null,target=target,coherent_mask=macro)
            for k in LEVELS:
                score=global_scan(series,{k:maps[k]},POLICY)["global_stats"]
                cal[k][null].append(float(max(score)))
    perK={}
    for k in LEVELS:
        perNull={null:float(np.quantile(xs,.95,method="higher"))
                 for null,xs in cal[k].items()}
        perK[k]={"threshold":max(perNull.values()),"per_null":perNull}

    rng=np.random.default_rng(661661)
    trials={case:{k:[] for k in LEVELS} for case in CASES}
    for case in CASES:
        for _ in range(EVALUATION_PER_SCENARIO):
            series=simulate(rng,rates,scenario=case,target=target,coherent_mask=macro)
            for k in LEVELS:
                score=global_scan(series,{k:maps[k]},POLICY)
                alerts=global_alarms(score,perK[k]["threshold"],POLICY)
                onset=[e["first_bin_index"] for e in alerts["episodes"]]
                episodes_before=sum(t<ONSET for t in onset)
                episodes_after=[t for t in onset if t>=ONSET]
                trials[case][k].append({
                    "all":len(onset),
                    "false_pre":episodes_before,
                    "post":int(bool(episodes_after)),
                    "delay":(min(episodes_after)-ONSET+1)*14 if episodes_after else None,
                })
    evaluation={}
    for scenario,views in trials.items():
        evaluation[scenario]={}
        for k,rows in views.items():
            null=scenario.startswith("stationary") or scenario=="city_surge_phi75"
            delays=[r["delay"] for r in rows if r["delay"] is not None]
            evaluation[scenario][str(k)]={
                "replications":len(rows),
                "false_series":sum(r["all"]>0 for r in rows) if null else sum(r["false_pre"]>0 for r in rows),
                "detected_after_start":None if null else sum(r["post"] for r in rows),
                "median_delay_days_detected_only":float(np.median(delays)) if delays and not null else None,
            }
    labels=ARTEOperationalTrainer._assign(
        events[["lon","lat"]].to_numpy(),centers)
    actual,last=complete_bins(events,labels,"2024-01-01","2026-05-01")
    real={}
    for k in LEVELS:
        alarms=global_alarms(global_scan(actual,{k:maps[k]},POLICY),
                             perK[k]["threshold"],POLICY)
        real[str(k)]={"candidate_episodes":len(alarms["episodes"]),
                      "candidate_flags":len(alarms["events"])}
    out={
        "schema":"crtf-r66-coarse-only-composition-ablation-v1",
        "status":"NO_OPERATIONAL_VALIDATION",
        "levels":[10,15,35],
        "thresholds":{str(k):round(perK[k]["threshold"],5) for k in LEVELS},
        "scenario_evaluation":evaluation,
        "real_retrospective":real,
        "critical_limitations":[
            "K10 and K15 are nested unions of 2023 K35 regions, not separate geography.",
            "Individually calibrated K families cannot be post-hoc chosen by their performance on 2025/26.",
            "Synthetic null-specific max calibration; no full distribution-free false alarm guarantee.",
            "No true regime onset annotation in real data; no observed accuracy estimate.",
            "Combined R6.6 must still calibrate globally across ALL K, not simply select best ablation K."],
        "published":False}
    if save:
        OUT.write_text(json.dumps(out,indent=2,ensure_ascii=False),encoding="utf8")
    return out

if __name__=="__main__":
    obj=run()
    print(json.dumps({
        "thresholds":obj["thresholds"],
        "scenario_evaluation":obj["scenario_evaluation"],
        "real_retrospective":obj["real_retrospective"]},ensure_ascii=False))
