"""R6.5 check whether 2023 fixed-share null is plausible in real CVLI.

Uses 2023 only, split first 13 complete fortnights to estimate shares,
last 13 for descriptive temporal instability. Polygons fit on full
2023: only share-rate temporal split, NOT a spatial blinded validation.
A deviation can reflect real changes OR reporting/geocoding variation;
it must NOT be called 'noise' or historical faction movement.
"""
from __future__ import annotations

import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.r65_multiscale_hierarchical_audit import (
    ARTEConfig,ARTEOperationalTrainer,SOURCE,initial_geometry_and_rates)
from scripts.r64_bocpd_poisson_backtest import complete_bins

OUTPUT=ROOT/"data/runtime/research/r65_2023_dispersion_diagnostic.json"
N_SIM=2048
DIRICHLET_CONCENTRATION=18.


def test_stat(block,totals,rates):
    expect=totals[:,None]*rates[None,:]
    # Stabilized Pearson discrepancy to avoid artificial infinity for
    # sparse territories; compared against EXACT same statistic in null.
    return float(((block-expect)**2/(expect+.5)).sum())


def run(save=True):
    cfg=ARTEConfig(k=35,seed=42,development_start_year=2023,
                   development_end_year=2024,evaluation_year=2025)
    data=ARTEOperationalTrainer(cfg).load_events_csv(SOURCE)
    centroids,_,_=initial_geometry_and_rates(data)
    label=ARTEOperationalTrainer._assign(
        data[["lon","lat"]].to_numpy(),centroids)
    blocks,end=complete_bins(data,label,"2023-01-01","2024-01-01")
    if len(blocks)!=26:
        raise AssertionError("Unexpected 2023 complete 14d windows")
    first=blocks[:13]
    last=blocks[13:]
    rates=(first.sum(axis=0)+.5)/(first.sum()+35*.5)
    n=last.sum(axis=1)
    observed=test_stat(last,n,rates)
    rng=np.random.default_rng(650023)
    null_iid=[]
    null_overdisp=[]
    for _ in range(N_SIM):
        simulated_iid=np.array([
            rng.multinomial(int(t),rates) for t in n])
        simulated_overdisp=np.array([
            rng.multinomial(int(t),rng.dirichlet(DIRICHLET_CONCENTRATION*rates))
            for t in n])
        null_iid.append(test_stat(simulated_iid,n,rates))
        null_overdisp.append(test_stat(simulated_overdisp,n,rates))
    p_iid=(1+sum(x>=observed for x in null_iid))/(N_SIM+1)
    p_disp=(1+sum(x>=observed for x in null_overdisp))/(N_SIM+1)
    output={
        "schema":"crtf-r65-2023-historical-share-instability-check-v1",
        "source":"2023 SSPDS verified only",
        "geometry":"fixed full-2023 geography, temporal split not geometry OOS",
        "first_half_bins":13,"second_half_bins":13,
        "events_first_half":int(first.sum()),
        "events_second_half":int(last.sum()),
        "observed_stabilized_pearson_discrepancy":round(observed,4),
        "stationary_multinomial_null_95pct":round(float(np.quantile(null_iid,.95)),4),
        "stationary_overdisp_phi18_null_95pct":round(float(np.quantile(null_overdisp,.95)),4),
        "mc_upper_tail_iid":round(float(p_iid),5),
        "mc_upper_tail_phi18":round(float(p_disp),5),
        "interpretation":"Descriptive data instability; cannot distinguish true regime shifts from heterogeneity, reporting, geocoding or spatial partition learning.",
        "publication_allowed":False,
    }
    if save:
        OUTPUT.write_text(json.dumps(output,indent=2,ensure_ascii=False),encoding="utf8")
    return output


if __name__=="__main__":
    print(json.dumps(run(),ensure_ascii=False))
