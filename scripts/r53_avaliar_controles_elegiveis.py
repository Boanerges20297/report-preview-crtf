"""R5.3 -- strictly gated external-target evaluation of R5.2 eligible controls.

Candidate selection is exactly R5.2 and is COMPLETE before any future score
is computed. One matched control family contains spatial-only initializations;
the other was conditioned on ARTE training marginals and is NOT independent
of every ARTE summary. Only seed-strata with >=2 eligible controls may
compare. Data evaluated are ALREADY INSPECTED, never a blind holdout.
This module never emits event rows or individual coordinates.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.r4_2022_candidate_placebos import SEEDS,load_research_cohort
from scripts.r51_pareamento_ablacao import paired_temporal_ablation
from scripts.r52_support_comum import audit_seed,historical_only,OUTPUT as R52_OUTPUT
from scripts.r5_independent_transitions import (
    direct_period_history,projected_period_history)
from scripts.sspds.neighborhoods import official_bairros
from src.crtf.arte.bairro_crosswalk import build_bairro_crosswalk
from src.crtf.boundary import load_fortaleza_boundary

OUT=ROOT/"data/runtime/research/r53_controlled_comparisons.json"
MIN_MATCHED_CONTROLS=2
PERIODS=("2025","2026B1")
MODES=("one_lag","two_lags")
FAMILIES=(
    ("pure_spatial","_raw_eligible_geometries"),
    ("conditioned_on_sa_marginals","_conditioned_eligible_geometries"),
)


def eligibility_gate(count,minimum=MIN_MATCHED_CONTROLS):
    if minimum<2:
        raise ValueError("Require at least two matched controls per seed")
    if count<0:
        raise ValueError("Negative eligible count")
    return {"eligible_controls":int(count),
            "minimum_required":int(minimum),
            "comparison_permitted":bool(count>=minimum),
            "reason":("COMPARABLE_WITHIN_SEED_EXPLORATORY_ONLY"
                      if count>=minimum else "ABSTAIN_INSUFFICIENT_PURE_OR_MATCHED_CONTROLS")}


def compare_one_metric(candidate, controls, *, period,mode,target="critical",metric="brier"):
    if len(controls)<MIN_MATCHED_CONTROLS:
        raise ValueError("Comparison forbidden: too few training-eligible controls")
    value=candidate[mode][period][target][metric]
    nulls=[control["scores"][mode][period][target][metric] for control in controls]
    clean=[float(x) for x in nulls if x is not None]
    if value is None or len(clean)!=len(nulls):
        return {"candidate":value,"null_mean":None,
                "candidate_better_than_n":None,"controls_n":len(nulls),
                "reason":"METRIC_UNDEFINED"}
    smaller=metric=="brier"
    return {"candidate":round(float(value),6),
            "null_mean":round(float(np.mean(clean)),6),
            "candidate_better_than_n":int(sum(
                float(value)<x if smaller else float(value)>x for x in clean)),
            "controls_n":len(clean),"lower_is_better":smaller}


def check_training_audit_against_r52(expected,seed,audit):
    prior=next((r for r in expected["results"] if int(r["seed"])==int(seed)),None)
    if prior is None:
        raise ValueError("R5.2 checkpoint did not audit seed")
    for field in ("raw_attempted","raw_valid","raw_feasible",
                  "conditioned_feasible","conditioned_attempted"):
        if int(prior[field])!=int(audit[field]):
            raise ValueError(f"R5.2 selection changed for seed {seed}: {field}")
    for family in ("raw_controls","conditioned_controls"):
        if len(prior[family])!=len(audit[family]):
            raise ValueError("R5.2 control universe changed")
        for index,(a,b) in enumerate(zip(prior[family],audit[family])):
            if set(a)!=set(b):
                raise ValueError(f"R5.2 {family} changed field structure")
            for field in a:
                left,right=a[field],b[field]
                if isinstance(left,float) and isinstance(right,float):
                    equivalent=abs(left-right)<=1e-8
                else:
                    equivalent=left==right
                if not equivalent:
                    raise ValueError(
                        f"R5.2 {family} selection differs from frozen audit: "
                        f"item {index} field {field}: saved={left} replay={right}")
    return True


def evaluate(*, seeds=SEEDS, iterations=500,variants=2,top=4,moves=32,
             save=False):
    if len(seeds)!=len(set(seeds)) or not seeds:
        raise ValueError("Unique nonempty list of research seeds required")
    if not R52_OUTPUT.is_file():
        raise FileNotFoundError("Run R5.2 frozen selection audit first")
    previous=json.loads(R52_OUTPUT.read_text(encoding="utf8"))
    expected={
        "iterations_sa":iterations,"raw_variants_per_weighted_mode":variants,
        "optimization_starts_per_seed":top,
        "optimization_moves_per_start":moves}
    for k,v in expected.items():
        if previous["settings"][k]!=v:
            raise ValueError(f"R5.2 frozen selection parameter changed: {k}")
    events,source=load_research_cohort()
    # A JSON checkpoint stringifies integer year keys (e.g. 2023 -> "2023").
    # Normalize representation, NEVER waive the provenance comparison.
    normalized_source=json.loads(json.dumps(source))
    if previous["source_provenance"]!=normalized_source:
        raise ValueError("R5.2 training cohort changed; refuse future scoring")
    dev=historical_only(events.loc[events.year.between(2022,2024)].copy())
    boundary=load_fortaleza_boundary()
    names,codes,poly,_=official_bairros()
    bairros=list(zip(codes,names,poly))
    outputs=[]
    for seed in seeds:
        # The ONLY selection call: accepts development data and city polygon,
        # not an evaluation frame, target or metric.
        audit=audit_seed(dev,boundary,seed=seed,iterations=iterations,
                         raw_variants=variants,top_starts=top,moves=moves,
                         return_geometries=True)
        # Abort BEFORE evaluating any future data if selection diverges.
        clean={k:v for k,v in audit.items() if not k.startswith("_")}
        check_training_audit_against_r52(previous,seed,clean)
        pure=audit["_raw_eligible_geometries"]
        conditional=audit["_conditioned_eligible_geometries"]
        if len(pure)!=clean["raw_feasible"] or len(conditional)!=clean["conditioned_feasible"]:
            raise RuntimeError("Eligible geometry object count mismatches R5.2 audit")
        sa=audit["_arte_geometry"]
        coverage=build_bairro_crosswalk(sa,bairros).bairro_coverage_fraction>=.98
        if int(coverage.sum())!=120:
            raise ValueError("Unexpected official neighborhood coverage")
        direct=direct_period_history(events,bairros,coverage=coverage)
        baseline={mode:paired_temporal_ablation(direct,mode=mode)
                  for mode in MODES}
        sa_regions=projected_period_history(events,sa,bairros,coverage=coverage)
        sa_scores={mode:paired_temporal_ablation(direct,sa_regions,mode=mode)
                   for mode in MODES}
        families={}
        for name,key in FAMILIES:
            selected=audit[key]
            gate=eligibility_gate(len(selected))
            evaluated=[]
            if gate["comparison_permitted"]:
                for label,geometry in selected:
                    region=projected_period_history(
                        events,geometry,bairros,coverage=coverage)
                    scores={mode:paired_temporal_ablation(direct,region,mode=mode)
                            for mode in MODES}
                    evaluated.append({"generator_family":label,"scores":scores})
            pair={}
            if gate["comparison_permitted"]:
                for period in PERIODS:
                    pair[period]={}
                    for mode in MODES:
                        pair[period][mode]={
                            "critical_brier":compare_one_metric(
                                sa_scores,evaluated,period=period,mode=mode),
                            "critical_auc":compare_one_metric(
                                sa_scores,evaluated,period=period,mode=mode,
                                metric="auc"),
                            "heating_ap":compare_one_metric(
                                sa_scores,evaluated,period=period,mode=mode,
                                target="heating",metric="ap"),
                            "cooling_ap":compare_one_metric(
                                sa_scores,evaluated,period=period,mode=mode,
                                target="cooling",metric="ap")}
            families[name]={
                "gate":gate,"comparison":pair,
                "controls":evaluated}
        result={"seed":int(seed),"official_bairros":int(coverage.sum()),
                "candidate_baseline":baseline,
                "candidate_arte":sa_scores,
                "matching_audit":{
                    "pure_eligible":clean["raw_feasible"],
                    "conditioned_eligible":clean["conditioned_feasible"],
                    "raw_attempted":clean["raw_attempted"],
                    "conditioned_attempted":clean["conditioned_attempted"]},
                "families":families}
        outputs.append(result)
        pure_brier=(families["pure_spatial"]["comparison"]
                   .get("2025",{}).get("two_lags",{}).get("critical_brier"))
        condition_brier=(families["conditioned_on_sa_marginals"]["comparison"]
                         .get("2025",{}).get("two_lags",{}).get("critical_brier"))
        print(f"SEED {seed}: pure {len(pure)} (gate {families['pure_spatial']['gate']['comparison_permitted']}), "
              f"conditional {len(conditional)} (gate {families['conditioned_on_sa_marginals']['gate']['comparison_permitted']}); "
              f"ARTE 2025 Brier {sa_scores['two_lags']['2025']['critical']['brier']:.6f}; "
              f"pure={pure_brier}; conditional={condition_brier}",flush=True)
    result={
        "schema":"crtf-r53-comparisons-v1",
        "status":"EXPLORATORY_ALREADY_SEEN_EVALUATION_NOT_CONFIRMATORY",
        "cohort":source,
        "parameters":{
            "R52_selection_unchanged":expected,
            "eligible_per_seed_gate":MIN_MATCHED_CONTROLS,
            "evaluation_periods":list(PERIODS),
            "feature_modes":list(MODES),
            "training_time_fence":"2022-2024 spatial selection; 2024 final classifier labels",
            "family_independence":{
                "pure_spatial":"generator uses no SA coordinates, objectives or margins; eligibility gate DOES use the SA training area/support marginals; selected subset is NOT statistically unconditional",
                "conditioned_on_sa_marginals":"generator starts spatially, then is tuned to SA training area/support marginals; NOT independent of all SA training information"},
            "comparisons_only_when_gate_passed":True,
            "evaluation_2025_already_explored":True,
            "2026b1_sensitivity_only":True},
        "results":outputs,
        "summary":{
            "pure_matched_seeds":sum(r["families"]["pure_spatial"]["gate"]["comparison_permitted"] for r in outputs),
            "conditionally_matched_seeds":sum(r["families"]["conditioned_on_sa_marginals"]["gate"]["comparison_permitted"] for r in outputs),
            "pure_controls_scored":sum(len(r["families"]["pure_spatial"]["controls"]) for r in outputs),
            "conditioned_controls_scored":sum(len(r["families"]["conditioned_on_sa_marginals"]["controls"]) for r in outputs)},
        "limitations":[
            "No blind holdout: 2025/2026B1 previously inspected and nonindependent neighborhoods/periods.",
            "Neither conditional nor pure controls equalize local geography/topology.",
            "2022 candidate lacks individual verified SSPDS JSON provenance.",
            "Controls are not independent time replicates; no p-value.",
            "Relative P75 labels are not calibrated CVLI incidence probabilities.",
            "No model, public risk score, screenshot or active registry publication."],
        "publication_allowed":False}
    if save:
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding="utf8")
    return result


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("--seeds",nargs="+",type=int,default=list(SEEDS))
    cli.add_argument("--iterations",type=int,default=500)
    cli.add_argument("--variants",type=int,default=2)
    cli.add_argument("--top",type=int,default=4)
    cli.add_argument("--moves",type=int,default=32)
    cli.add_argument("--save-research",action="store_true")
    opts=cli.parse_args()
    ans=evaluate(seeds=opts.seeds,iterations=opts.iterations,
                 variants=opts.variants,top=opts.top,moves=opts.moves,
                 save=opts.save_research)
    print(json.dumps({"status":ans["status"],"summary":ans["summary"],
                      "publication_allowed":ans["publication_allowed"]},
                     ensure_ascii=False))
