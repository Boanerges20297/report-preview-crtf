"""R6.8 particle Monte Carlo numerical stability, no model selection.

Check 256 vs 1024 particles with multiple random seeds on the SAME
retrospective conditional compositional forecast stream. Larger N is
not tuned by maximizing 2025/26 score; this is diagnostic only.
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
    complete_bins,coarsen,WARMUP)
from src.crtf.logistic_normal_filter import (
    DynamicPolicy,prequential_log_scores,rolling_dynamic_evidence)

OUT=ROOT/"data/runtime/research/r68_particle_numerical_stability.json"

def run(save=True):
    cfg=ARTEConfig(k=35,seed=42,development_start_year=2023,
                   development_end_year=2024,evaluation_year=2025)
    data=ARTEOperationalTrainer(cfg).load_events_csv(SOURCE)
    centers,rates35,rates10,target,maps,macro=make_groups(data)
    index=ARTEOperationalTrainer._assign(
        data[["lon","lat"]].to_numpy(),centers)
    mat,end=complete_bins(data,index,"2024-01-01","2026-05-01")
    K10=coarsen(mat,maps)
    cases={}
    for particles in (256,1024):
        rows=[]
        for seed in (681111,681112,681113,681114,681115):
            policy=DynamicPolicy(particles=particles)
            pre=prequential_log_scores(K10,rates10,policy,seed=seed)
            obs=pre["scores"][WARMUP:]
            n=sum(x["n_city_events"] for x in obs)
            improvement=sum(x["logistic_normal_pf_dm"]-x["discounted_dm"]
                            for x in obs)/n
            advantage=sum(x["logistic_normal_pf_dm"]-x["static_dm"]
                            for x in obs)/n
            evidence=rolling_dynamic_evidence(pre,periods=4,warmup=WARMUP)
            rows.append({
                "seed":seed,"gain_vs_adapt_per_event":round(improvement,7),
                "gain_vs_fixed_per_event":round(advantage,7),
                "maximum_rolling_evidence_score":round(float(evidence.max()),6),
                "particle_resamples":pre["particle_resamples"],
                "minimum_ess":pre["minimum_ess"],
            })
        cases[str(particles)]={
            "runs":rows,
            "gain_vs_adapt_range":[min(x["gain_vs_adapt_per_event"] for x in rows),
                                   max(x["gain_vs_adapt_per_event"] for x in rows)],
            "gain_vs_adapt_mean":round(float(np.mean([
                x["gain_vs_adapt_per_event"] for x in rows])),7),
        }
    results={
        "schema":"crtf-r68-particle-seed-size-numerical-stability-v1",
        "status":"DESCRIPTIVE_MONTE_CARLO_DIAGNOSTICS_ONLY",
        "evaluated_bins":len(K10)-WARMUP,
        "num_city_events":int(K10[WARMUP:].sum()),
        "forecaster_scores_recomputed_from_scratch":True,
        "cases":cases,
        "note":"Same 2025/26 previously inspected. This cannot validate future predictive accuracy or choose best hyperparameters.",
        "publish":False}
    if save:
        OUT.write_text(json.dumps(results,indent=2,ensure_ascii=False),encoding="utf8")
    return results

if __name__=="__main__":
    r=run()
    print(json.dumps(r["cases"],ensure_ascii=False))
