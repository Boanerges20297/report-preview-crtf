"""R6.12 produce conservative documentary roster coverage audit.

Outputs are descriptive coverage diagnostics only. Actual old/new AIS
polygon versions do NOT exist as authorized local files in this task.
Do not create an official crosswalk from labels or IPSLANFOR 2019 masks.
"""
from __future__ import annotations
from pathlib import Path
from hashlib import sha256
import json
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.crtf.ais_roster_coverage import compare_to_2026,ROSTER_2023_LEGACY
from src.crtf.independent_episodes import new_empty_ledger,validate_ledger

OUT=ROOT/"data/runtime/research/r612_archival_2023_roster_coverage.json"


def run(*,save=True):
    findings=compare_to_2026(ROOT)
    ledger=new_empty_ledger()
    assert validate_ledger(ledger)
    assert findings["full_historical_ais_geometric_crosswalk_ready"] is False
    result={
       "schema":"crtf-r612-contemporaneous-2023-doc-roster-audit-v1",
       "status":"PARTIAL_DOCUMENTARY_COVERAGE_ONLY_NONCONFIRMATORY",
       "audit":findings,
       "source_2023_roster_fingerprint_sha256":sha256(
           json.dumps(ROSTER_2023_LEGACY,sort_keys=True,ensure_ascii=False).encode("utf8")
       ).hexdigest(),
       "real_confirmed_cvli_change_episodes":0,
       "context_documents_automatically_promoted_to_regime":0,
       "does_not_infer_future_or_current_crime_risk":True,
       "holds_2027_unread":True,
       "blockers":[
           "No separate period-dated authoritative geo-file of each AIS version",
           "2023 SSPDS statistical list omits four reference bairros; contemporaneous independent official narratives confirm AIS of three but do not certify boundaries",
           "2026 published AIS08 list omits Praia de Iracema; a 2026 dated official incident contradicts that omission",
           "No formal independent expert review of documented CVLI regime onsets and durations",
           "2026 Portaria effective date and digital annex boundary versions not authenticated locally",
       ],
       "recommendation":"Treat 2023 list omissions as source documentation issues, not evidence of territory moves. Use common independent 121-bairro reference ONLY for events individually geocoded with verified provenance; do not allocate CVP AIS aggregates to bairros. Maintain R6.9/10 exploratorily.",
       "operational_use_allowed":False,
    }
    if save:
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding="utf8")
    return result


if __name__=="__main__":
    r=run()
    audit=r["audit"]
    print(json.dumps({
        "source_2023_listed":audit["source_2023_listed_bairros"],
        "source_2026_listed":audit["source_2026_listed_bairros"],
        "reference":audit["reference_bairros"],
        "missing_2023":audit["2023_not_listed"],
        "missing_2026":audit["2026_not_listed"],
        "common_listed":audit["common_listed_bairros"],
        "common_area_fraction":audit["reference_coverage_common_listed_fraction"],
        "name_code_conflicts":len(audit["same_code_permutation_disagreements_among_listed_bairros"]),
        "real_labels":r["real_confirmed_cvli_change_episodes"],
        "cannot_claim_same_official_polygons":not audit["area_identity_certified"],
        "result_file":str(OUT),
    },ensure_ascii=False))
