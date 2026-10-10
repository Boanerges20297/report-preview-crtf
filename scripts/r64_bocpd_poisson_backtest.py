"""CRTF R6.4 research benchmark: Gamma-Poisson BOCPD vs R6.2.

Independently generated synthetic onset=24 (known truth) and null
(no shift). Calibration only on synthetic null with 2023 source-derived
rates, never on 2025/26 results. Evaluate detection delay and spurious
episodes, then DESCRIBE real history without asserting ground truth.

No tuning to future evaluation years; fixed seed/protocol.
"""
from __future__ import annotations

import json
from hashlib import sha256
from pathlib import Path
import sys
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.r62_detectar_regimes_observados import (
    SOURCE,ARTEConfig,ARTEOperationalTrainer,K,SEED,
    KMeans,shape,load_fortaleza_boundary)
from src.crtf.bocpd import BOCPDPolicy,evaluate_online_counts,unique_alarm_episodes
from src.crtf.regime_detector import RegimeDetectionPolicy,detect_regime_changes

OUTPUT=ROOT/"data/runtime/research/r64_bocpd_poisson_audit.json"
P=BOCPDPolicy()
SYNTH_BINS=48
ONSET=24
FORTNIGHT_CITY_MEAN=28
CALIB_REPLICATES=64
BENCH_REPLICATES=24
CALIB_FWER=.05


def initial_geometry_and_rates(events):
    anchor=events.loc[events.event_time.lt(pd.Timestamp("2024-01-01"))].copy()
    if len(anchor)!=737 or not anchor.year.eq(2023).all():
        raise ValueError("Initial KMeans and synthetic rates must use 2023 only")
    boundary=load_fortaleza_boundary()
    locations=anchor[["lon","lat"]].to_numpy(dtype=float)
    centers=KMeans(n_clusters=K,random_state=SEED,n_init=10).fit(locations).cluster_centers_
    centers=ARTEOperationalTrainer._centroids_inside_boundary(
        centers,locations,shape(boundary))
    original=ARTEOperationalTrainer._assign(locations,centers)
    counts=np.bincount(original,minlength=K)
    rates=(counts+.5)/(counts.sum()+K*.5)
    target=int(np.argsort(counts)[-3])  # sizable support, predetermined from 2023 ONLY
    return centers,rates,target


def synthetic_path(rng,rates,target,scenario,*,bins=SYNTH_BINS,onset=ONSET):
    """Full multinomial allocation conditional on municipal totals.

    A real territorial count is part of the city total. Using this
    simulator exposes the Poisson+city-offset misspecification to test.
    """
    if scenario not in {"null","up","down","city_surge"}:
        raise ValueError("Unexpected synthetic scenario")
    n=rng.poisson(FORTNIGHT_CITY_MEAN,bins)
    if scenario=="city_surge":
        n[onset:]=rng.poisson(FORTNIGHT_CITY_MEAN*1.8,bins-onset)
    after=rates.copy()
    if scenario in ("up","down"):
        after[target]*=(3. if scenario=="up" else .30)
        after/=after.sum()
    counts=np.array([
        rng.multinomial(int(city),rates if t<onset else after)
        for t,city in enumerate(n)],dtype=int)
    return counts


def calibration_threshold(rates,target):
    """One global max-score null threshold across K regions × 48 bins.

    Simulated no-change baseline does not establish real-world false alarm
    control; only guarantees calibrated simulations under their assumptions.
    """
    rng=np.random.default_rng(61441)
    maxima=[]
    for _ in range(CALIB_REPLICATES):
        counts=synthetic_path(rng,rates,target,"null")
        run=evaluate_online_counts(counts,threshold=1e-12,policy=P)
        maxima.append(max((e["recent_break_probability"] for e in run["events"]),default=0.))
    # Constrain floor to avoid fragile outcomes with small simulation sample.
    threshold=float(max(.50,np.quantile(maxima,1-CALIB_FWER,method="higher")))
    return threshold,maxima


def r62_episodes(counts,*,every_bins=2):
    """R6.2 original candidate criterion on same synthetic disjoint 14d bins.

    Monthly-like 28-day checks are 1/2 the alert opportunities of BOCPD.
    Record this unequal sampling cadence in all comparison outputs.
    """
    policy=RegimeDetectionPolicy(windows=7,window_days=14,
        min_city_events_per_window=12,bootstrap_replicates=200)
    events=[]
    for t in range(6,len(counts),every_bins):
        subset=counts[t-6:t+1]
        if (subset.sum(axis=1)<12).any():
            continue
        res=detect_regime_changes(subset,cutoff=(pd.Timestamp("2023-01-01")+pd.Timedelta(days=(t+1)*14)),
                                  policy=policy,seed=42)
        for k,v in enumerate(res["territories"]):
            if v["status"].startswith("candidate_"):
                events.append({
                    "bin_index":t,"territory_index":k,
                    "direction":"up" if "upward" in v["status"] else "down",
                    "recent_break_probability":1.-v["scan_bh_qvalue"]})
    return unique_alarm_episodes(events,cooldown_bins=3)


def event_metrics(episodes,*,target,onset,scenario):
    """Delay to first target-direction alarm; episodes not raw flags."""
    if scenario in {"up","down"}:
        correct=scenario
        candidates=[e for e in episodes if e["territory_index"]==target and
                    e["direction"]==correct and e["first_bin_index"]>=onset]
        first=min((e["first_bin_index"] for e in candidates),default=None)
        delay=(first-onset+1)*P.window_days if first is not None else None
        spurious=sum(1 for e in episodes if
                    e["first_bin_index"]<onset or
                    e["territory_index"]!=target or e["direction"]!=correct)
        return {"detected":first is not None,"delay_days":delay,
                "spurious_episodes":spurious,"total_episodes":len(episodes)}
    return {"detected":False,"delay_days":None,
            "spurious_episodes":len(episodes),"total_episodes":len(episodes)}


def evaluate_synthetic(rates,target,threshold):
    rng=np.random.default_rng(640061)
    output={}
    for scenario in ("null","up","down","city_surge"):
        stats={"BOCPD":[],"R62":[]}
        for rep in range(BENCH_REPLICATES):
            counts=synthetic_path(rng,rates,target,scenario)
            b=unique_alarm_episodes(
                evaluate_online_counts(counts,threshold=threshold,policy=P)["events"])
            r=r62_episodes(counts)
            stats["BOCPD"].append(event_metrics(b,target=target,onset=ONSET,scenario=scenario))
            stats["R62"].append(event_metrics(r,target=target,onset=ONSET,scenario=scenario))
        output[scenario]={}
        for method,rows in stats.items():
            detected=sum(r["detected"] for r in rows)
            observed_delays=[r["delay_days"] for r in rows if r["delay_days"] is not None]
            output[scenario][method]={
                "replications":len(rows),
                "target_detected_replicates":detected if scenario in ("up","down") else None,
                "detection_rate":round(detected/len(rows),4) if scenario in ("up","down") else None,
                "median_delay_days_detected_only":float(np.median(observed_delays)) if observed_delays else None,
                "spurious_episode_count":sum(r["spurious_episodes"] for r in rows),
                "mean_spurious_episodes_per_replication":round(float(np.mean(
                    [r["spurious_episodes"] for r in rows])),4),
                "fraction_replications_any_spurious":round(float(np.mean(
                    [r["spurious_episodes"]>0 for r in rows])),4),
            }
    return output


def complete_bins(events,assigned,start,end,*,window_days=P.window_days):
    """Full half-open non-overlap periods only; excludes incomplete last bin."""
    start=pd.Timestamp(start);end=pd.Timestamp(end)
    if start.tzinfo is not None or end.tzinfo is not None or start>=end:
        raise ValueError("Invalid chronology")
    bins=int((end-start).days//window_days)
    ends=start+pd.Timedelta(days=bins*window_days)
    if bins<=0:
        raise ValueError("No full bins")
    visible=events.event_time.ge(start)&events.event_time.lt(ends)
    dates=events.loc[visible,"event_time"]
    labels=np.asarray(assigned,dtype=int)[visible.to_numpy()]
    positions=((dates-start).dt.total_seconds()//
               (window_days*86400)).astype(int).to_numpy()
    out=np.zeros((bins,K),dtype=int)
    np.add.at(out,(positions,labels),1)
    if out.sum()!=int(visible.sum()):
        raise AssertionError("Nonconservative temporal aggregation")
    return out,ends


def evaluate_real(events,assigned,threshold):
    """Observational ONLY, no independent future-regime labels used."""
    mat,exclusive_end=complete_bins(
        events,assigned,"2024-01-01","2026-05-01")
    result=evaluate_online_counts(mat,threshold=threshold,policy=P)
    episodes=unique_alarm_episodes(result["events"])
    # Stay aggregated for privacy; diagnostics retained only locally.
    return {
        "first_bin_start":"2024-01-01",
        "last_complete_bin_end_exclusive":str(exclusive_end.date()),
        "bin_days":P.window_days,
        "bins":len(mat),"regions":K,
        "city_total_included":int(mat.sum()),
        "first_signal_after_2023_geometry":True,
        "flag_count":len(result["events"]),
        "unique_directional_episodes":len(episodes),
        "ascending_episodes":sum(x["direction"]=="up" for x in episodes),
        "descending_episodes":sum(x["direction"]=="down" for x in episodes),
        "note":"Historical flags NOT confirmed regime onsets; cannot calculate empirical accuracy/delay."}


def run(*,save=False):
    if not SOURCE.exists():
        raise FileNotFoundError("Verified SSPDS source missing")
    cfg=ARTEConfig(k=K,seed=SEED,development_start_year=2023,
        development_end_year=2024,evaluation_year=2025)
    events=ARTEOperationalTrainer(cfg).load_events_csv(SOURCE)
    years={int(k):int(v) for k,v in events.groupby("year").size().items()}
    if years!={2023:737,2024:834,2025:743,2026:168}:
        raise ValueError("Source volume changed; fail closed")
    centers,rates,target=initial_geometry_and_rates(events)
    threshold,calibration=calibration_threshold(rates,target)
    synthetic=evaluate_synthetic(rates,target,threshold)
    assigned=ARTEOperationalTrainer._assign(
        events[["lon","lat"]].to_numpy(dtype=float),centers)
    real=evaluate_real(events,assigned,threshold)
    output={
        "schema":"crtf-r64-bocpd-poisson-synthetic-and-real-audit-v1",
        "status":"EXPLORATORY_INDEPENDENT_SYNTHETIC_ONSET_ONLY",
        "verified_source_sha256":sha256(SOURCE.read_bytes()).hexdigest(),
        "source_year_counts":{str(k):int(v) for k,v in years.items()},
        "policy":{
            "window_days":P.window_days,
            "hazard":P.hazard,
            "gamma_prior_shape":P.prior_alpha,
            "gamma_prior_rate":P.prior_beta,
            "global_alarm_threshold_from_2023_null_model":round(threshold,6),
            "threshold_calibration_null_simulations":CALIB_REPLICATES,
            "nominal_simulated_familywise_false_alarm":CALIB_FWER,
            "null_synthetic_max_score_95pct":round(float(np.quantile(calibration,.95)),6),
            "target_region_defined_from_2023_only":True,
            "r62_frequency":"every two 14d bins, 28d; BOCPD every 14d, so speed comparisons are exploratory",
            "mock_data_used":"synthetic simulations ONLY for method validation; real historical output from authentic SSPDS",
        },
        "synthetic_idealized":synthetic,
        "real_retrospective_observed":real,
        "critical_limitations":[
            "Poisson+city count exposure only approximates share data because target is part of city total.",
            "Synthetic iid constant shares and city totals do not reproduce real spatial overdispersion, autocorrelation or reporting error.",
            "Real 2024/25/26 already examined; NO ground truth and NO prospective detection performance claims.",
            "Threshold calibrated to SIMULATED no-change model using 2023 spatial rates, never 2025/26; nominal 5pct applies to that model alone.",
            "R62 and BOCPD run at different cadence; delays cannot be compared naively.",
            "No 2027B1 future outcomes accessed or used.",
            "No use for operational patrol, enforcement or individual risk."],
        "deployment_allowed":False,
    }
    if save:
        OUTPUT.parent.mkdir(parents=True,exist_ok=True)
        OUTPUT.write_text(json.dumps(output,indent=2,ensure_ascii=False),encoding="utf8")
    return output


if __name__=="__main__":
    x=run(save=True)
    print(json.dumps({"policy":x["policy"],
         "synthetic_idealized":x["synthetic_idealized"],
         "real_retrospective_observed":x["real_retrospective_observed"]},ensure_ascii=False))
