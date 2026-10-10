"""Operational CRTF publication contract shared by screenshot and Telegram.

ONLY territorial aggregates from an already-synchronized ARTE snapshot.
Never includes victim details, individual event coordinates, faction layers,
free-text case descriptions, or ST-GAT pseudo-predictions.
"""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
import json

STATES=("baseline","heating","consolidated","cooling")
SCHEMA="crtf-operational-v1"


def build_publication(bundle):
    if not isinstance(bundle,dict) or bundle.get("framework")!="CRTF":
        raise ValueError("Not a CRTF data bundle")
    if bundle.get("source_sync",{}).get("synchronized") is not True:
        raise ValueError("CRTF geometry is not synchronized with its current source; refuse publication")
    snap=bundle.get("official_state") or {}
    geometry=bundle.get("geometry") or {}
    geom_version=bundle.get("geometry_version")
    if not geom_version or snap.get("geometry_version")!=geom_version:
        raise ValueError("CRTF geometry version mismatch")
    states=snap.get("territories")
    feats=geometry.get("features",[])
    if not isinstance(states,list) or len(states)!=35 or geometry.get("type")!="FeatureCollection" or len(feats)!=35:
        raise ValueError("CRTF expected 35 official territorial states and 35 polygons")
    seen=set()
    territories=[]
    counts=Counter()
    for s in states:
        tid=s.get("territory_id")
        status=s.get("state")
        if not isinstance(tid,str) or not tid.startswith("A") or tid in seen or status not in STATES:
            raise ValueError("Invalid or duplicate territorial CRTF state")
        seen.add(tid)
        prev=float(s["previous_rank"])
        cur=float(s["current_rank"])
        if not 0<=prev<=1 or not 0<=cur<=1:
            raise ValueError("Invalid percentile in CRTF state")
        counts[status]+=1
        territories.append({
            "territory_id":tid,
            "state":status,
            "previous_rank":round(prev,5),
            "current_rank":round(cur,5),
            "current_cvli":int(s["current_count"]),
            "reference_cvli":int(s["reference_count"]),
        })
    geofeatures=[]
    for f in feats:
        tid=(f.get("properties") or {}).get("territory_id")
        if tid not in seen:
            raise ValueError("Geometry polygon without matching official territory")
        if f.get("geometry",{}).get("type") not in ("Polygon","MultiPolygon"):
            raise ValueError("Invalid territory polygon geometry")
        geofeatures.append({"type":"Feature","properties":{"territory_id":tid},
                            "geometry":deepcopy(f["geometry"])})
    if {x["properties"]["territory_id"] for x in geofeatures}!=seen:
        raise ValueError("Mismatch between territories and geographic polygons")
    return {
        "contract":SCHEMA,
        "method":"CRTF official homologous progress-matched observed state (not prediction)",
        "geography":"Fortaleza/CE",
        "category":"CVLI",
        "as_of":snap["as_of"],
        "period_id":snap["period_id"],
        "reference_period_id":snap["reference_period_id"],
        "elapsed_days":snap["elapsed_days"],
        "geometry_version":geom_version,
        "summary":{s:counts[s] for s in STATES},
        "territories":sorted(territories,key=lambda x:x["territory_id"]),
        "geometry":{"type":"FeatureCollection","features":geofeatures},
        "limitations":[
            "Relative CRTF states are not absolute citywide crime trends.",
            "No prediction of future CVLI or evidence of criminal faction movements.",
            "Only aggregated official territorial state information; no case-level records."
        ]
    }


def format_telegram(snapshot):
    if snapshot.get("contract")!=SCHEMA or len(snapshot.get("territories",[]))!=35:
        raise ValueError("Telegram must use an approved CRTF operational snapshot")
    counts=snapshot["summary"]
    lines=[
        "CRTF | Transições territoriais observadas",
        f"Fortaleza / CVLI — referência {snapshot['as_of'][:10]}",
        f"Malha ARTE: {snapshot['geometry_version']}",
        f"Aquecimento: {counts['heating']} territórios",
        f"Consolidados: {counts['consolidated']} territórios",
        f"Arrefecimento: {counts['cooling']} territórios",
        f"Referência não crítica: {counts['baseline']} territórios",
        "Mudanças relativas; não são previsão de crime nem deslocamento de facções."
    ]
    if sum(int(counts[s]) for s in STATES)!=35:
        raise ValueError("State summary is inconsistent")
    return "\n".join(lines)


def serialize(snapshot):
    if snapshot.get("contract")!=SCHEMA:
        raise ValueError("Unknown publication schema")
    return (json.dumps(snapshot,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n").encode("utf-8")
