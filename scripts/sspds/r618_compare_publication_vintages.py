"""Compare ONLY aggregate 2024 Jan-Sep counts across official publication vintages.

Each Excel original archived Nov2024 and consolidated Feb2026 was counted
independently. This checks later revisions; does not join individual
rows, determine why a revision occurred, or infer wrongdoing.
"""
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[2]
old=json.loads((ROOT/"data/runtime/research/r618_2024_vintage_month_coverage.json").read_text(encoding="utf8"))["sources"]
new=json.loads((ROOT/"data/runtime/research/r618_sspds_2024_official_xlsx_recovery.json").read_text(encoding="utf8"))["sources"]
rename={"MARIA_DA_PENHA":"LEI_MARIA_DA_PENHA",
        "APREENSAO_ARMAS_LINHAS":"ARMAS_APREENSAO_ROWS"}
result=[]
for source in old:
    key=rename.get(source["file"].split("/")[-1].split("_2024")[0].upper(),"")
    if source["file"]=="CVP_2024.xlsx":key="CVP"
    if source["file"]=="Crimes-Sexuais_2024.xlsx":key="CRIMES_SEXUAIS"
    if source["file"]=="Lei-Maria-da-Penha_2024-2.xlsx":key="LEI_MARIA_DA_PENHA"
    if source["file"]=="Arma-de-Fogo_2024.xlsx":key="ARMAS_APREENSAO_ROWS"
    modern=next(x for x in new if x["indicator"]==key)
    changes=[]
    for month in range(1,10):
        s=f"2024-{month:02d}"
        vintage=source["by_month_2024"][s]
        revised=modern["fortaleza_month_2024_rows"][s]
        if vintage!=revised:
            changes.append({"month":s,
              "old_vintage":vintage,"current_vintage":revised,
              "delta_current_minus_old":revised-vintage})
    result.append({"indicator":key,
       "original_2024_archive_sha256":source["sha256"],
       "current_file_sha256":modern["sha256"],
       "old_2024_jan_sep_fortaleza":sum(source["by_month_2024"][f"2024-{m:02d}"] for m in range(1,10)),
       "new_2024_jan_sep_fortaleza":sum(modern["fortaleza_month_2024_rows"][f"2024-{m:02d}"] for m in range(1,10)),
       "changed_months":changes,"changed_month_count":len(changes)})
print(json.dumps(result,ensure_ascii=False),flush=True)
OUT=ROOT/"data/runtime/research/r618_official_vintage_revision_audit.json"
OUT.write_text(json.dumps({"schema":"R618_AGGREGATE_PUBLICATION_VINTAGE_COMPARE",
   "comparison_months":"Jan to Sep 2024 ONLY",
   "no_individual_record_linkage":True,"indicators":result},
   ensure_ascii=False,indent=2),encoding="utf8")
