"""CRTF R4 precursor: training inertia vs future-year inertia across SA seeds.

NOT the canonical R4 falsification protocol: 2022 source remains missing
and temporal/geometric placebos have not been run. This is a 2023-24/
2025 methodological precursor showing transfer vs overfit.

No model, geometry or probability is promoted. Only aggregate metrics.
"""
from __future__ import annotations

from pathlib import Path
from hashlib import sha256
import json
import sys
import time

import numpy as np
from scipy.stats import spearmanr

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

from scripts.comparar_arte_sa import compare
from scripts.avaliar_ga_walkforward import SOURCE

SEEDS=(7,19,42,73,101)
OUT=ROOT/"data/runtime/research/r4_inercia_multiseed_2023_2025.json"


def run(*,source=SOURCE,seeds=SEEDS,iterations=500,save=False,output=OUT):
    seed_results=[]
    for seed in seeds:
        result=compare(source=source,seed=int(seed),
                       iterations=iterations,save=False)
        seed_results.append({
            "seed":int(seed),
            "training_inertia_kmeans_2024":round(result["training_inertia_2024"]["kmeans"],6),
            "training_inertia_sa_2024":round(result["training_inertia_2024"]["sa"],6),
            "evaluation_inertia_kmeans_2025":round(result["heldout_2025"]["kmeans"]["inertia"],6),
            "evaluation_inertia_sa_2025":round(result["heldout_2025"]["sa"]["inertia"],6),
            "evaluation_auc_kmeans_2025":round(result["heldout_2025"]["kmeans"]["discrimination_auc"],6),
            "evaluation_auc_sa_2025":round(result["heldout_2025"]["sa"]["discrimination_auc"],6),
            "evaluation_stability_kmeans_2025":round(result["heldout_2025"]["kmeans"]["stability"],6),
            "evaluation_stability_sa_2025":round(result["heldout_2025"]["sa"]["stability"],6),
            "area_changed_fraction_kmeans_to_sa":round(result["spatial_crosswalk"]["area_changed_percent"]/100,6),
            "training_events_reassigned_fraction":round(result["spatial_crosswalk"]["training_events_reassigned_percent"]/100,6),
            "objective_gain_on_training":round(result["objective_sa"]-result["objective_fixed"],6),
        })
    def mean(metric):
        return round(float(np.mean([r[metric] for r in seed_results])),6)
    def spearman(method):
        training=np.array([r[f"training_inertia_{method}_2024"] for r in seed_results])
        evaluation=np.array([r[f"evaluation_inertia_{method}_2025"] for r in seed_results])
        if len(set(training))<=1 or len(set(evaluation))<=1:
            return None
        return round(float(spearmanr(training,evaluation).statistic),6)

    result={
        "study":"CRTF R4 precursor - observed inertia transfer in a multi-seed SA study",
        "method":"ARTE SA500 vs KMeans35, training 2023-24; evaluate year 2025",
        "source_sha256":sha256(Path(source).read_bytes()).hexdigest(),
        "seeds":list(map(int,seeds)),
        "train_year_pairs":[2023,2024],
        "test_year":2025,
        "iterations_sa":iterations,
        "observed_pairs":seed_results,
        "descriptive_summary":{
            "mean_train_inertia_kmeans":mean("training_inertia_kmeans_2024"),
            "mean_train_inertia_sa":mean("training_inertia_sa_2024"),
            "mean_future_inertia_kmeans":mean("evaluation_inertia_kmeans_2025"),
            "mean_future_inertia_sa":mean("evaluation_inertia_sa_2025"),
            "mean_future_auc_kmeans":mean("evaluation_auc_kmeans_2025"),
            "mean_future_auc_sa":mean("evaluation_auc_sa_2025"),
            "mean_future_stability_kmeans":mean("evaluation_stability_kmeans_2025"),
            "mean_future_stability_sa":mean("evaluation_stability_sa_2025"),
            "mean_area_repartition_kmeans_to_sa_fraction":mean("area_changed_fraction_kmeans_to_sa"),
            "train_to_future_inertia_spearman_sa":spearman("sa"),
            "train_to_future_inertia_spearman_kmeans":spearman("kmeans"),
            "seeds_sa_auc_exceed_kmeans":sum(
                r["evaluation_auc_sa_2025"]>r["evaluation_auc_kmeans_2025"]
                for r in seed_results),
            "seeds_sa_future_inertia_exceed_kmeans":sum(
                r["evaluation_inertia_sa_2025"]>r["evaluation_inertia_kmeans_2025"]
                for r in seed_results),
            "seeds_sa_future_stability_exceed_kmeans":sum(
                r["evaluation_stability_sa_2025"]>r["evaluation_stability_kmeans_2025"]
                for r in seed_results),
        },
        "scientific_status":"EXPLORATORY_NOT_CANONICAL_R4",
        "limitations":[
            "This is NOT the preregistered R4 test of train-inertia discriminating null geometry controls.",
            "2022 is absent in the source; cannot reproduce the thesis' original 2022-24 split.",
            "Only five seeds share the same crime data; NOT independent samples.",
            "2025 has been inspected in prior work, so not a blind holdout.",
            "Metrics use relative territorial labels and cannot be interpreted as future crime probabilities.",
            "Placebo-temporal/geometric null tests still required for R4 causal specificity.",
            "No MySQL writes, no registry activation, no Telegram or screenshot publication."
        ],
    }
    if save:
        output=Path(output)
        output.parent.mkdir(parents=True,exist_ok=True)
        output.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf8")
    return result


if __name__=="__main__":
    d=run(save=True)
    print(json.dumps({"summary":d["descriptive_summary"],"status":d["scientific_status"]},
                     ensure_ascii=False,indent=2))
