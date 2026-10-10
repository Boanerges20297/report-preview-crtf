"""Read-only statewide SSPDS source coverage, 2022-25, CVLI/CVP.

Assumes all dados_status rows originated in SSPDS Ceará pipeline; reporting
does NOT imply complete valid locations or proven case identity.
Detailed record-level data never leaves ignored local datasets.
"""
from pathlib import Path
import json

from conciliar_contagens_oficiais import (
    OFFICIAL,STAGING,LEGACY,YEARS,monthly_csv,monthly_mysql_readonly,ROOT
)

OUT=ROOT/"data/runtime/research/sspds_2022_2025_ceara_conciliacao.json"


def run(*,mysql=False,save=False):
    d=json.loads(OFFICIAL.read_text(encoding="utf8"))["observed_categories"]
    staged=monthly_csv(STAGING,scope="CEARA")
    legacy=monthly_csv(LEGACY,scope="CEARA")
    database=monthly_mysql_readonly(scope="CEARA") if mysql else {}
    items=[]
    for cat in ("CVLI","CVP"):
        for year in YEARS:
            months=[f"{year}-{m:02d}" for m in range(1,13)]
            expected=sum(d[cat]["all_ceara_months"].get(m,0) for m in months)
            valid=sum(staged.get((cat,m),{}).get("records",0) for m in months)
            archive=sum(legacy.get((cat,m),{}).get("records",0) for m in months)
            db_n=sum(database.get((cat,m),{}).get("distinct_event_ids",0) for m in months)
            db_source=sum(database.get((cat,m),{}).get("with_sspds_json_provenance",0) for m in months)
            items.append({
                "category":cat,"year":year,"official_unit":d[cat]["unit"],
                "official_ceara":int(expected),
                "local_provenanced":int(valid),
                "legacy_records":int(archive),
                **({"mysql_distinct_ids_per_month":int(db_n),
                    "mysql_with_sspds_json":int(db_source)} if mysql else {}),
                "still_unverified_official_units":int(expected-valid),
            })
    doc={
      "scope":"Ceará statewide",
      "source":"SSPDS public detailed tables, 2009-2025",
      "annual":items,
      "caution":"CVLI victims and police events may not share a one-to-one unit",
      "source_public_file_digest":{
          k:d[k]["source_sha256"] for k in d
      },
      "status":"RESEARCH_COVERAGE_ONLY_NO_SOURCE_MERGE",
    }
    if save:
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(doc,indent=2,ensure_ascii=False),encoding="utf8")
    return doc

if __name__=="__main__":
    doc=run(mysql=True,save=True)
    for row in doc["annual"]:
        print(row,flush=True)
