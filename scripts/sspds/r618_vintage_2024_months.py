"""Audit 2024 vintage spreadsheets' coverage; metadata/aggregates only."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from scripts.sspds.r618_audit_official_2024_workbooks import scan
import json
ROOT=Path(__file__).resolve().parents[2]
DIR=ROOT/"data/raw/sspds_publicacoes/arquivo_web_2024"
FILES=[
 ("CVP_2024.xlsx","CVP","B","D"),
 ("Lei-Maria-da-Penha_2024-2.xlsx","MARIA_DA_PENHA","B","C"),
 ("Crimes-Sexuais_2024.xlsx","CRIMES_SEXUAIS","B","C"),
 ("Arma-de-Fogo_2024.xlsx","APREENSAO_ARMAS_LINHAS","B","D"),
]
record=[]
for name,label,city,dt in FILES:
    result=scan(label,DIR/name,city,dt)
    count=result["years_fortaleza_rows"]["2024"]
    active=[m for m,n in result["fortaleza_month_2024_rows"].items() if n>0]
    view={"file":name,"fortaleza_rows_2024":count,
        "ceara_rows_2024":result["years_state_rows"]["2024"],
        "first_month_with_fortaleza_rows":active[0] if active else None,
        "last_month_with_fortaleza_rows":active[-1] if active else None,
        "by_month_2024":result["fortaleza_month_2024_rows"],
        "sha256":result["sha256"],
        "old_vintage_not_full_year":active[-1]!="2024-12" if active else True}
    record.append(view)
    print(json.dumps(view,ensure_ascii=False),flush=True)
OUT=ROOT/"data/runtime/research/r618_2024_vintage_month_coverage.json"
OUT.write_text(json.dumps({"schema":"R618_2024_VINTAGE_PARTIAL_YEAR_AUDIT",
                           "sources":record,"no_per_person_data":True},
                          indent=2,ensure_ascii=False),encoding="utf8")
