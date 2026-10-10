"""CRTF R6.11 — versioned AIS provenance, NOT automatic historical equivalence.

R6.9 and R6.10 used an exploratory 10-group crosswalk from
2026 membership + public 2025 descriptions. That does NOT certify
unchanged official boundaries in 2023. This module makes uncertain
sources fail closed before accepting confirmatory geographic trends.

No historical crime data is re-assigned with a newer AIS code.
"""
from __future__ import annotations
from dataclasses import dataclass
from datetime import date
from hashlib import sha256
from pathlib import Path
import json
import re

from .cvp_historical_crosswalk import AIS_NOMES,norm

LEGACY_TO_2026={
    "1":"08","2":"17","3":"16","4":"05","5":"06",
    "6":"18","7":"19","8":"20","9":"21","10":"22",
}
PUBLICATIONS={
    "legacy_2025_cvli":
      "https://www.sspds.ce.gov.br/wp-content/uploads/sites/24/2025/10/CVLI_AIS.pdf",
    "legacy_2025_cvp":
      "https://www.sspds.ce.gov.br/wp-content/uploads/sites/24/2025/08/CVP_AIS.pdf",
    "2025_fic_audit":
      "https://www.sspds.ce.gov.br/wp-content/uploads/sites/24/2026/02/Relatorio-Geral-de-Avaliacao-FIC-2025.pdf",
    "new_portaria_2026":
      "https://www.supesp.ce.gov.br/wp-content/uploads/sites/89/2026/03/PORTARIA-NORMATIVA-N_-034_2026-%E2%80%93-GS_SSPDS.pdf",
    "new_ais_list":
      "https://www.ce.gov.br/sspds/ais/",
    "2026_praia_context":
      "https://www.ce.gov.br/2026/05/15/suspeito-de-trafico-de-drogas-e-capturado-pela-pmce-na-praia-de-iracema/",
    "dende_rename_2023":
      "https://sapl.fortaleza.ce.leg.br/norma/13603",
}

# Explicit document inconsistencies. They are not machine-derived
# from 2025 model results and never license guessing a missing boundary.
SOURCE_DISCREPANCIES=(
    {
      "name":"PRAIA_DE_IRACEMA_MEMBERSHIP",
      "2025_claim":"2025 PDF legacy AIS1 includes Praia de Iracema",
      "2026_claim":"Current SSPDS web AIS8 list omits it, but 2026 dated SSPDS incident calls it AIS8",
      "classification":"SOURCE_OMISSION_OR_VERSION_AMBIGUITY",
      "sources":["legacy_2025_cvli","new_ais_list","2026_praia_context"],
      "safe_assignment":False,
    },
    {
      "name":"DENDE_RACHEL_RENAME",
      "2025_claim":"2025 SSPDS PDF calls area Dende",
      "2026_claim":"Current SSPDS AIS6 list calls it Rachel de Queiroz",
      "classification":"LEGALLY_VERIFIED_NAME_ALIAS_NOT_BOUNDARY_CHANGE",
      "sources":["legacy_2025_cvli","new_ais_list","dende_rename_2023"],
      "safe_assignment":True,
    },
    {
      "name":"2025_AIS7_LIST_VARIANTS",
      "2025_claim":"2025 CVLI AIS7 description omits Jardim das Oliveiras",
      "2026_claim":"2025 FIC retrospective list includes Jardim das Oliveiras; current AIS19 includes it",
      "classification":"CONFLICT_WITHIN_2025_PUBLISHED_LISTS",
      "sources":["legacy_2025_cvli","2025_fic_audit","new_ais_list"],
      "safe_assignment":False,
    },
    {
      "name":"2025_AIS9_LIST_VARIANTS",
      "2025_claim":"2025 CVLI AIS9 description omits Aracape and Novo Mondubim",
      "2026_claim":"2025 FIC retrospective and current AIS21 list those bairros",
      "classification":"CONFLICT_WITHIN_2025_PUBLISHED_LISTS",
      "sources":["legacy_2025_cvli","2025_fic_audit","new_ais_list"],
      "safe_assignment":False,
    },
)

@dataclass(frozen=True)
class AISTerritoryVersion:
    version_id:str
    valid_from:date|None
    valid_to_exclusive:date|None
    area_label_style:str
    membership_source:str
    validated_complete_membership:bool

    def covers(self,when:date)->bool:
        if self.valid_from is not None and when<self.valid_from:
            return False
        if self.valid_to_exclusive is not None and when>=self.valid_to_exclusive:
            return False
        return True


# Not retro-dating the legislative boundary enactment merely because
# older statistics later printed a newer code set.
VERSIONS=(
    AISTerritoryVersion("unverified-2023-legacy",date(2023,1,1),
                        date(2024,1,1),"historical legacy labels",
                        "not archived as complete dated 2023 roster",False),
    AISTerritoryVersion("2024-2025-published-AIS1-to-10",
                        date(2024,1,1),date(2026,1,1),
                        "capital AIS 1-10 in historical SSPDS PDFs",
                        "legacy_2025_cvli",False),
    AISTerritoryVersion("restructured-AIS-2026",date(2026,1,1),
                        None,"capital AIS 05/06/08/16-22",
                        "new_portaria_2026",False),
)

def validate_registry():
    old=set(LEGACY_TO_2026)
    new=set(LEGACY_TO_2026.values())
    if old!={str(i) for i in range(1,11)} or new!=set(AIS_NOMES):
        raise ValueError("Mapping not bijective across capital AIS sets")
    if len(set(x.version_id for x in VERSIONS))!=len(VERSIONS):
        raise ValueError("Version id collision")
    for i,a in enumerate(VERSIONS):
        if a.valid_from is not None and a.valid_to_exclusive is not None:
            if a.valid_to_exclusive<=a.valid_from:
                raise ValueError("Invalid time version interval")
        for b in VERSIONS[i+1:]:
            if a.valid_to_exclusive is None or b.valid_from<a.valid_to_exclusive:
                raise ValueError("Overlapping temporal AIS versions")
    missing=[x for issue in SOURCE_DISCREPANCIES
             for x in issue["sources"] if x not in PUBLICATIONS]
    if missing:
        raise ValueError(f"Source not referenced: {missing}")
    return True

def version_at(when):
    if isinstance(when,str):
        when=date.fromisoformat(when)
    # The synthetic Jan 1, 2026 interval marker in VERSIONS is only a
    # calendar-year container, NOT a documented legal effective date.
    # Avoid silent application of a new AIS to events around transition.
    if when>=date(2026,1,1):
        raise ValueError("AIS 2026 legal effective day unresolved: version NOT certified")
    hits=[v for v in VERSIONS if v.covers(when)]
    if len(hits)!=1:raise ValueError("No unique supported historical version")
    return hits[0]

def comparable(*,start_date,end_date,has_contemporaneous_roster=False,
               verified_geometry_crosswalk=False):
    """True only with explicit complete contemporaneous source + crosswalk.

    A 1:1 code permutation or citywide tally match DOES NOT certify
    region membership or topology, irrespective of dates.
    """
    try:
        start=version_at(start_date)
        end=version_at(end_date)
    except ValueError:
        return False  # Uncertain AIS legal effective day: block comparison.
    if not has_contemporaneous_roster or not verified_geometry_crosswalk:
        return False
    if not (start.validated_complete_membership and
            end.validated_complete_membership):
        return False
    return True

def make_audit(root:Path):
    validate_registry()
    geo=root/"data/geography/fortaleza_bairros_oficiais.geojson"
    if not geo.is_file():raise FileNotFoundError(geo)
    cities=json.loads(geo.read_text(encoding="utf8"))["features"]
    if len(cities)!=121:raise ValueError("Expected 121 IPLANFOR polygons")
    expected={norm(n):a for a,s in AIS_NOMES.items() for n in s.split("|")}
    if len(expected)!=121:raise ValueError("Current AIS map not a complete partition")
    matched={norm(f["properties"]["Nome"]) for f in cities}
    if expected.keys()!=matched:raise ValueError("121-bairro geometry names mismatched")
    flags={
        "name_only_verified":sum(x["classification"]=="LEGALLY_VERIFIED_NAME_ALIAS_NOT_BOUNDARY_CHANGE"
                                 for x in SOURCE_DISCREPANCIES),
        "membership_source_conflicts":sum(not x["safe_assignment"] for x in SOURCE_DISCREPANCIES),
    }
    out={
        "schema":"crtf-r611-AIS-geographic-version-and-source-discrepancies-v1",
        "status":"EXPLORATORY_ONLY_UNTIL_DATED_AUTHORITATIVE_SPATIAL_CROSSWALK",
        "source_register":PUBLICATIONS,
        "research_geography_sha256":sha256(geo.read_bytes()).hexdigest(),
        "reference_geography_neighborhoods":len(cities),
        "code_permutation_only":LEGACY_TO_2026,
        "versions":[{
             "id":v.version_id,
             "valid_from_assumed_start_not_enactment_date":v.valid_from.isoformat() if v.valid_from else None,
             "valid_to_exclusive_assumed":v.valid_to_exclusive.isoformat() if v.valid_to_exclusive else None,
             "membership_source":v.membership_source,
             "membership_complete_verified":v.validated_complete_membership,
             "confirmatory_spatial_comparison_allowed":False
        } for v in VERSIONS],
        "discrepancies":SOURCE_DISCREPANCIES,
        "issue_counts":flags,
        "2023_full_membership_verification_required":True,
        "2026_effective_date_requires_official_act_review":True,
        "2026_code_number_not_same_as_2025_legacy_id":True,
        "2023_2025_R69_R610_only_exploratory":True,
        "uniform_2026_region_allocation_in_old_2025_geography_forbidden":True,
        "can_use_2025_2026_crosscut_ais_as_ground_truth":False,
        "no_area_metrics_or_risk_published":True,
    }
    return out
