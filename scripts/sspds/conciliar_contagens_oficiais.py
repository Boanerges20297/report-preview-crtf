"""Concilia CVLI/CVP oficial (por mês/cidade) com fontes do CRTF.

AVISO: CVLI XLSX registra VÍTIMAS; dados_status pode representar
registros de eventos. Igualdade de totais NÃO comprova correspondência
individual, nem origem georreferenciada. Sem inserts/updates no MySQL.
Nenhum campo de vítima é lido ou publicado.
"""
from __future__ import annotations
import argparse
from collections import defaultdict
import json
from pathlib import Path
import sys

import pandas as pd

ROOT=Path(__file__).resolve().parents[2]
OFFICIAL=ROOT/"data/runtime/research/sspds_publica_cvli_cvp_2009_2025.json"
STAGING=ROOT/"data/raw/sspds_cvli_cvp_verificados.csv"
LEGACY=ROOT/"data/raw/dados_status_ocorrencias_gerais_ENRIQUECIDO.csv"
OUTPUT=ROOT/"data/runtime/research/sspds_2022_2025_reconciliacao.json"
YEARS=("2022","2023","2024","2025")


def monthly_csv(path:Path, scope="FORTALEZA"):
    if scope not in ("FORTALEZA","CEARA"):
        raise ValueError("Scope must be CEARA or FORTALEZA")
    frame=pd.read_csv(path,usecols=["id_evento","cidade","tipo","data"],low_memory=False)
    mask=frame["tipo"].astype(str).str.upper().str.strip().isin(["CVLI","CVP"])
    if scope=="FORTALEZA":
        mask &= frame["cidade"].astype(str).str.upper().str.strip().eq("FORTALEZA")
    frame=frame.loc[mask].copy()
    dates=pd.to_datetime(frame["data"],errors="coerce")
    if dates.isna().any():
        raise ValueError(f"Invalid dates in Fortaleza CVLI/CVP of {path.name}")
    frame["month"]=dates.dt.strftime("%Y-%m")
    frame["cat"]=frame["tipo"].astype(str).str.upper().str.strip()
    grouped=frame.groupby(["cat","month"]).agg(
        records=("id_evento","size"),
        distinct_ids=("id_evento","nunique")
    )
    return {(str(cat),str(month)):{
        "records":int(row.records),"distinct_ids":int(row.distinct_ids)
    } for (cat,month),row in grouped.iterrows()}


def monthly_mysql_readonly(scope="FORTALEZA"):
    if scope not in ("FORTALEZA","CEARA"):
        raise ValueError("Invalid scope")
    city_filter="AND UPPER(TRIM(s.cidade))='FORTALEZA'" if scope=="FORTALEZA" else ""
    from dotenv import load_dotenv
    import os
    import mysql.connector
    load_dotenv(ROOT/"scripts/sspds/.env")
    connection=mysql.connector.connect(
        host=os.getenv("MYSQL_HOST","localhost"),
        port=int(os.getenv("MYSQL_PORT","3306")),
        user=os.getenv("MYSQL_USER"),password=os.getenv("MYSQL_PASSWORD"),
        database=os.getenv("MYSQL_DATABASE"),connection_timeout=20
    )
    sql=f"""SELECT UPPER(s.tipo), DATE_FORMAT(s.data,'%Y-%m'),
       COUNT(DISTINCT s.id_evento),
       COUNT(DISTINCT CASE WHEN j.id_evento IS NOT NULL THEN s.id_evento END)
    FROM dados_status s LEFT JOIN dados_status_json j ON j.id_evento=s.id_evento
    WHERE UPPER(s.tipo) IN ('CVLI','CVP')
      {city_filter}
      AND s.data >= '2022-01-01' AND s.data < '2026-01-01'
    GROUP BY UPPER(s.tipo), DATE_FORMAT(s.data,'%Y-%m')
    ORDER BY UPPER(s.tipo), DATE_FORMAT(s.data,'%Y-%m')"""
    try:
        c=connection.cursor()
        c.execute(sql)
        result={}
        for category,month,count,provenanced in c:
            result[(category,month)]={
                "distinct_event_ids":int(count),
                "with_sspds_json_provenance":int(provenanced),
            }
        return result
    finally:
        connection.close()


def compare(*,official=OFFICIAL,staging=STAGING,legacy=LEGACY,
            mysql=False,save=False,output=OUTPUT):
    official=json.loads(Path(official).read_text(encoding="utf8"))
    detail=official["observed_categories"]
    valid=monthly_csv(Path(staging))
    old=monthly_csv(Path(legacy))
    db=monthly_mysql_readonly() if mysql else {}
    rows=[]
    for cat in ("CVLI","CVP"):
        reference=detail[cat]["fortaleza_months"]
        for year in YEARS:
            for month_num in range(1,13):
                key=f"{year}-{month_num:02d}"
                ref=reference.get(key)
                if ref is None:
                    raise ValueError(f"Official {cat} month is missing: {key}")
                archive=old.get((cat,key),{"records":0,"distinct_ids":0})
                sourced=valid.get((cat,key),{"records":0,"distinct_ids":0})
                database=db.get((cat,key),{})
                rows.append({
                    "category":cat,"month":key,
                    "official_unit":detail[cat]["unit"],
                    "official_total":int(ref),
                    "legacy_records":archive["records"],
                    "legacy_distinct_event_ids":archive["distinct_ids"],
                    "source_provenanced_rows":sourced["records"],
                    "source_provenanced_distinct_ids":sourced["distinct_ids"],
                    "verified_difference_vs_official":sourced["records"]-int(ref),
                    **({"mysql_event_ids":database.get("distinct_event_ids",0),
                        "mysql_with_sspds_json":database.get("with_sspds_json_provenance",0),
                        "mysql_minus_official":database.get("distinct_event_ids",0)-int(ref)}
                       if mysql else {}),
                })
    by_year=[]
    for cat in ("CVLI","CVP"):
        for year in YEARS:
            items=[r for r in rows if r["category"]==cat and r["month"].startswith(year)]
            calc=lambda key:sum(int(row.get(key,0)) for row in items)
            by_year.append({
                "category":cat,"year":year,
                "official_total":calc("official_total"),
                "legacy_rows":calc("legacy_records"),
                "legacy_unique_ids_per_month":calc("legacy_distinct_event_ids"),
                "provenanced_rows":calc("source_provenanced_rows"),
                "provenanced_shortfall":calc("official_total")-calc("source_provenanced_rows"),
                **({"mysql_distinct_ids_per_month":calc("mysql_event_ids"),
                    "mysql_with_sspds_json":calc("mysql_with_sspds_json")}
                   if mysql else {}),
            })
    result={
        "study":"SSPDS official month-by-month Fortaleza coverage audit",
        "scope":"Fortaleza 2022-2025, CVLI victims / CVP occurrences",
        "by_year":by_year,
        "monthly":rows,
        "source_official":{
          category:{"url":detail[category]["source_url"],
                    "sha256":detail[category]["source_sha256"]}
          for category in ("CVLI","CVP")
        },
        "mysql_readonly":bool(mysql),
        "can_merge_legacy_into_canonical":False,
        "cvli_unit_warning":"CVLI official sheet counts victims, not necessarily unique police events",
        "cvp_unit_warning":"CVP official sheet counts occurrences, not victims",
        "geocoded_verified_2022_complete":False,
        "status":"AUDIT_ONLY_NO_REPLACEMENT_NO_AUTOMATIC_DEDUP",
        "next_action":"Reconcile official event identity and geocoding for 2022 and CVP before model refit",
    }
    if save:
        output=Path(output)
        output.parent.mkdir(parents=True,exist_ok=True)
        output.write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding="utf8")
    return result


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--mysql-somente-leitura",action="store_true")
    p.add_argument("--salvar",action="store_true")
    a=p.parse_args()
    r=compare(mysql=a.mysql_somente_leitura,save=a.salvar)
    for row in r["by_year"]:
        print(row,flush=True)


if __name__=="__main__":
    main()
