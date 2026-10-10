"""R6.2: actual historical trend/break observations on official SSPDS CVLI.

Fixed 35-center KMeans 2023-only; no tuning on later outcomes, no GA
changes, no snapshots activated. Replay chronological first-of-month
cutoffs 2024/2025 and 2026B1 to test whether detector produces actual
evidence or rightfully abstains. NEVER equate candidate breaks to crimes
that would have been predicted.
"""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from shapely.geometry import shape

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.avaliar_ga_walkforward import SOURCE
from src.crtf.arte.config import ARTEConfig
from src.crtf.arte.operational import ARTEOperationalTrainer
from src.crtf.boundary import load_fortaleza_boundary
from src.crtf.regime_detector import (
    RegimeDetectionPolicy,disjoint_territory_bins,detect_regime_changes)

OUTPUT=ROOT/"data/runtime/research/r62_observed_break_trend.json"
SEED=42
K=35


def run(*,save=False,cutoffs=None):
    if not SOURCE.is_file():
        raise FileNotFoundError("Verified official source missing")
    datahash=sha256(SOURCE.read_bytes()).hexdigest()
    cfg=ARTEConfig(k=K,seed=SEED,kmeans_n_init=10,
                   development_start_year=2023,development_end_year=2024,
                   evaluation_year=2025)
    events=ARTEOperationalTrainer(cfg).load_events_csv(SOURCE)
    counts_year={int(k):int(v) for k,v in events.groupby("year").size().items()}
    if counts_year!={2023:737,2024:834,2025:743,2026:168}:
        raise ValueError("Verified cohort changed; do not proceed")
    anchor=events.loc[events.event_time.lt(pd.Timestamp("2024-01-01"))].copy()
    if len(anchor)!=737 or not anchor.year.eq(2023).all():
        raise ValueError("KMeans reference uses only proven 2023 events")
    boundary=load_fortaleza_boundary()
    coords=KMeans(n_clusters=K,random_state=SEED,n_init=10).fit(
        anchor[["lon","lat"]].to_numpy()).cluster_centers_
    centers=ARTEOperationalTrainer._centroids_inside_boundary(
        coords,anchor[["lon","lat"]].to_numpy(),shape(boundary))
    # Assignment over a historical source is permitted ONLY because
    # disjoint_territory_bins filters all event rows at each strict cutoff.
    assigned=ARTEOperationalTrainer._assign(
        events[["lon","lat"]].to_numpy(dtype=float),centers)
    if cutoffs is None:
        cutoffs=tuple(pd.date_range("2024-01-01","2026-05-01",freq="MS"))
    policy=RegimeDetectionPolicy()
    output=[]
    for day in cutoffs:
        day=pd.Timestamp(day)
        if day>pd.Timestamp("2026-05-01"):
            raise ValueError("2026 after B1 is incomplete; cannot run")
        histogram=disjoint_territory_bins(events,assigned,K,day,policy)
        report=detect_regime_changes(histogram,cutoff=day,seed=SEED,policy=policy)
        monthly={
            "as_of_exclusive":str(day.date()),
            "city_cvli_in_observed_210d":report["city_cvli_visible"],
            "status_counts":report["status_counts"],
            "candidate_change_details":[
                {
                    "territory_id":v["territory_id"],
                    "direction":v["status"],
                    "bh_qvalue":v["scan_bh_qvalue"],
                    "last60d_cvli":v["last_60d_cvli"],
                    "prev90d_cvli":v["prev_90d_cvli"],
                    "last60d_share_ratio":v["last60d_share_ratio_to_pre_scan"],
                } for v in report["territories"] if v["status"].startswith("candidate_")
            ],
        }
        output.append(monthly)
        print(f"{monthly['as_of_exclusive']}: {monthly['status_counts']}",flush=True)
    status_total=Counter()
    for result in output:
        status_total.update(result["status_counts"])
    result={
        "schema":"crtf-r62-historical-regime-detection-audit-v1",
        "status":"OBSERVED_TREND_AND_CHANGEPOINT_CANDIDATES_NOT_VALIDATED_PREDICTIONS",
        "verified_source_sha256":datahash,
        "verified_years":{str(k):int(v) for k,v in counts_year.items()},
        "geography":"KMeans35 fixed from 2023 official source ONLY",
        "policy":{
            "window_count":policy.windows,"window_days":policy.window_days,
            "min_city_events_per_bin":policy.min_city_events_per_window,
            "change_bh_fdr_per_cutoff":policy.change_fdr,
            "bootstrap_replicates":policy.bootstrap_replicates,
            "minimum_share_shift_ratio":policy.meaningful_ratio,
            "trend_posterior_threshold":policy.trend_probability,
            "trend_share_ratio":policy.trend_meaningful_ratio,
            "not_a_forecast":True},
        "summary":{
            "cutoffs":len(output),
            "tested_territories":K,
            "all_territory_cutoff_status_counts":dict(status_total),
            "cutoffs_with_candidate_breaks":sum(
                bool(x["candidate_change_details"]) for x in output),
        },
        "monthly_diagnostics":output,
        "critical_limitations":[
            "Candidate historical changepoints are retrospective, not prediction of future break.",
            "BH is per-cutoff only: repeated monthly scanning still introduces sequential multiple looks.",
            "CVLI counts are low; trend screen is not significance corrected.",
            "Fixed 2023 KMeans for comparability; changing GA boundaries requires intersection-version mapping.",
            "2025 and 2026B1 were inspected previously; no prospective holdout claim.",
            "Not operational, not a calibrated risk of crime or a causal migration claim."],
        "published":False}
    if save:
        OUTPUT.parent.mkdir(parents=True,exist_ok=True)
        OUTPUT.write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding="utf8")
    return result


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--save-research",action="store_true")
    a=p.parse_args()
    res=run(save=a.save_research)
    print(json.dumps({"status":res["status"],"summary":res["summary"],
                      "published":False},ensure_ascii=False))
