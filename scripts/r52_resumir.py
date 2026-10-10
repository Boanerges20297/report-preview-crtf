"""Compact non-sensitive R5.2 training-only feasibility summary."""
from __future__ import annotations
import json
from pathlib import Path
from statistics import median

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/"data/runtime/research/r52_spatial_overlap_feasibility.json"


def median_or_none(values):
    return round(median(values),6) if values else None


def summarize(study):
    results=study["results"]
    raw=[c for r in results for c in r["raw_controls"]]
    matched=[c for r in results for c in r["conditioned_controls"]]
    a=[x for x in raw if x["matching_feasible"]]
    b=[x for x in matched if x["matching_feasible"]]
    def diagnostics(rows):
        return {
            "count":len(rows),
            "median_assignment_agreement":median_or_none(
                [v["assignment_agreement"] for v in rows]),
            "median_centroid_alignment_km":median_or_none(
                [v["centroid_alignment_km"] for v in rows]),
            "median_area_L1":median_or_none(
                [v.get("gap_area",v.get("area_l1")) for v in rows]),
            "median_support_L1":median_or_none(
                [v.get("gap_support",v.get("support_l1")) for v in rows])}
    return {
        "schema":study["schema"],"training_only":True,
        "constraints":{"area_L1_max":study["settings"]["fixed_area_l1_threshold"],
                       "support_L1_max":study["settings"]["fixed_support_l1_threshold"]},
        "aggregate":study["aggregate"],
        "raw_pure_spatial":diagnostics(a),
        "conditionally_marginal_matched":diagnostics(b),
        "all_raw":diagnostics(raw),
        "per_seed":[{
            "seed":r["seed"],"raw_match":r["raw_feasible"],
            "optimized_match":r["conditioned_feasible"],
            "best_raw_joint":r["best_raw_joint"],
            "minimum_raw_area":r["min_raw_area_l1"],
            "minimum_raw_support":r["min_raw_support_l1"],
        } for r in results],
        "raw_matched_families":[x["family"] for x in a],
        "sampling_note":"controls and starts share training data; counts are not statistical sample size"}


if __name__=="__main__":
    print(json.dumps(summarize(json.loads(SOURCE.read_text(encoding="utf8"))),
                     ensure_ascii=False,indent=2))
