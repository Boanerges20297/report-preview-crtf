"""R5.1 aggregate audit, with matched-only subset and no event-level export."""
import json
from pathlib import Path
from statistics import mean

ROOT=Path(__file__).resolve().parents[1]
PATH=ROOT/"data/runtime/research/r51_matched_ablation.json"


def avg(values):
    v=[float(x) for x in values if x is not None]
    return round(mean(v),6) if v else None


def summarize(data):
    out={"status":data["status"],"matching":{
            "seeds":len(data["results"]),
            "eligible_seeds":sum(r["match_audit"]["comparison_permitted"]
                                 for r in data["results"]),
            "accepted_controls":sum(r["match_audit"]["accepted"]
                                    for r in data["results"]),
            "evaluated_proposals":sum(r["match_audit"]["candidates_evaluated"]
                                      for r in data["results"]),
            "area_l1_limit":data["settings"]["area_sorted_L1_max"],
            "support_l1_limit":data["settings"]["support_sorted_L1_max"],
            "best_gaps_by_seed":[{"seed":r["seed"],"gaps":r["match_audit"]["closest_training_gaps"]} for r in data["results"]]},
         "metrics":{},"pairwise":{}}
    for year in ("2025","2026B1"):
        out["metrics"][year]={}
        for measure,metric in (("critical","brier"),("critical","auc"),
                               ("heating","ap"),("cooling","ap")):
            label=f"{measure}.{metric}"
            scores={}
            for mode in ("one_lag","two_lags"):
                b=avg([r["baseline"][mode][year][measure][metric]
                       for r in data["results"]])
                sa=avg([r["sa"][mode][year][measure][metric]
                        for r in data["results"]])
                n=avg([c["scores"][mode][year][measure][metric]
                       for r in data["results"] for c in r["matched_nulls"]])
                sa_eligible=avg([r["sa"][mode][year][measure][metric]
                                 for r in data["results"]
                                 if r["match_audit"]["comparison_permitted"]])
                scores[mode]={"direct_baseline":b,"arte":sa,
                              "matched_null":n,"arte_on_eligible_seeds":sa_eligible}
            out["metrics"][year][label]=scores
        out["pairwise"][year]={}
        for mode in ("one_lag","two_lags"):
            wins=0;total=0;per_seed=[]
            for r in data["results"]:
                if not r["match_audit"]["comparison_permitted"]:
                    continue
                sa=r["sa"][mode][year]["critical"]["brier"]
                n=[c["scores"][mode][year]["critical"]["brier"]
                   for c in r["matched_nulls"]]
                per_seed.append({"seed":r["seed"],"arte":sa,
                                 "null_avg":avg(n),
                                 "arte_better_than":sum(sa<z for z in n),
                                 "matched_nulls":len(n)})
                total+=len(n)
                wins+=sum(sa<z for z in n)
            out["pairwise"][year][mode]={"wins":wins,"total":total,"seeds":per_seed}
    return out


if __name__=="__main__":
    study=json.loads(PATH.read_text(encoding="utf8"))
    print(json.dumps(summarize(study),ensure_ascii=False,indent=2))
