"""Summarize R6.3 paired months and avoid treating overlaps as independent."""
from __future__ import annotations
import json
from pathlib import Path

P=Path(__file__).resolve().parents[1]/"data/runtime/research/r63_sustained_shift_rankers.json"
j=json.loads(P.read_text(encoding="utf-8"))
print("train",j["training"],"graph",j["graph"])
for label,report in j["evaluation"].items():
    rows=report["individual_month_metrics"]
    a="lightgbm_xendcg_no_neighbors"
    b="lightgbm_xendcg_with_neighbors"
    x="xgboost_lambdamart_with_neighbors"
    print(label,"months",len(rows),"positive in month",[q["positive_sustained_rise"] for q in rows])
    for method in [a,b,x,"catboost_yetirank_with_neighbors","small_mlp_with_neighbors","relative_momentum","recent_volume"]:
        score=report["scores"][method]
        print(method,"AP",score["ap"],"nDCG@20",score["ndcg_at20"],"P20",score["precision_at20"])
    for metric in ("ap","ndcg_at20","precision_at20"):
        obs=[(q["methods"][a][metric],q["methods"][b][metric]) for q in rows
             if q["methods"][a][metric] is not None and q["methods"][b][metric] is not None]
        print(metric,"no-neighbors wins",sum(left>right for left,right in obs),
              "neighbors wins",sum(right>left for left,right in obs),
              "ties",sum(left==right for left,right in obs))
