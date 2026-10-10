"""R6.11: run historical AIS version audit and produce EMPTY real regime truth ledger.

THIS IS A DATA-READINESS AUDIT, not another model. No CVLI outcome
regime labels are generated from R6.2–R6.10 model predictions or
heuristic crime-count thresholds. No 2027 outcome files opened.
"""
from __future__ import annotations
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.crtf.ais_version_audit import make_audit,comparable
from src.crtf.independent_episodes import (
    new_empty_ledger,validate_ledger,local_freeze_manifest)

OUT=ROOT/"data/runtime/research/r611_ais_and_ground_truth_readiness.json"
PROTOCOL=ROOT/"docs/R611_PROTOCOL_FREEZE_MANIFEST.json"


def run(save=True):
    geography=make_audit(ROOT)
    ledger=new_empty_ledger()
    validate_ledger(ledger)
    freeze=local_freeze_manifest()
    views={
      "legacy_2023_to_2024":comparable(start_date="2023-08-01",
                                     end_date="2024-08-01",
                                     has_contemporaneous_roster=True,
                                     verified_geometry_crosswalk=True),
      "legacy_2025_to_2026":comparable(start_date="2025-08-01",
                                     end_date="2026-08-01",
                                     has_contemporaneous_roster=True,
                                     verified_geometry_crosswalk=True),
      "name_change_alone_certifies_spatial_equivalence":False,
    }
    if any(views.values()):
        raise AssertionError("Administrative geography still lacks verified dated membership")
    required={
        "year_2023_legacy_roster":"2023 CONTEMPORANEOUS CVLI/CVP AIS ROSTER FOUND IN R6.12; FOUR NEIGHBORHOODS OMITTED IN TABLE, HISTORIC OFFICIAL POLYGONS STILL MISSING",
        "year_2024_2025_legacy_roster":"PUBLIC DOCUMENTS WITH MEMBERSHIP DISCREPANCIES",
        "year_2026_effective_legal_date":"PORTARIA SOURCE LOCATED, DATE/GEOMETRY NEED REVIEW",
        "2025_to_2026_verified_geometric_overlay":"NOT AVAILABLE",
        "2027_blind_regime_episodes":"NOT ACCESSED",
        "external_non_model_context_episodes":"NONE PROVIDED",
        "independent_cvli_regime_onset_truth":"NONE PROVIDED",
    }
    res={
       "schema":"crtf-r611-regime-truth-and-ais-version-readiness-v1",
       "executed":"2026-10-10",
       "activity":"RESEARCH READINESS, NO NEW MODEL FIT OR ALERT",
       "geographic_version_audit":geography,
       "independent_episode_ledger":ledger,
       "cross_year_comparisons_confirmatory_allowed":views,
       "missing_prerequisites":required,
       "draft_protocol_hash":freeze["fingerprint_sha256"],
       "number_independent_cvli_regime_labels":0,
       "can_calculate_reliable_true_positive_recall_on_real_regimes":False,
       "can_claim_2024_2025_out_of_time_tests_are_blind":False,
       "can_claim_cvp_explains_cvli_causally":False,
       "can_enable_screenshot_or_operational_alert":False,
       "2027_holdout_accessed":False,
       "next_steps":[
          "Obtain dated authoritative AIS roster/geometry for 2023 and 2025-2026",
          "Resolve 2025 internal source disagreements about area membership",
          "Capture independent episode evidence and blind dual-review only, separate from CRTF model outputs",
          "Freeze protocol externally before any genuinely unseen prospective evaluation",
          "Do not re-fit CVP/CVLI models just to maximize prior 2024/25 scores"
       ],
    }
    if save:
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(res,ensure_ascii=False,indent=2),encoding="utf8")
        # The protocol manifest has NO data about existing model output or unseen outcomes.
        PROTOCOL.write_text(json.dumps(freeze,ensure_ascii=False,indent=2),encoding="utf8")
    return res


if __name__=="__main__":
    q=run()
    print(json.dumps({
       "geo_bairros":q["geographic_version_audit"]["reference_geography_neighborhoods"],
       "unique_2025_2026_area_mapping":len(q["geographic_version_audit"]["code_permutation_only"]),
       "geographic_source_issues":q["geographic_version_audit"]["issue_counts"],
       "real_verified_regime_labels":q["number_independent_cvli_regime_labels"],
       "2023_2025_comparisons_confirmed":q["cross_year_comparisons_confirmatory_allowed"],
       "blockers":q["missing_prerequisites"],
       "draft_protocol_sha256":q["draft_protocol_hash"],
       "results":str(OUT),"protocol":str(PROTOCOL)},ensure_ascii=False))
