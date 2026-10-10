"""CRTF R5.4: pre-register an actually FUTURE untouched validation period.

This tool NEVER evaluates future events and NEVER promotes model snapshots.
Freeze deterministic 2027B1 design NOW, while the period hasn't started.
Fail-closed if provenance/chronological gates are not independently verified.
"""
from __future__ import annotations

import argparse
from datetime import date
from hashlib import sha256
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
PROTOCOL=ROOT/"docs/R54_HOLDOUT_2027B1_PROTOCOL.json"

TERMS={
    "schema":"crtf-r54-blind-protocol-v1",
    "state":"PRE_REGISTERED_NOT_READY",
    "target":{
        "municipality":"FORTALEZA","crime":"CVLI",
        "unit":"OFFICIAL_INDIVIDUAL_CVLI_VICTIM",
        "year":2027,"quadrimester":1,
        "start_inclusive":"2027-01-01",
        "end_inclusive":"2027-04-30",
        "not_before_evaluation":"2027-05-01"},
    "train":{
        "period_end_inclusive":"2026-12-31",
        "2022_policy":"REJECT unless individual SSPDS JSON provenance independently proven",
        "alternative_start":"2023-01-01",
        "source_admission":"confirmed individual official SSPDS provenance, reconciled unit and complete 2026 development periods",
        "no_target_events_in_training":True},
    "comparators":[
        "direct official bairro recent 90d and two homologous historical periods",
        "fixed independent spatial KMeans35",
        "ARTE-SA35 development-only",
        "adaptive GA35 sequential cutoffs, frozen within each forecast"
    ],
    "geometry":{
        "K":35,
        "seeds":[7,19,42,73,101],
        "municipal_projection":"EPSG:31984",
        "comparable_bairros_min_coverage":.98,
        "area_distribution_L1_limit":.08,
        "support_distribution_L1_limit":.16,
        "minimum_independent_spatial_controls_per_seed":2,
        "geometries_versioned_by_cutoff":True,
        "no_admin_AIS_as_training_boundaries":True,
        "topology_overlap_research_only_not_posthoc_selection":True},
    "evaluation":{
        "primary":"Brier of next-quadrimester relative P75 criticality on same covered official bairros",
        "secondary":[
            "heating conditional average precision",
            "cooling conditional average precision",
            "AUC next critical P75",
            "Capture@20pct of actual future CVLI victims, not ranks",
            "calibration audit and abstention rates"
        ],
        "future_period_selection_fixed_before_observation":True,
        "all_seeds_included_without_posthoc_favorite_selection":True,
        "report_seed_stratified_abstentions":True,
        "do_not_equate_P75_to_event_probability":True,
        "no_p_value_from_seed_or_quadrimester_pseudoreplication":True},
    "safety":{
        "no_operational_publication":True,
        "no_mysql_writes":True,
        "no_screenshot_contract_changes":True,
        "future_event_rows_never_exported_to_git":True,
        "future_model_not_retrained_on_target_year":True}
}


def canonical_digest(obj):
    return sha256(json.dumps(obj,ensure_ascii=False,sort_keys=True,
                              separators=(",",":")).encode("utf8")).hexdigest()


def payload():
    return {"protocol":TERMS,"protocol_sha256":canonical_digest(TERMS)}


def freeze(path=PROTOCOL):
    obj=payload()
    path=Path(path)
    if path.exists():
        existing=json.loads(path.read_text(encoding="utf8"))
        if existing!=obj:
            raise RuntimeError("Existing pre-registration differs; REFUSE overwrite")
        return obj,False
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(obj,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
    return obj,True


def gate(today, *, development_complete,official_provenance,
         future_complete,geometric_controls_per_seed):
    """Readiness only. Does NOT authorize scoring, deployment or calibration."""
    if isinstance(today,str):
        today=date.fromisoformat(today)
    if not isinstance(today,date):
        raise ValueError("Expected ISO date")
    if not isinstance(geometric_controls_per_seed,dict):
        raise ValueError("Need exact per-seed counts")
    reasons=[]
    if today<date(2027,5,1):
        reasons.append("FUTURE_HOLDOUT_PERIOD_NOT_CLOSED")
    if not development_complete:
        reasons.append("2026_DEVELOPMENT_NOT_COMPLETELY_RECONCILED")
    if not official_provenance:
        reasons.append("INDIVIDUAL_OFFICIAL_PROVENANCE_NOT_VERIFIED")
    if not future_complete:
        reasons.append("2027B1_EVENTS_NOT_FULLY_RECONCILED")
    for seed in TERMS["geometry"]["seeds"]:
        if geometric_controls_per_seed.get(seed,0)<2:
            reasons.append(f"INSUFFICIENT_INDEPENDENT_SPATIAL_CONTROLS_SEED_{seed}")
    return {
        "protocol_sha256":canonical_digest(TERMS),
        "prediction_scoring_permitted":False,  # gate only; separate verified evaluation needed
        "data_readiness":not reasons,
        "state":"CLOSED_NOT_READY" if reasons else "READY_FOR_INDEPENDENT_REVIEW_ONLY",
        "blocking_reasons":reasons,
    }


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("--freeze",action="store_true")
    cli.add_argument("--today",default=date.today().isoformat())
    args=cli.parse_args()
    if args.freeze:
        result,created=freeze()
        print(json.dumps({"freeze_created":created,
                          "protocol_sha256":result["protocol_sha256"],
                          "target":result["protocol"]["target"]},ensure_ascii=False))
    print(json.dumps(gate(args.today,development_complete=False,
                          official_provenance=False,future_complete=False,
                          geometric_controls_per_seed={7:2,19:0,42:0,73:0,101:0}),
                     ensure_ascii=False,indent=2))
