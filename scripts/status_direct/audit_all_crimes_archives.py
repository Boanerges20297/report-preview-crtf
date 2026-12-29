"""Verify integrity/coverage of locally archived STATUS 'all crimes' snapshots.

Uses ONLY STATUS direct data metadata/jsonl. Does not use MySQL,
SSPDS PDF/XLSX, API credentials, or unlabeled legacy case mirror.
No incident records printed. All counts describe records returned by
the STATUS API, NOT full official crime incidence.
"""
from __future__ import annotations
from pathlib import Path
from collections import Counter
import hashlib, json
import pandas as pd

ROOT=Path(__file__).resolve().parents[2]
RAW=ROOT/"data/raw/status_direto/todos_os_crimes"
OUT=ROOT/"data/runtime/research/status_direto/all_crimes_coverage_audit.json"

def run(save=True):
    mon=[]
    types=Counter()
    months=pd.period_range("2023-01","2025-12",freq="M")
    for period in months:
        key=str(period)
        data=RAW/(key+".jsonl")
        meta=RAW/(key+".meta.json")
        if not data.is_file() or not meta.is_file():
            mon.append({"period":key,"status":"NOT_DOWNLOADED","count":None})
            continue
        record=json.loads(meta.read_text(encoding="utf8"))
        if record.get("schema")!="CRTF_STATUS_ALL_CRIMES_DIRECT_YEAR_MONTH_v1":
            raise ValueError("Wrong provenance")
        if record.get("request_type_filter")!="OMITTED_INTENTIONALLY_FOR_ALL_TYPES":
            raise ValueError(f"Not all-crimes payload in {key}")
        if record.get("period")!=key or record.get("city_id")!=64:
            raise ValueError("Scope error")
        digest=hashlib.sha256(data.read_bytes()).hexdigest()
        if digest!=record.get("file_sha256"):
            raise ValueError(f"Tampered or truncated {key}")
        actual=sum(1 for _ in data.open("rb"))
        if actual!=record["count"] or actual!=record["totalElements"]:
            raise ValueError(f"Row count not equal to API total {key}")
        types.update(record.get("current_api_type_name_counts",{}))
        mon.append({
            "period":key,"status":record["state"],
            "count":int(actual),"pages":int(record["pages"]),
            "unclassified_types":int(record["missing_type_name"]),
            "invalid_coords":int(record["missing_coordinates"]),
            "full_month_snapshot_integrity_ok":True,
        })
    byyear={}
    for y in ("2023","2024","2025"):
        mm=[a for a in mon if a["period"].startswith(y)]
        ready=[a for a in mm if a.get("count") is not None]
        byyear[y]={
            "months_archived":len(ready),
            "months_expected":12,
            "all_crimes_status_api_records":sum(a["count"] for a in ready),
            "unclassified_by_api":sum(a.get("unclassified_types",0) for a in ready),
            "status":"API_MONTHS_ARCHIVED_NOT_HISTORICAL_COMPLETE"
              if len(ready)==12 else "INCOMPLETE_DOWNLOAD"
        }
    report={
       "schema":"CRTF_STATUS_ALL_CRIMES_DIRECT_COVERAGE_AUDIT_v1",
       "period":"2023-01..2025-12",
       "source_only":"STATUS_API_without_eventTypesId",
       "scope_city":"Fortaleza",
       "all_36_months_archived":all(row["count"] is not None for row in mon),
       "annual":byyear,
       "monthly":mon,
       "total_archived":sum(a["count"] for a in mon if a["count"] is not None),
       "nature_labels":len(types),
       "most_common_type_names_citywide":[{"name":k,"records":v}
                              for k,v in types.most_common(20)],
       "type_names_absent_from_some_status_listing":types["UNKNOWN_FROM_API"]>0,
       "cannot_treat_zero_as_no_crime":True,
       "historical_completeness_independently_verified":False,
       "no_join_to_official_sspds_or_mysql":True,
       "not_a_confirmatory_crime_prediction_training_source":True,
       "no_geospatial_rankings_or_incident_details_exported":True,
       "2027_holdout_not_accessed":True,
    }
    if save:
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    return report

if __name__=="__main__":
    r=run()
    print(json.dumps({k:r[k] for k in ("all_36_months_archived",
        "annual","total_archived","nature_labels",
        "most_common_type_names_citywide")},ensure_ascii=False))
