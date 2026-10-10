"""Metadata-only audit for direct Status source codes 202/204, no row joins.

Runs only after 72 monthly manifests exist. Computes yearly totals,
checks SHA256 for each month, and marks discrepancies against separate
official annual published aggregates as a REFERENCE, never merges
individual rows or substitutes SSPDS/DB for Status records.
"""
from __future__ import annotations
from pathlib import Path
from hashlib import sha256
import json
ROOT=Path(__file__).resolve().parents[2]
DIR=ROOT/"data/raw/status_direto/fontes"
OUT=ROOT/"data/runtime/research/status_direto/sources_202_204_2023_2025_rollup.json"
OFFICIAL={
 "CVLI":{"2023":738,"2024":834,"2025":743},
 "CVP":{"2023":29121,"2024":25085,"2025":19033},
}
def audit():
    years={}
    for cat,yrtotals in OFFICIAL.items():
        years[cat]={}
        for year,published in yrtotals.items():
            block=[]
            for month in range(1,13):
                ym=f"{year}-{month:02d}"
                meta=DIR/cat/(ym+".meta.json")
                data=DIR/cat/(ym+".jsonl")
                if not meta.is_file():
                    raise ValueError(f"Missing Status month metadata: {cat} {ym}")
                info=json.loads(meta.read_text(encoding="utf8"))
                if (info.get("source_code")!={"CVLI":202,"CVP":204}[cat] or
                    info.get("date_start")!=ym+"-01" or
                    info.get("schema")!="CRTF_STATUS_SOURCES_202_204_MINIMIZED_V1"):
                    raise ValueError(f"Wrong code/period/schema in month {cat} {ym}")
                n=int(info["rows"])
                if n>0:
                    if not data.is_file() or sha256(data.read_bytes()).hexdigest()!=info.get("sha256"):
                        raise ValueError(f"Corrupt source JSONL {cat} {ym}")
                    if len(data.read_bytes().splitlines())!=n:
                        raise ValueError(f"Data row count changed for {cat} {ym}")
                elif data.exists():
                    raise ValueError(f"Zero count but real data present {cat} {ym}")
                block.append({"month":ym,"status":info["state"],"status_api_count":n})
            obtained=sum(x["status_api_count"] for x in block)
            years[cat][year]={
              "months_with_meta":len(block),
              "api_records":obtained,
              "published_SSPDS_city_total_as_separate_reference":published,
              "same_numerical_annual_total":obtained==published,
              "observed_ratio_not_estimated_coverage":round(obtained/published,5),
              "API_zero_months":[x["month"] for x in block if x["status_api_count"]==0],
              "monthly_counts":block,
              "year_source_readiness":"NUMERICAL_TOTAL_MATCH_NOT_EVENT_ID_RECONCILIATION"
                   if obtained==published else "HISTORICAL_SOURCE_GAP_OR_SEMANTIC_DIFFERENCE",
            }
    output={
      "schema":"CRTF_R616_STATUS_ONLY_CATEGORY_202_204_ANNUAL_ROLLUP",
      "source":"Status API via sourcesId=202/204, each monthly block separately SHA256 verified",
      "published_SSPDS_totals_used_only_as_separate_external_audit":True,
      "no_row_merges_with_other_sources":True,
      "no_mysql":True,
      "personal_data_not_exported":True,
      "year_summaries":years,
      "CVP_spatial_predictor_complete_across_all_years":False,
      "CVLI_yearly_numerical_match_is_not_individual_record_adjudication":True,
      "CVLI_source_can_be_provisionally_used_only_after_geography_quality_checks":True,
      "2026_2027_unread":True
    }
    OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_text(json.dumps(output,ensure_ascii=False,indent=2),encoding="utf8")
    return output
if __name__=="__main__":
    out=audit()
    print(json.dumps({cat:{yr:{key:entry[key] for key in (
       "months_with_meta","api_records","published_SSPDS_city_total_as_separate_reference",
       "same_numerical_annual_total","observed_ratio_not_estimated_coverage")}
       for yr,entry in yrs.items()}
       for cat,yrs in out["year_summaries"].items()},ensure_ascii=False))
