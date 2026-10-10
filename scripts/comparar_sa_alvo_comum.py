"""SA500 vs KMeans35 future CVLI in SAME official 121-bairro targets.

Five seeds; same 2023-24 development, 2025/B1-2026 temporal evaluation.
Candidate geometries may each define own learned territorial regimes, but
THIS report uses identical external future events per bairro across arms.
Purely exploratory, 2022 missing, screenshot risk not validated.
"""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path
import json
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

from src.crtf.arte.trainer import ARTETrainer
from src.crtf.arte.config import ARTEConfig
from src.crtf.arte.operational import ARTEOperationalTrainer
from src.crtf.boundary import load_fortaleza_boundary
from scripts.avaliar_ga_walkforward import (
    SOURCE,CALENDAR,CHECKPOINTS,CONFIG,attach_fixed_bairros,common_target_checkpoint
)

SEEDS=(7,19,42,73,101)
OUT=ROOT/"data/runtime/research/sa_vs_fixed_common_target_2025_2026.json"


def compare(*,source=SOURCE,seeds=SEEDS,iterations=500,save=False,out=OUT):
    source=Path(source)
    diagnostic=ARTEOperationalTrainer(CONFIG).load_events_csv(source)
    diagnostic,names,centers=attach_fixed_bairros(diagnostic)
    summaries={}
    rows=[]
    for seed in seeds:
        cfg=ARTEConfig(k=35,seed=int(seed),kmeans_n_init=10,
            development_start_year=2023,development_end_year=2024,
            evaluation_year=2025,annealing_iterations=iterations)
        trainer=ARTETrainer(cfg)
        # Same geospatial event cohort as the GA, not a broader raw-city label.
        scientific=ARTEOperationalTrainer(cfg).load_events_csv(source)
        original=trainer.initialize_kmeans(scientific)
        optimized=trainer.fit(scientific,study_boundary_geojson=load_fortaleza_boundary(),
                              geometry_version=f"ARTE-SA-{seed}-research")
        old_geography=original
        sa_geography=np.array(optimized.geometry.centroids,dtype=float)
        for period,start,end in CALENDAR:
            for d in CHECKPOINTS:
                fixed=common_target_checkpoint(
                    diagnostic,names,centers,old_geography,start,end,d)
                sa=common_target_checkpoint(
                    diagnostic,names,centers,sa_geography,start,end,d)
                if (fixed["future_events_total"]!=sa["future_events_total"] or
                    fixed["future_positive_bairros"]!=sa["future_positive_bairros"]):
                    raise RuntimeError("Common future target mismatch")
                rows.append({
                    "seed":int(seed),"period":period,"checkpoint_day":d,
                    "future_events":fixed["future_events_total"],
                    "fixed":fixed["territory_rank"],
                    "sa":sa["territory_rank"],
                    "past90":fixed["prior90_bairro_volume"],
                })
        sample=[r for r in rows if r["seed"]==int(seed)]
        def avg(x,field):
            return round(float(np.mean([r[x][field] for r in sample])),5)
        summaries[str(seed)]={
            "mean_capture_at20_fixed":avg("fixed","capture_future_events_top20pct"),
            "mean_capture_at20_sa":avg("sa","capture_future_events_top20pct"),
            "mean_capture_at20_past90":avg("past90","capture_future_events_top20pct"),
            "mean_auc_future_any_fixed":avg("fixed","roc_auc_future_any"),
            "mean_auc_future_any_sa":avg("sa","roc_auc_future_any"),
            "sa_objective_training":round(optimized.best_objective.score,6),
        }
    report={
        "experiment":"SA35 vs KMeans35: common external 121 bairro future CVLI targets",
        "source_sha256":sha256(source.read_bytes()).hexdigest(),
        "training":"2023-2024, excluding 2025-2026",
        "evaluation":[x[0] for x in CALENDAR],
        "checkpoints":list(CHECKPOINTS),
        "seeds":list(seeds),
        "iterations_sa":iterations,
        "target":"observed future CVLI events after checkpoint in the same 121 official bairros",
        "predictions":"territorial ranks from counts observed up to checkpoint, not calibrated crime probabilities",
        "summary_by_seed":summaries,
        "rows":rows,
        "status":"RESEARCH_ONLY_UNBLINDED_2025_2026_INCOMPLETE_2022",
        "limitations":[
            "2022 canonical missing from source; cannot reproduce original SuperTese.",
            "2025 and 2026 have already been inspected; results are exploratory.",
            "Four time periods, checkpoints not independent samples.",
            "Predictor is count rank, not full CRTF probabilistic transition model.",
            "No CVP; no screenshot payload or operational map activation.",
        ],
    }
    if save:
        out=Path(out)
        out.parent.mkdir(parents=True,exist_ok=True)
        out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    return report


if __name__=="__main__":
    r=compare(save=True)
    print(json.dumps({"summary":r["summary_by_seed"],"status":r["status"]},
                     ensure_ascii=False,indent=2))
