"""Summarize R6.1 as aggregate-only evidence; no individual crime locations."""
from __future__ import annotations

import json
from pathlib import Path
from statistics import mean

SOURCE=Path(__file__).resolve().parents[1]/"data/runtime/research/r61_four_arm_lambdarank.json"


def report(payload):
    output={}
    for key,records in payload["monthly_reports"].items():
        metrics=("ndcg_heating_at_20pct","ap_heating",
                 "capture_cvli_at_20pct","false_alert_fraction_top")
        diffs={}
        for metric in metrics:
            pairs=[(r["scores"]["ga_lambdarank"][metric],
                    r["scores"]["fixed_lambdarank"][metric]) for r in records]
            pairs=[(float(a),float(b)) for a,b in pairs if a is not None and b is not None]
            diffs[metric]={
                "mean_difference_ga_minus_fixed":round(mean(a-b for a,b in pairs),6),
                "ga_monthly_wins":sum(a>b for a,b in pairs),
                "fixed_monthly_wins":sum(a<b for a,b in pairs),
                "ties":sum(a==b for a,b in pairs),
                "compared_months":len(pairs),
            }
        output[key]={
            "monthly_queries":len(records),
            "future_cvli_sum_in_contiguous_calendar_months":sum(r["future_month_cvli"] for r in records),
            "heated_bairro_month_pairs":sum(r["heating_bairros"] for r in records),
            "ga_ranker_incremental_vs_fixed_ranker":diffs,
            "published_summary":payload["summary"][key]}
    output["ga_training_adaptations"]=payload["geometry_training_only_audit"]
    return output


if __name__=="__main__":
    x=json.loads(SOURCE.read_text(encoding="utf8"))
    print(json.dumps(report(x),ensure_ascii=False,indent=2))
