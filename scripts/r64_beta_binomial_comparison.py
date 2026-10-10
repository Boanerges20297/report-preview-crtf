"""R6.4 conditional Beta-Binomial BOCPD vs previous Poisson benchmark.

Reuses EXACT SAME independently seeded synthetic paths and source,
but calibrates a SEPARATE threshold under the 2023-based null.
No retraining or model choice on 2025/26 outcomes. R62 comparison
already exists in the preceding R6.4 audit.
"""
from __future__ import annotations

import json
from pathlib import Path
import sys

import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.r64_bocpd_poisson_backtest import (
    SOURCE,ARTEConfig,ARTEOperationalTrainer,SEED,
    initial_geometry_and_rates,synthetic_path,
    BENCH_REPLICATES,CALIB_REPLICATES,CALIB_FWER,P,
    evaluate_real,complete_bins,event_metrics)
from src.crtf.bocpd import evaluate_online_counts,unique_alarm_episodes

OUT=ROOT/"data/runtime/research/r64_bocpd_beta_binomial_comparison.json"


def conditional_calibrate(rates,target):
    rng=np.random.default_rng(61441)
    maxscores=[]
    for _ in range(CALIB_REPLICATES):
        c=synthetic_path(rng,rates,target,"null")
        rows=evaluate_online_counts(
            c,threshold=1e-12,policy=P,family="beta_binomial")["events"]
        maxscores.append(max((r["recent_break_probability"] for r in rows),default=0.))
    threshold=max(.5,float(np.quantile(maxscores,1-CALIB_FWER,method="higher")))
    return threshold,maxscores


def compare_synthetic(rates,target,threshold):
    rng=np.random.default_rng(640061)
    output={}
    for scenario in ("null","up","down","city_surge"):
        rows=[]
        for _ in range(BENCH_REPLICATES):
            c=synthetic_path(rng,rates,target,scenario)
            ev=evaluate_online_counts(
                c,threshold=threshold,policy=P,family="beta_binomial")["events"]
            ep=unique_alarm_episodes(ev)
            rows.append(event_metrics(ep,target=target,onset=24,scenario=scenario))
        delays=[x["delay_days"] for x in rows if x["delay_days"] is not None]
        det=sum(x["detected"] for x in rows)
        output[scenario]={
            "replications":len(rows),
            "target_detected_replicates":det if scenario in ("up","down") else None,
            "detection_rate":round(det/len(rows),4) if scenario in ("up","down") else None,
            "median_delay_days_detected_only":float(np.median(delays)) if delays else None,
            "spurious_episode_count":sum(x["spurious_episodes"] for x in rows),
            "mean_spurious_episodes_per_replication":round(float(np.mean(
                [x["spurious_episodes"] for x in rows])),4),
            "fraction_replications_any_spurious":round(float(np.mean(
                [x["spurious_episodes"]>0 for x in rows])),4),
        }
    return output


def run(*,save=True):
    previous=ROOT/"data/runtime/research/r64_bocpd_poisson_audit.json"
    if not previous.is_file():
        raise FileNotFoundError("Run Poisson+R62 comparison first")
    initial=json.loads(previous.read_text(encoding="utf8"))
    cfg=ARTEConfig(k=35,seed=SEED,development_start_year=2023,
                   development_end_year=2024,evaluation_year=2025)
    events=ARTEOperationalTrainer(cfg).load_events_csv(SOURCE)
    center,rates,target=initial_geometry_and_rates(events)
    threshold,maxima=conditional_calibrate(rates,target)
    synthetic=compare_synthetic(rates,target,threshold)
    labels=ARTEOperationalTrainer._assign(
        events[["lon","lat"]].to_numpy(dtype=float),center)
    hist,end=complete_bins(events,labels,"2024-01-01","2026-05-01")
    flags=evaluate_online_counts(
        hist,threshold=threshold,policy=P,family="beta_binomial")["events"]
    epis=unique_alarm_episodes(flags)
    real={"bins":len(hist),"full_bins_end_exclusive":str(end.date()),
          "cvli_in_complete_bins":int(hist.sum()),
          "historical_flags":len(flags),
          "directional_episodes":len(epis),
          "up":sum(e["direction"]=="up" for e in epis),
          "down":sum(e["direction"]=="down" for e in epis)}
    payload={
        "schema":"crtf-r64-conditional-betabinomial-comparison-v1",
        "status":"SYNTHETIC_VALIDATION_ONLY_REAL_FLAGS_UNCONFIRMED",
        "policy":"Beta-Binomial conjugate share model, same hazard .03846 and 14d bins",
        "threshold":round(threshold,6),
        "calibration_null_reps":CALIB_REPLICATES,
        "nominal_simulated_fwer":CALIB_FWER,
        "synthetic":synthetic,
        "real_retrospective":real,
        "comparison_poisson":initial["synthetic_idealized"],
        "caveats":[
            "Same synthetic scenarios with predetermined RNG paths; synthetic is not real crime regime ground truth.",
            "Null calibration only to stationary iid simulated conditional multinomial data; no real-world FWER claim.",
            "2025/26 already examined; no threshold fitting to their outcomes.",
            "Small sample and repeated windows; no prospective evidence or operational alerts.",
            "2027 holdout embargo unchanged; no deploy or MySQL writes."],
        "publish":False,
    }
    if save:
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding="utf8")
    return payload


if __name__=="__main__":
    x=run()
    print(json.dumps({"threshold":x["threshold"],
                      "synthetic":x["synthetic"],
                      "real_retrospective":x["real_retrospective"]},
                     ensure_ascii=False))
