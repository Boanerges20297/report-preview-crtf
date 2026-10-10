"""Summarize precomputed aggregate R5 output, without accessing event rows."""
import json
from pathlib import Path
from statistics import mean, median

ROOT=Path(__file__).resolve().parents[1]
PATH=ROOT/"data/runtime/research/r5_independent_transition.json"


def collect(rows, group, year, kind, metric):
    if group=="baseline":
        return [r["baseline"][year][kind][metric] for r in rows]
    if group=="sa":
        return [r["sa"][year][kind][metric] for r in rows]
    return [c["scores"][year][kind][metric] for r in rows
            for c in r["independent_controls"]]


def average_defined(seq):
    good=[v for v in seq if v is not None]
    return round(mean(good),6) if good else None


def summary(result):
    rows=result["results"]
    summaries={}
    for year in ("2025","2026B1"):
        period={}
        for metric_group,metric in (
            ("next_critical","brier"),
            ("next_critical","auc"),
            ("next_critical","ap"),
            ("heating_conditional","ap"),
            ("cooling_conditional","ap")):
            key=f"{metric_group}.{metric}"
            period[key]={group:average_defined(collect(rows,group,year,metric_group,metric))
                         for group in ("baseline","sa","null")}
        comparisons=[]
        for row in rows:
            sa=row["sa"][year]["next_critical"]["brier"]
            controls=[c["scores"][year]["next_critical"]["brier"]
                      for c in row["independent_controls"]]
            comparisons.append({"seed":row["seed"],
                                "sa_beats_n":sum(sa<control for control in controls),
                                "controls_n":len(controls),
                                "sa_brier":sa,"null_brier_mean":round(mean(controls),6)})
        period["brier_pairwise_by_seed"]=comparisons
        period["sa_better_than_controls_count"]=sum(v["sa_beats_n"] for v in comparisons)
        period["controls_count"]=sum(v["controls_n"] for v in comparisons)
        summaries[year]=period
    areas=[c["signature_gap"]["area_sorted_L1"] for r in rows
           for c in r["independent_controls"]]
    support=[c["signature_gap"]["support_sorted_L1"] for r in rows
             for c in r["independent_controls"]]
    summaries["marginal_gap_medians"]={
        "area_sorted_L1":round(median(areas),6),
        "support_sorted_L1":round(median(support),6)}
    summaries["transition_counts_sample"]=rows[0]["sa"]["2025"]["observed_transition_counts"]
    return summaries


if __name__=="__main__":
    result=json.loads(PATH.read_text(encoding="utf8"))
    print(json.dumps(summary(result),indent=2,ensure_ascii=False))
