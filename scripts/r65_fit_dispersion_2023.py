"""2023 ONLY: empirical-Bayes working dispersion grid, NOT confirmatory.

Use full-2023 fitted geometry; fit territorial shares on Jan-Jun atomic
bins, then compare July-Dec discrepancy to null models with different
Dirichlet-multinomial concentrations. This uses 2023H2 to choose
an ASSUMPTION, so must not call 2023H2 blind validation.
"""
from __future__ import annotations
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.r65_2023_dispersion_check import (
    SOURCE,ARTEConfig,ARTEOperationalTrainer,initial_geometry_and_rates,
    complete_bins,test_stat)
OUT=ROOT/"data/runtime/research/r65_2023_dispersion_grid.json"
PHI=(18.,35.,50.,75.,100.,150.,250.,500.,100000000.)
REPLICATES=768


def run(save=True):
    cfg=ARTEConfig(k=35,seed=42,development_start_year=2023,
                   development_end_year=2024,evaluation_year=2025)
    events=ARTEOperationalTrainer(cfg).load_events_csv(SOURCE)
    centers,_,_=initial_geometry_and_rates(events)
    a=ARTEOperationalTrainer._assign(events[["lon","lat"]].to_numpy(),centers)
    series,_=complete_bins(events,a,"2023-01-01","2024-01-01")
    pre=series[:13];post=series[13:]
    baseline=(pre.sum(axis=0)+.5)/(pre.sum()+35*.5)
    size=post.sum(axis=1)
    observed=test_stat(post,size,baseline)
    rng=np.random.default_rng(650300)
    values={}
    for phi in PHI:
        samples=[]
        for _ in range(REPLICATES):
            if phi>=1e8:
                sim=np.array([rng.multinomial(int(n),baseline) for n in size])
            else:
                sim=np.array([rng.multinomial(int(n),rng.dirichlet(phi*baseline)) for n in size])
            samples.append(test_stat(sim,size,baseline))
        values[str(int(phi))]={
            "median":round(float(np.median(samples)),2),
            "lower_5pct":round(float(np.quantile(samples,.05)),2),
            "upper_95pct":round(float(np.quantile(samples,.95)),2),
            "upper_tail_probability":round((1+sum(s>=observed for s in samples))/(REPLICATES+1),5),
        }
    candidate=min(PHI[:-1],key=lambda phi:abs(values[str(int(phi))]["median"]-observed))
    output={
        "schema":"crtf-r65-2023-only-overdispersion-prior-fit-v1",
        "not_blind":"2023H2 used to select candidate dispersion assumption",
        "observed_stabilized_pearson_discrepancy":round(observed,2),
        "grid":values,
        "closest_simulated_median_phi":candidate,
        "notes":[
            "This is a descriptive, simulation-based working concentration; no measured causal or constant parameter established.",
            "2023 spatial geometry uses whole 2023 and is not a blinded partition.",
            "Do not tune any hyperparameter on 2025/26 outcomes.",
            "Use separately generated calibration/evaluation synthetic trajectories at this fixed 2023-only candidate."
        ],
        "published":False}
    if save:
        OUT.write_text(json.dumps(output,ensure_ascii=False,indent=2),encoding="utf8")
    return output

if __name__=="__main__":
    obj=run()
    print(json.dumps({"observed":obj["observed_stabilized_pearson_discrepancy"],
                      "working_phi":obj["closest_simulated_median_phi"],
                      "grid":obj["grid"]},ensure_ascii=False))
