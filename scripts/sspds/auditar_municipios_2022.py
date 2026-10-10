"""Conferência CVLI 2022 por município e mês (SSPDS publica x MySQL).

Apenas CONTAGENS. Se os 2.970 eventos CVLI registrados no MySQL
não tiverem origem inequívoca em JSON, a igualdade agregada não
é equivalente a comprovar identidade das vítimas/ocorrências.
Não lê nem expõe PII nem altera o banco.
"""
from __future__ import annotations
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import os
import re
import unicodedata

from dotenv import load_dotenv
import mysql.connector

from auditar_planilhas_publicas import PUBLIC,shared_strings,sheet_rows,excel_day

ROOT=Path(__file__).resolve().parents[2]
OFFICIAL=PUBLIC/"CVLI_2009_a_2025.xlsx"
OUT=ROOT/"data/runtime/research/sspds_cvli_2022_municipio_mes.json"


def normalize_city(s):
    text=unicodedata.normalize("NFKD",str(s or "").strip().casefold())
    text="".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"\s+"," ",text).strip()


def official_rows():
    count=Counter()
    with __import__("zipfile").ZipFile(OFFICIAL) as z:
        shared=shared_strings(z)
        for idx,record in enumerate(sheet_rows(z,shared)):
            if idx==0:
                continue
            day=excel_day(record.get("D"))
            if day is not None and day.year==2022:
                city=normalize_city(record.get("A"))
                if not city:
                    raise ValueError("Official 2022 case without municipality")
                count[(city,day.strftime("%Y-%m"))]+=1
    return count


def mysql_rows():
    load_dotenv(ROOT/"scripts/sspds/.env")
    db=mysql.connector.connect(
       host=os.getenv("MYSQL_HOST","localhost"),
       port=int(os.getenv("MYSQL_PORT","3306")),
       user=os.getenv("MYSQL_USER"),password=os.getenv("MYSQL_PASSWORD"),
       database=os.getenv("MYSQL_DATABASE"),connection_timeout=20)
    try:
        cur=db.cursor()
        cur.execute("""SELECT s.cidade, DATE_FORMAT(s.data,'%Y-%m'),
                     COUNT(DISTINCT s.id_evento)
            FROM dados_status s
            WHERE s.data >= '2022-01-01' AND s.data < '2023-01-01'
              AND LOWER(s.tipo)='cvli'
            GROUP BY s.cidade,DATE_FORMAT(s.data,'%Y-%m')""")
        source=Counter()
        for city,month,n in cur:
            source[(normalize_city(city),month)]+=int(n)
        return source
    finally:
        db.close()


def audit(save=False):
    published=official_rows()
    database=mysql_rows()
    keys=set(published)|set(database)
    diffs=[{"municipio":city,"mes":month,
            "sspds":published.get((city,month),0),
            "mysql":database.get((city,month),0),
            "diferenca":database.get((city,month),0)-published.get((city,month),0)}
           for city,month in sorted(keys)
           if published.get((city,month),0)!=database.get((city,month),0)]
    result={
        "scope":"CVLI, 2022, Ceará, municipio x mes",
        "sspds_official":sum(published.values()),
        "mysql_count":sum(database.values()),
        "official_city_month_buckets":len(published),
        "mysql_city_month_buckets":len(database),
        "matches":len(keys)-len(diffs),
        "mismatches":len(diffs),
        "max_abs_gap":max((abs(d["diferenca"]) for d in diffs),default=0),
        "differences":diffs,
        "official_file_sha256":sha256(OFFICIAL.read_bytes()).hexdigest(),
        "provenance_proved_per_event":False,
        "classification":"COUNT_AGGREGATE_ONLY_NO_GEO_EVENT_ID_PROVENANCE",
        "database_modified":False,
    }
    if save:
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding="utf8")
    return result


if __name__=="__main__":
    report=audit(save=True)
    print(json.dumps({k:v for k,v in report.items() if k!="differences"},indent=2,ensure_ascii=False))
    print("DIFFERENCES_PREVIEW",report["differences"][:10])
