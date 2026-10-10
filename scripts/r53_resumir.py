"""Summarize R5.3 from aggregate JSON only; no raw event output."""
from __future__ import annotations

import json
from pathlib import Path
from statistics import mean

ROOT=Path(__file__).resolve().parents[1]
PATH=ROOT/"data/runtime/research/r53_controlled_comparisons.json"


def rounded_average(v):
    good=[float(x) for x in v if x is not None]
    return round(mean(good),6) if good else None


def summarize(study):
    records=study["results"]
    out={"status":study["status"],"summary":study["summary"],
         "outcomes":{}}
    for period in ("2025","2026B1"):
        period_summary={}
        for family in ("pure_spatial","conditioned_on_sa_marginals"):
            pair=[]
            for row in records:
                f=row["families"][family]
                if not f["gate"]["comparison_permitted"]:
                    continue
                score=f["comparison"][period]["two_lags"]
                pair.append({
                    "seed":row["seed"],
                    "n_controls":f["gate"]["eligible_controls"],
                    "critical_brier":score["critical_brier"],
                    "heating_ap":score["heating_ap"],
                    "cooling_ap":score["cooling_ap"],
                    "critical_auc":score["critical_auc"],
                })
            period_summary[family]={
                "eligible_seeds":len(pair),
                "arte_beats_control_mean_brier_seeds":sum(
                    r["critical_brier"]["candidate"]<r["critical_brier"]["null_mean"]
                    for r in pair),
                "arte_pairwise_brier_wins":sum(
                    r["critical_brier"]["candidate_better_than_n"] for r in pair),
                "pairwise_controls":sum(r["n_controls"] for r in pair),
                "per_seed":pair}
        period_summary["direct_baseline_brier"]=rounded_average(
            [r["candidate_baseline"]["two_lags"][period]["critical"]["brier"]
             for r in records])
        period_summary["arte_brier_all_seeds"]=rounded_average(
            [r["candidate_arte"]["two_lags"][period]["critical"]["brier"]
             for r in records])
        out["outcomes"][period]=period_summary
    return out


if __name__=="__main__":
    result=json.loads(PATH.read_text(encoding="utf8"))
    print(json.dumps(summarize(result),ensure_ascii=False,indent=2))
