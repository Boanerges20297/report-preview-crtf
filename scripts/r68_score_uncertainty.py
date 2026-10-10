"""R6.8 paired moving-block uncertainty for prequential score differences.

EXPLORATORY: data 2024/25/26 have been inspected repeatedly in CRTF.
Time-block bootstrap assesses estimation instability of retrospective
paired scores; it does NOT turn these results into blinded validation.

No model hyperparameter optimization and no production predictions.
"""
from __future__ import annotations

import json
from pathlib import Path
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.r68_dynamic_composition_benchmark import (
    SOURCE,ARTEConfig,ARTEOperationalTrainer,make_groups,
    score_path,complete_bins,DynamicPolicy)
from src.crtf.global_composition import aggregate_levels

OUT=ROOT/"data/runtime/research/r68_prequential_score_uncertainty.json"
BLOCK=4
REPS=2000
SEED=680800
WARMUP=12


def paired_moving_block_ci(score_diff,city_n,*,block=BLOCK,reps=REPS,seed=SEED):
    d=np.asarray(score_diff,dtype=float)
    n=np.asarray(city_n,dtype=float)
    T=len(d)
    if (T<block+2 or len(n)!=T or block<1 or reps<10 or
        not np.isfinite(d).all() or not np.isfinite(n).all() or (n<0).any()):
        raise ValueError("Bad block bootstrap arguments")
    rng=np.random.default_rng(seed)
    vals=np.empty(reps)
    for b in range(reps):
        starts=rng.integers(0,T,size=int(np.ceil(T/block)))
        # Circular block sampling supports the exact same paired time indexes.
        indices=np.concatenate([
            (start+np.arange(block))%T for start in starts])[:T]
        vals[b]=d[indices].sum()/max(float(n[indices].sum()),1.)
    return {
        "mean_logscore_gain_per_city_event":round(float(d.sum()/n.sum()),8),
        "circular_block95pct_interval":[round(float(np.quantile(vals,q)),8)
                                      for q in (.025,.975)],
        "block_14d_bins":block,
        "resamples":reps,
        "interval_type":"EXPLORATORY dependent circular moving-block bootstrap, not blind validation",
    }


def run(save=True):
    cfg=ARTEConfig(k=35,seed=42,development_start_year=2023,
                   development_end_year=2024,evaluation_year=2025)
    events=ARTEOperationalTrainer(cfg).load_events_csv(SOURCE)
    centers,rates35,rates10,target,maps,macro=make_groups(events)
    loc=ARTEOperationalTrainer._assign(
        events[["lon","lat"]].to_numpy(dtype=float),centers)
    fine,exclusive=complete_bins(events,loc,"2024-01-01","2026-05-01")
    aggregate=aggregate_levels(fine,{10:maps[10]})[10]
    original,_,_,_=score_path(fine,maps,rates10,seed=681111)
    rows=original["scores"]
    pfn=np.array([r["logistic_normal_pf_dm"] for r in rows])[WARMUP:]
    static=np.array([r["static_dm"] for r in rows])[WARMUP:]
    adapt=np.array([r["discounted_dm"] for r in rows])[WARMUP:]
    city=np.array([r["n_city_events"] for r in rows])[WARMUP:]
    result={
        "schema":"crtf-r68-retrospective-paired-block-bootstrap-v1",
        "observed_full_bins":len(fine),
        "evaluated_full_bins":len(pfn),
        "evaluated_city_events":int(city.sum()),
        "compared_prediction_type":"conditional next-quincena category composition given city total",
        "dynamic_vs_static":paired_moving_block_ci(pfn-static,city,seed=SEED),
        "dynamic_vs_discounted":paired_moving_block_ci(pfn-adapt,city,seed=SEED+1),
        "discounted_vs_static":paired_moving_block_ci(adapt-static,city,seed=SEED+2),
        "limitations":[
            "Single realized time trajectory with overlapping model learning; bootstrap CI can be optimistic under nonstationarity.",
            "Circular resampling changes temporal order ONLY for estimating uncertainty of ALREADY COMPUTED one-step errors, never re-fits the filter.",
            "2025/26 inspected before; intervals are descriptive not an independent repeated-sample validation.",
            "No inferential statement about crime change-point onset or future spatial patrol priorities."],
        "deploy":False,
    }
    if save:
        OUT.write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding="utf8")
    return result


if __name__=="__main__":
    q=run()
    print(json.dumps({k:q[k] for k in (
        "evaluated_full_bins","evaluated_city_events",
        "dynamic_vs_static","dynamic_vs_discounted",
        "discounted_vs_static")},ensure_ascii=False))
