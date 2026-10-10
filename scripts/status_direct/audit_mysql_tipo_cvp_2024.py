"""R6.17 read-only MYSQL audit of dados_status.tipo=CVP in Fortaleza/2024.

EXPLICIT user authorization for consultation only. The MySQL is a
SEPARATE historical mirror, not a download/source of truth.
SQL is only SELECT / SHOW and connection is read-only transaction.
Never copy credentials, event rows, people, coordinates or IDs.
Outputs aggregate counts to runtime/mysql_readonly isolated directory.
"""
from __future__ import annotations
from collections import OrderedDict
from pathlib import Path
from datetime import datetime,timezone
import json,os
import mysql.connector
from dotenv import load_dotenv

ROOT=Path(__file__).resolve().parents[2]
ENV=ROOT.parent/"dados"/"_status"/".env"
OUT=ROOT/"data/runtime/research/mysql_readonly/r617_tipo_CVP_Fortaleza_2024.json"
OFFICIAL_2024_CVP=25085
DIRECT_STATUS_API_2024_CVP=92

def normalized(x):
    return str(x or "").strip().upper()

def main():
    if not ENV.is_file():
        raise RuntimeError("Authorized existing local MySQL environment missing; no access attempted")
    load_dotenv(ENV,override=False)
    opts=dict(
        host=os.getenv("MYSQL_HOST","localhost"),
        port=int(os.getenv("MYSQL_PORT","3306")),
        user=os.getenv("MYSQL_USER"),
        password=os.getenv("MYSQL_PASSWORD"),
        database=os.getenv("MYSQL_DATABASE"),
        charset="utf8mb4",
        use_unicode=True,
        connection_timeout=20,
        autocommit=False,
    )
    if not opts["user"] or not opts["database"]:
        raise RuntimeError("Missing MySQL database settings (never printed)")
    conn=mysql.connector.connect(**opts)
    try:
        conn.start_transaction(consistent_snapshot=True,readonly=True)
        cur=conn.cursor(dictionary=True)
        try:
            cur.execute("SHOW COLUMNS FROM dados_status")
            fields={x["Field"] for x in cur.fetchall()}
            required={"id_evento","tipo","data","cidade","tipo_evento"}
            if not required<=fields:
                raise RuntimeError("Unexpected dados_status schema: cannot run verified query")
            params=("2024-01-01","2025-01-01")
            cur.execute("""
                SELECT MONTH(data) AS mes,
                       COUNT(*) AS linhas,
                       COUNT(DISTINCT id_evento) AS ids_distintos
                FROM dados_status
                WHERE data >= %s AND data < %s
                  AND UPPER(TRIM(cidade)) = 'FORTALEZA'
                  AND UPPER(TRIM(tipo)) = 'CVP'
                GROUP BY MONTH(data) ORDER BY mes
            """,params)
            months=[{"mes":int(r["mes"]),"linhas":int(r["linhas"]),
                     "ids_distintos":int(r["ids_distintos"])} for r in cur.fetchall()]
            month_map={m["mes"]:m for m in months}
            allmonths=[{"mes":m,"linhas":month_map.get(m,{}).get("linhas",0),
                        "ids_distintos":month_map.get(m,{}).get("ids_distintos",0)}
                       for m in range(1,13)]
            total=sum(x["linhas"] for x in allmonths)
            distinct=sum(x["ids_distintos"] for x in allmonths)
            cur.execute("""
                SELECT COALESCE(NULLIF(UPPER(TRIM(tipo)),''),'[VAZIO]') AS classe,
                       COUNT(*) AS linhas
                FROM dados_status
                WHERE data >= %s AND data < %s
                  AND UPPER(TRIM(cidade)) = 'FORTALEZA'
                GROUP BY classe ORDER BY linhas DESC
            """,params)
            class_counts={str(x["classe"]):int(x["linhas"]) for x in cur.fetchall()}
            cur.execute("""
                SELECT YEAR(data) AS ano,COUNT(*) AS linhas,
                       COUNT(DISTINCT id_evento) AS ids_distintos
                FROM dados_status
                WHERE data >= '2023-01-01' AND data < '2026-01-01'
                  AND UPPER(TRIM(cidade)) = 'FORTALEZA'
                  AND UPPER(TRIM(tipo)) = 'CVP'
                GROUP BY YEAR(data) ORDER BY ano
            """)
            years={str(x["ano"]):{"linhas":int(x["linhas"]),
                    "ids_distintos":int(x["ids_distintos"])} for x in cur.fetchall()}
            cur.execute("""
                SELECT COALESCE(NULLIF(UPPER(TRIM(tipo)),''),'[VAZIO]') AS classe,
                       COUNT(*) AS linhas
                FROM dados_status
                WHERE data >= %s AND data < %s
                  AND UPPER(TRIM(cidade)) = 'FORTALEZA'
                  AND UPPER(tipo_evento) LIKE '%ROUBO%'
                GROUP BY classe ORDER BY linhas DESC
            """,params)
            robbery_2024={str(x["classe"]):int(x["linhas"]) for x in cur.fetchall()}
            audit={
               "schema":"CRTF_R617_MYSQL_TIPO_CVP_2024_READONLY_V1",
               "query_date_utc":datetime.now(timezone.utc).isoformat(),
               "source":"SEPARATE legacy MySQL dados_status (not the Status API or SSPDS XLSX)",
               "db_transaction":"READ ONLY CONSISTENT SNAPSHOT",
               "filter":"UPPER(TRIM(cidade))='FORTALEZA' AND UPPER(TRIM(tipo))='CVP' AND data year 2024",
               "annual_cvp_mysql_fortaleza_2024":total,
               "annual_distinct_source_event_ids_sum_month":distinct,
               "month_breakdown":allmonths,
               "all_types_mysql_2024":class_counts,
               "CVP_mysql_2023_2025_context":years,
               "robbery_labeled_type_distribution_2024":robbery_2024,
               "official_2024_sspds_cvp_separate_reference":OFFICIAL_2024_CVP,
               "status_api_2024_source_204_separate_reference":DIRECT_STATUS_API_2024_CVP,
               "numerical_ratio_mysql_to_official_not_certified_coverage":round(total/OFFICIAL_2024_CVP,6),
               "api_direct_2024_lower_or_equal_to_mysql":DIRECT_STATUS_API_2024_CVP<=total,
               "not_merging_records":True,
               "no_mysql_mutations":True,
               "no_personal_data_exported":True,
               "no_2026_2027_access":True
            }
        finally:
            cur.close()
        conn.rollback()  # close read-only snapshot with no changes
    finally:
        conn.close()
    OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_text(json.dumps(audit,indent=2,ensure_ascii=False),encoding="utf8")
    print(json.dumps({
       "mysql_2024_cvp":total,"ids_distintos":distinct,
       "official_2024":OFFICIAL_2024_CVP,
       "status_api_2024":DIRECT_STATUS_API_2024_CVP,
       "months":allmonths,
       "all_tipo_counts_2024":class_counts,
       "year_context":years,
       "robbery_tipo_counts_2024":robbery_2024,
       "audit_file":str(OUT.relative_to(ROOT)),
    },ensure_ascii=False))
if __name__=="__main__":main()
