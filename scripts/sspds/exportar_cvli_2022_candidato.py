"""CVLI geocoded 2022 as NON-CANONICAL research candidate only.

Public SSPDS Excel proves 2,970 victim totals in Ceará; MySQL has
2,970 technically distinct CVLI rows matching 923/923 city-month
buckets, but NO source JSON individual evidence for the 2022 rows.
This exporter neither manufactures event provenance nor activates
2022 in the canonical CRTF dataset. It only writes a local Git-ignored
candidate without victim personally identifying information.

No INSERT/UPDATE to MySQL; dry run unless --aplicar.
"""
from __future__ import annotations

import argparse
from collections import Counter
import csv
from datetime import date,datetime,time,timezone
from decimal import Decimal
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import tempfile

from dotenv import load_dotenv
import mysql.connector
from auditar_municipios_2022 import normalize_city, official_rows
from neighborhoods import bairro_fortaleza

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/"data/raw/cvli_2022_mysql_candidato_nao_comprovado.csv"
AUDIT=ROOT/"data/runtime/research/cvli_2022_candidato_auditoria.json"
OFFICIAL=ROOT/"data/raw/sspds_publicacoes/CVLI_2009_a_2025.xlsx"
COLS=("id_evento","cidade","tipo","data","hora",
      "latitude","longitude","ais","bairro","nivel_proveniencia")
PROVENANCE="MYSQL_AGGREGADO_923_923_SEM_JSON"


def read_mysql_2022():
    load_dotenv(ROOT/"scripts/sspds/.env")
    con=mysql.connector.connect(
       host=os.getenv("MYSQL_HOST","localhost"),
       port=int(os.getenv("MYSQL_PORT","3306")),
       user=os.getenv("MYSQL_USER"),password=os.getenv("MYSQL_PASSWORD"),
       database=os.getenv("MYSQL_DATABASE"),connection_timeout=20)
    try:
        cur=con.cursor(dictionary=True)
        try:
            cur.execute("SET SESSION TRANSACTION READ ONLY")
            cur.execute("START TRANSACTION WITH CONSISTENT SNAPSHOT")
            cur.execute("""SELECT s.id_evento,s.cidade,s.tipo,s.data,s.hora,
                           s.latitude,s.longitude,s.ais
                       FROM dados_status s
                       WHERE LOWER(s.tipo)='cvli'
                         AND s.data>='2022-01-01' AND s.data<'2023-01-01'
                       ORDER BY s.id_evento""")
            rows=cur.fetchall()
            con.rollback()
            return rows
        finally:cur.close()
    finally:con.close()


def fmt(x):
    if x is None:
        return ""
    if isinstance(x,(date,datetime,time)):
        return x.isoformat()
    if isinstance(x,Decimal):
        return str(x)
    return str(x)


def validate_rows(source,reference):
    if not isinstance(source,list) or not source:
        raise ValueError("2022 source unavailable")
    ids=set()
    actual=Counter()
    result=[]
    outside_bairro=0
    without_ais=0
    for item in source:
        city=normalize_city(item.get("cidade"))
        d=fmt(item.get("data"))[:10]
        try:
            when=date.fromisoformat(d)
            number=int(item["id_evento"])
            lat=float(item["latitude"])
            lon=float(item["longitude"])
        except (TypeError,ValueError,KeyError):
            raise RuntimeError("Malformed georeferenced 2022 historical CVLI record") from None
        if when.year!=2022 or not -9<=lat<=-2 or not -43<=lon<=-36:
            raise RuntimeError("Invalid date/coordinates in 2022 source")
        if not city or number<=0 or number in ids:
            raise RuntimeError("Missing city or duplicate technical ID")
        ids.add(number)
        actual[(city,d[:7])]+=1
        bairro=bairro_fortaleza(lat,lon) if city=="fortaleza" else None
        if city=="fortaleza" and not bairro:
            outside_bairro+=1
        if fmt(item.get("ais")).strip()=="":
            without_ais+=1
        result.append({
            "id_evento":str(number),
            "cidade":fmt(item.get("cidade")).strip(),
            "tipo":"CVLI",
            "data":d,
            "hora":fmt(item.get("hora")),
            "latitude":fmt(item.get("latitude")),
            "longitude":fmt(item.get("longitude")),
            "ais":fmt(item.get("ais")),
            "bairro":bairro or "",
            "nivel_proveniencia":PROVENANCE,
        })
    if actual!=reference:
        d=(actual-reference)+(reference-actual)
        raise RuntimeError(
           f"Official monthly municipality reconciliation not exact; "
           f"{len(d)} mismatched buckets. Refuse export."
        )
    return result,{"records":len(result),"distinct_technical_ids":len(ids),
                   "bairros_fortaleza_nao_localizados":outside_bairro,
                   "ais_ausente":without_ais,
                   "municipality_month_cells_verified":len(reference)}


def csv_payload(rows):
    s=io.StringIO(newline="")
    out=csv.DictWriter(s,fieldnames=COLS,lineterminator="\n",
                       extrasaction="raise")
    out.writeheader()
    out.writerows(rows)
    return s.getvalue().encode("utf-8-sig")


def persist_atomic(path,content):
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.is_file() and path.read_bytes()==content:
        return "UNCHANGED"
    temp=None
    try:
        with tempfile.NamedTemporaryFile(
           dir=path.parent,delete=False,prefix=".cvli22_",
           suffix=".tmp") as f:
            f.write(content)
            f.flush()
            os.fsync(f.fileno())
            temp=Path(f.name)
        os.replace(temp,path)
        temp=None
        return "CREATED_OR_UPDATED"
    finally:
        if temp is not None and temp.exists():
            temp.unlink()


def export(*,apply=False,source=None,reference=None,
           output=OUT,audit=AUDIT):
    if source is None:
        source=read_mysql_2022()
    if reference is None:
        reference=official_rows()
    rows,details=validate_rows(source,reference)
    encoded=csv_payload(rows)
    digest=sha256(encoded).hexdigest()
    report={
      "status":"RESEARCH_CANDIDATE_NOT_OFFICIAL_SOURCE_PROVENANCED",
      "source":"dados_status MySQL 2022 CVLI, READ ONLY",
      "verified_against":"SSPDS official municipality-month published XLSX",
      "published_official_cvli_sha256":sha256(OFFICIAL.read_bytes()).hexdigest(),
      "candidate_local_file_sha256":digest,
      "provenance_tag":PROVENANCE,
      "geocoded_training_eligible":False,
      "can_replace_verified_source":False,
      "contains_victim_personal_data":False,
      "rows":details,
      "applied":False,
      "output":str(output),
    }
    if apply:
        report["file_write"]=persist_atomic(output,encoded)
        report["applied"]=True
        persist_atomic(audit,json.dumps(report,indent=2,ensure_ascii=False).encode("utf8"))
    return report


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--aplicar",action="store_true",
                        help="Write only ignored local CSV and metadata; no DB changes")
    opts=parser.parse_args()
    print(json.dumps(export(apply=opts.aplicar),indent=2,ensure_ascii=False))
