"""R6.17 month-level aggregate-only comparison; no row merging."""
from pathlib import Path
from collections import Counter
import json

ROOT=Path(__file__).resolve().parents[2]
mysql=json.loads((ROOT/"data/runtime/research/mysql_readonly/r617_tipo_CVP_Fortaleza_2024.json").read_text(encoding="utf8"))
sspds=json.loads((ROOT/"data/runtime/research/r69_official_cvp_AIS_months.json").read_text(encoding="utf8"))
if sspds["schema"]!="CRTF_R69_OFFICIAL_CVP_AIS_MONTHLY_AUDIT":
    raise ValueError("Expected verified SSPDS month source")
official=Counter()
for row in sspds["monthly_ais_rows"]:
    month=row["month"]
    if month.startswith("2024-"):
        official[month]+=int(row["cvp"])
if len(official)!=12 or sum(official.values())!=25085:
    raise ValueError("Official monthly counts don't close to 2024")
out=[]
for row in mysql["month_breakdown"]:
    key=f"2024-{row['mes']:02d}"
    n=row["linhas"]
    v=official[key]
    out.append({"month":key,"mysql_tipo_CVP":n,"official_sspds_CVP":v,
        "ratio_not_certified_coverage":round(n/v,4)})
print(json.dumps({"month_by_month":out,
 "total_mysql":sum(x["mysql_tipo_CVP"] for x in out),
 "total_official":sum(x["official_sspds_CVP"] for x in out),
 "separate_aggregate_comparison_only":True},ensure_ascii=False))
