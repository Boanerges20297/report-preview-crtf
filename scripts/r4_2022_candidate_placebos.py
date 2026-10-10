"""R4 research sensitivity: 2022 matched-but-unproven candidate, 2023-25 verified.

ISOLATED in-memory scientific sensitivity, never canonical training.
Frozen ARTE-SA versus KMeans, movement-matched geometric nulls, temporal
placebos shuffling coordinates between 2024 and 2025 WITHIN season (q).
No writes outside ignored data/runtime/research when explicitly requested.
"""
from __future__ import annotations
import argparse
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from shapely.geometry import Point, shape

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.avaliar_ga_walkforward import SOURCE
from src.crtf.arte.config import ARTEConfig
from src.crtf.arte.operational import ARTEOperationalTrainer
from src.crtf.arte.trainer import ARTETrainer, _km_to_lonlat_delta
from src.crtf.boundary import filter_events_to_boundary, load_fortaleza_boundary

CANDIDATE = ROOT / "data/raw/cvli_2022_mysql_candidato_nao_comprovado.csv"
AUDIT = ROOT / "data/runtime/research/cvli_2022_candidato_auditoria.json"
OUT = ROOT / "data/runtime/research/r4_2022_candidate_placebos.json"
PROVENANCE = "MYSQL_AGGREGADO_923_923_SEM_JSON"
SEEDS = (7, 19, 42, 73, 101)

@dataclass(frozen=True)
class FrozenCenters:
    centroids: np.ndarray
    geometry_version: str

def load_research_cohort():
    source_digest = sha256(SOURCE.read_bytes()).hexdigest()
    candidate_digest = sha256(CANDIDATE.read_bytes()).hexdigest()
    audit = json.loads(AUDIT.read_text(encoding="utf-8-sig"))
    if audit["candidate_local_file_sha256"] != candidate_digest:
        raise ValueError("2022 candidate changed since official count audit")
    if audit["provenance_tag"] != PROVENANCE or audit["rows"]["records"] != 2970:
        raise ValueError("Unexpected research candidate audit")
    raw = pd.read_csv(CANDIDATE, low_memory=False)
    if len(raw) != 2970 or raw["id_evento"].duplicated().any():
        raise ValueError("2022 technical IDs not unique")
    if not raw["nivel_proveniencia"].eq(PROVENANCE).all():
        raise ValueError("Mixed candidate provenance")
    capital = raw.loc[(raw["cidade"].astype(str).str.strip().str.upper() == "FORTALEZA")
                      & (raw["tipo"].astype(str).str.upper() == "CVLI")].copy()
    if len(capital) != 850:
        raise ValueError("Unexpected 2022 Fortaleza candidate count")
    capital["event_time"] = pd.to_datetime(capital["data"], errors="raise")
    capital["lat"] = pd.to_numeric(capital["latitude"], errors="raise")
    capital["lon"] = pd.to_numeric(capital["longitude"], errors="raise")
    if not capital["event_time"].dt.year.eq(2022).all():
        raise ValueError("Candidate contains non-2022 dates")
    capital["year"] = 2022
    capital["quadrimester"] = ((capital.event_time.dt.month - 1) // 4 + 1).astype(int)
    cols = ["event_time", "year", "quadrimester", "lon", "lat"]
    capital = filter_events_to_boundary(capital[cols], load_fortaleza_boundary())
    cfg = ARTEConfig(development_start_year=2022, development_end_year=2024,
                     evaluation_year=2025)
    verified = ARTEOperationalTrainer(cfg).load_events_csv(SOURCE)
    verified = verified.loc[verified.year.between(2023, 2026), cols]
    counts = verified.groupby("year").size().to_dict()
    if counts != {2023: 737, 2024: 834, 2025: 743, 2026: 168}:
        raise ValueError(f"Verified source unexpectedly changed: {counts}")
    events = pd.concat([capital[cols], verified], ignore_index=True)
    events = events.sort_values(["event_time","lon","lat"],kind="mergesort").reset_index(drop=True)
    if not (840 <= len(capital) <= 850):
        raise ValueError("Too many candidate points outside Fortaleza")
    return events, {"2022_research_candidate_raw_fortaleza": 850,
                    "2022_research_candidate_within_IBGE": len(capital),
                    "verified_by_year": counts,
                    "source_verified_sha256": source_digest,
                    "candidate_unverified_sha256": candidate_digest}

def year_pair_critical_flags(frame, centers, trainer):
    """Hold each year's spatial CVLI pattern fixed; derive critical flags per q.
    Temporal NULL later scrambles only identity correspondence across years."""
    assigned = trainer._assign(frame[["lon", "lat"]].to_numpy(dtype=float), centers)
    flags = []
    for q in (1, 2, 3):
        pair = []
        for year in (2024, 2025):
            mask = ((frame.year == year) & (frame.quadrimester == q)).to_numpy()
            counts = np.bincount(assigned[mask], minlength=trainer.config.k)
            ranks = trainer.state_engine.percentile_ranks(
                {f"A{i+1:02d}":float(v) for i,v in enumerate(counts)})
            pair.append(np.array([ranks[f"A{i+1:02d}"] >=
                                  trainer.config.critical_threshold
                                  for i in range(trainer.config.k)], dtype=bool))
        flags.append(tuple(pair))
    return flags

def temporal_label_placebo_inertia(flags, rng):
    """Permute 2025 territory identities independently per quadrimester.
    Preserves 2024/25 counts, prevalence, season and exact geometry;
    destroys only identity-matched persistence, the quantity under R4."""
    prior = np.concatenate([pair[0] for pair in flags])
    future = np.concatenate([rng.permutation(pair[1]) for pair in flags])
    return (float(future[prior].mean()) if prior.any() else 0.0) - (
        float(future[~prior].mean()) if (~prior).any() else 0.0)

def spatial_placebo(initial, learned, boundary, rng):
    """Random directions with the same per-centroid displacement magnitudes
    as the SA candidate from frozen KMeans. Reject movements outside city."""
    shifted = initial.copy()
    moved = 0
    distances = np.linalg.norm((learned-initial) *
               np.array([111.1*np.cos(np.radians(initial[:, 1])).mean(), 110.574]), axis=1)
    polygon = shape(boundary)
    for i, distance in enumerate(distances):
        if distance < 1e-10:
            continue
        for _ in range(30):
            dx, dy = _km_to_lonlat_delta(float(distance),
                        float(rng.uniform(0, 2*np.pi)), float(initial[i, 1]))
            target = initial[i] + np.array([dx, dy])
            if polygon.covers(Point(float(target[0]), float(target[1]))):
                shifted[i] = target
                moved += 1
                break
    return FrozenCenters(shifted, "GEOMETRIC_NULL_MATCHED_MOVEMENT"), moved

def one_quadrimester_inertia(frame, centers, trainer, before=2025, after=2026, q=1):
    """Single season memory sensitivity; not comparable to 3-season annual inertia."""
    assigned = trainer._assign(frame[["lon", "lat"]].to_numpy(dtype=float), centers)
    flags = []
    sizes = []
    for year in (before, after):
        mask = ((frame.year == year) & (frame.quadrimester == q)).to_numpy()
        counts = np.bincount(assigned[mask], minlength=trainer.config.k)
        ranks = trainer.state_engine.percentile_ranks(
            {f"A{i+1:02d}":float(v) for i,v in enumerate(counts)})
        flags.append(np.array([ranks[f"A{i+1:02d}"] >=
                              trainer.config.critical_threshold
                              for i in range(trainer.config.k)], dtype=bool))
        sizes.append(int(mask.sum()))
    prior, future = flags
    if min(sizes) == 0:
        raise ValueError("Incomplete yearly quadrimester")
    return {"inertia":round((float(future[prior].mean()) if prior.any() else 0.0) -
                            (float(future[~prior].mean()) if (~prior).any() else 0.0),6),
            "events_2025B1":sizes[0], "events_2026B1":sizes[1]}

def evaluate(*, seeds=SEEDS, iterations=500, null_repetitions=40,
             save=False, out=OUT):
    if null_repetitions < 3:
        raise ValueError("At least three placebo repetitions required")
    events, provenance = load_research_cohort()
    boundary = load_fortaleza_boundary()
    records = []
    for seed in seeds:
        cfg = ARTEConfig(k=35, seed=int(seed), kmeans_n_init=10,
                         development_start_year=2022, development_end_year=2024,
                         evaluation_year=2025, annealing_iterations=int(iterations))
        trainer = ARTETrainer(cfg)
        initial = trainer.initialize_kmeans(events)
        fixed = FrozenCenters(initial, f"KMEANS_2022_24_{seed}")
        optimized = trainer.fit(events, study_boundary_geojson=boundary,
                geometry_version=f"R4_RESEARCH_2022CANDIDATE_SA_{seed}")
        learned = np.asarray(optimized.geometry.centroids)
        sa = FrozenCenters(learned, f"SA_2022CANDIDATE_{seed}")
        fixed_train = trainer.evaluate_year(events, fixed, 2024)
        sa_train = trainer.evaluate_year(events, sa, 2024)
        fixed_future = trainer.evaluate_year(events, fixed, 2025)
        sa_future = trainer.evaluate_year(events, sa, 2025)
        fixed_2026b1 = one_quadrimester_inertia(events, initial, trainer)
        sa_2026b1 = one_quadrimester_inertia(events, learned, trainer)
        rng = np.random.default_rng(int(seed) + 20221010)
        temporal = []
        geometric = []
        valid_moves = []
        temporal_flags = year_pair_critical_flags(events, learned, trainer)
        for j in range(null_repetitions):
            temporal.append(temporal_label_placebo_inertia(temporal_flags, rng))
            candidate, moved = spatial_placebo(initial, learned, boundary, rng)
            geometric.append(trainer.evaluate_year(events, candidate, 2025)["inertia"])
            valid_moves.append(moved)
        def null_stats(values, observed):
            ar = np.asarray(values, dtype=float)
            return {"mean": round(float(ar.mean()), 6),
                    "q05": round(float(np.quantile(ar, .05)), 6),
                    "q95": round(float(np.quantile(ar, .95)), 6),
                    "observed_exceeds_null_fraction":round(float((observed > ar).mean()), 6),
                    "one_sided_empirical_tail_descriptive":
                        round(float((1+(ar >= observed).sum())/(len(ar)+1)), 6)}
        records.append({
            "seed": int(seed), "development_events": int(events.year.le(2024).sum()),
            "fixed_train_inertia_2024": round(fixed_train["inertia"], 6),
            "sa_train_inertia_2024": round(sa_train["inertia"], 6),
            "fixed_evaluation_inertia_2025": round(fixed_future["inertia"], 6),
            "sa_evaluation_inertia_2025": round(sa_future["inertia"], 6),
            "fixed_evaluation_auc_2025": round(fixed_future["discrimination_auc"], 6),
            "sa_evaluation_auc_2025": round(sa_future["discrimination_auc"], 6),
            "sa_training_objective": round(optimized.best_objective.score, 6),
            "2026B1_fixed_same_q_year_memory": fixed_2026b1,
            "2026B1_sa_same_q_year_memory": sa_2026b1,
            "temporal_placebo_sa_inertia_2025": null_stats(temporal, sa_future["inertia"]),
            "geometric_placebo_inertia_2025": null_stats(geometric, sa_future["inertia"]),
            "spatial_placebo_centroids_moved_mean":round(float(np.mean(valid_moves)),2),
        })
        print(f"SEED {seed}: training inertia K={fixed_train['inertia']:.4f} SA={sa_train['inertia']:.4f}; "
              f"2025 K={fixed_future['inertia']:.4f} SA={sa_future['inertia']:.4f}; "
              f"temporal null={np.mean(temporal):.4f}; geometric null={np.mean(geometric):.4f}",flush=True)
    sa_train_values=[r["sa_train_inertia_2024"] for r in records]
    sa_future_values=[r["sa_evaluation_inertia_2025"] for r in records]
    spearman_descriptive=(round(float(spearmanr(sa_train_values,sa_future_values).statistic),6)
                          if len(records) >= 3 else None)
    result = {
        "experiment":"R4 2022 candidate sensitivity, fixed 2022-24, evaluation 2025 and 2026B1",
        "status":"EXPLORATORY_NONCANONICAL_2022_UNVERIFIED_NO_MODEL_PROMOTION",
        "provenance":provenance,
        "source_admission_policy":"2022 is never fed to production CSV loaders; research-only in-memory cohort",
        "parameters":{"seeds":list(seeds), "sa_iterations":iterations,
                      "null_repetitions_per_seed":null_repetitions,
                      "spatial_null":"random orientations matched KMeans-to-SA centroid distances",
                      "temporal_null":"permute 2025 critical-territory identity independently per quadrimester against 2024, preserving true counts, season and geometry"},
        "results":records,
        "summary":{"mean_training_inertia_sa":round(float(np.mean([r["sa_train_inertia_2024"] for r in records])),6),
                   "mean_future_inertia_sa":round(float(np.mean([r["sa_evaluation_inertia_2025"] for r in records])),6),
                   "mean_future_inertia_fixed":round(float(np.mean([r["fixed_evaluation_inertia_2025"] for r in records])),6),
                   "sa_beats_fixed_future_count":sum(r["sa_evaluation_inertia_2025"]>r["fixed_evaluation_inertia_2025"] for r in records),
                   "spearman_descriptive_sa_train_vs_future_across_seeds":spearman_descriptive,
                   "mean_2026b1_sa_single_q_inertia":round(float(np.mean([r["2026B1_sa_same_q_year_memory"]["inertia"] for r in records])),6),
                   "mean_2026b1_fixed_single_q_inertia":round(float(np.mean([r["2026B1_fixed_same_q_year_memory"]["inertia"] for r in records])),6),
                   "sa_beats_fixed_2026b1_count":sum(r["2026B1_sa_same_q_year_memory"]["inertia"]>r["2026B1_fixed_same_q_year_memory"]["inertia"] for r in records)},
        "limitations":[
            "2022: 923/923 matching public city-month totals but NO independent event-level provenance.",
            "2025 and 2026B1 were already inspected and are NOT fresh blind holdouts.",
            "2026B1 uses just one completed quadrimester of 104 verified CVLI, so its inertia is not comparable in magnitude to annual three-period inertia.",
            "Temporal placebo permutes year-to-year territory identity, not location or annual counts; it is not an independent future year.",
            "Spatial placebo matches centroid displacement magnitude but not territory-level shape/support.",
            "Five random seeds share a single cohort; do not interpret null tails as frequentist confirmatory p-values.",
            "R4 original preregistered criterion and prospectively unseen external years are not yet satisfied.",
            "Only aggregate research diagnostics. No MySQL, no active registry, no screenshot, no Telegram, no Git push."
        ]
    }
    if save:
        path = Path(out)
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf8")
    return result

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--iterations",type=int,default=500)
    parser.add_argument("--nulls",type=int,default=40)
    parser.add_argument("--seeds",type=int,nargs="+",default=list(SEEDS))
    parser.add_argument("--save-research",action="store_true")
    args=parser.parse_args()
    result=evaluate(seeds=args.seeds,iterations=args.iterations,
                    null_repetitions=args.nulls,save=args.save_research)
    print(json.dumps({"status":result["status"],"summary":result["summary"],
                      "provenance":result["provenance"]},ensure_ascii=False,indent=2))
