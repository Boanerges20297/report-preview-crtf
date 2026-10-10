"""Publish *source-provenanced* SSPDS CVLI/CVP from MySQL to local CSV.

Does not write to MySQL. Only includes records having matching
dados_status_json, an SSPDS event-detail provenance record.
No victim information exported. Uses atomic replace and duplicate-ID gate.

WARNING: output is a STAGING dataset until monthly SSPDS source counts
reconcile. Do not switch CRTF to it merely because file exists.
"""
from __future__ import annotations

import argparse
import csv
from datetime import date,datetime,time,timezone
from decimal import Decimal
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile

from neighborhoods import bairro_fortaleza

ROOT=Path(__file__).resolve().parents[2]
STAGING=ROOT/"data/raw/sspds_cvli_cvp_verificados.csv"
AUDIT=ROOT/"data/migration/sspds_export_last.json"
COLLECTOR_ENV=Path(__file__).resolve().with_name(".env")
FIELDS=("id_evento","cidade","tipo","data","hora","latitude","longitude",
        "ais","bairro","tipo_evento","consolidado","agencia","arma",
        "sspds_event_type_id","proveniencia")
CVLI_TYPES={3799,3800,3877,3878}

SQL="""SELECT s.id_evento, s.cidade, s.tipo, s.data, s.hora,
      s.latitude, s.longitude, s.ais, s.bairro, s.tipo_evento,
      s.consolidado, s.agencia, s.arma,
      JSON_UNQUOTE(JSON_EXTRACT(j.dados,'$.eventType')) AS sspds_event_type_id
    FROM dados_status AS s
      JOIN dados_status_json AS j ON j.id_evento = s.id_evento
    WHERE LOWER(s.tipo) IN ('cvli','cvp')
    ORDER BY s.id_evento
"""


def convert(value):
    if value is None:
        return ""
    if isinstance(value,(date,datetime,time)):
        return value.isoformat()
    if isinstance(value,Decimal):
        return str(value)
    return str(value)


def prepare_rows(source):
    """Validate all rows BEFORE touching any local output file."""
    seen=set()
    sanitized=[]
    stats={"CVLI":0,"CVP":0,"missing_coordinates":0,
           "fortaleza_cvli_by_year":{},"fortaleza_cvp_by_year":{},
           "fortaleza_without_bairro":0,
           "cvp_event_type_ids":set(),"cvli_event_type_ids":set()}
    for item in source:
        rec={key:convert(item.get(key)) for key in FIELDS if key!="proveniencia"}
        try:
            eid=int(rec["id_evento"])
            event_id=int(rec["sspds_event_type_id"])
        except (TypeError,ValueError):
            raise RuntimeError("Missing SSPDS event identity/provenance; refusing export.")
        if eid<=0 or eid in seen:
            raise RuntimeError("Source-provenanced event ID is duplicated/non-positive. Refusing export.")
        seen.add(eid)
        cat=rec["tipo"].upper()
        if cat not in ("CVLI","CVP"):
            raise RuntimeError("Invalid category in source-provenanced rows.")
        if cat=="CVLI" and event_id not in CVLI_TYPES:
            raise RuntimeError("CVLI row has non-official type ID; refusing export.")
        try:
            d=date.fromisoformat(rec["data"][:10])
        except ValueError:
            raise RuntimeError("Missing/invalid occurrence date, refusing export.")
        if rec["latitude"] and rec["longitude"]:
            try:
                lat=float(rec["latitude"])
                lon=float(rec["longitude"])
                if not -9.0<=lat<=-2.0 or not -43.0<=lon<=-36.0:
                    raise ValueError()
            except ValueError:
                raise RuntimeError("Invalid geographic coordinates in source row.")
        else:
            stats["missing_coordinates"]+=1
        # Recalculate historical Fortaleza bairro with the same official
        # polygon used at import time. Do not trust an old free-text field.
        if rec["cidade"].strip().upper()=="FORTALEZA":
            rec["bairro"]=bairro_fortaleza(rec["latitude"],rec["longitude"]) or ""
            if not rec["bairro"]:
                stats["fortaleza_without_bairro"]+=1
        rec["id_evento"]=str(eid)
        rec["tipo"]=cat
        rec["sspds_event_type_id"]=str(event_id)
        rec["proveniencia"]="dados_status_json"
        stats[cat]+=1
        stats["cvli_event_type_ids" if cat=="CVLI" else "cvp_event_type_ids"].add(event_id)
        if rec["cidade"].strip().upper()=="FORTALEZA":
            k="fortaleza_cvli_by_year" if cat=="CVLI" else "fortaleza_cvp_by_year"
            key=str(d.year)
            stats[k][key]=stats[k].get(key,0)+1
        sanitized.append(rec)
    stats["cvp_event_type_ids"]=sorted(stats["cvp_event_type_ids"])
    stats["cvli_event_type_ids"]=sorted(stats["cvli_event_type_ids"])
    if not sanitized:
        raise RuntimeError("No source-provenanced records found; refusing to replace local dataset.")
    return sanitized,stats


def query_rows():
    """Read-only database connection; no modifications, no schema updates."""
    from dotenv import load_dotenv
    load_dotenv(COLLECTOR_ENV)
    import mysql.connector
    db=mysql.connector.connect(
        host=os.getenv("MYSQL_HOST","localhost"),
        port=int(os.getenv("MYSQL_PORT","3306")),
        user=os.getenv("MYSQL_USER"),
        password=os.getenv("MYSQL_PASSWORD"),
        database=os.getenv("MYSQL_DATABASE"),
        charset="utf8mb4",
        use_unicode=True,
        connection_timeout=25,
    )
    try:
        cur=db.cursor(dictionary=True)
        try:
            cur.execute("SET SESSION TRANSACTION READ ONLY")
            cur.execute("START TRANSACTION WITH CONSISTENT SNAPSHOT")
            cur.execute(SQL)
            all_records=[]
            while True:
                batch=cur.fetchmany(1500)
                if not batch:
                    break
                all_records.extend(batch)
            db.rollback()
            return all_records
        finally:
            cur.close()
    finally:
        db.close()


def create_audit(rows,stats,source_location="MySQL dados_status JOIN dados_status_json"):
    return {"created_utc":datetime.now(timezone.utc).isoformat(),
        "source":source_location,
        "verified_rows":len(rows),"counts":stats,
        "output_file":str(STAGING),
        "provenance":"Only rows with matched raw SSPDS detail JSON",
        "sensitive_fields_excluded":["nome_vitima","idade","sexo",
                 "comment","editar","excluir","full_original_json"],
        "status":"STAGING_NOT_SCIENTIFICALLY_RECONCILED",
        "warnings":[
          "Shadow rows from legacy MySQL with no SSPDS JSON were intentionally excluded.",
          "CVP source coverage and 2026 CVLI completeness need source monthly reconciliation.",
          "CRTF active consolidated dataset is not replaced by this export.",
          "No MySQL write; no external API calls."]}


def csv_bytes(rows):
    import io
    string=io.StringIO(newline="")
    writer=csv.DictWriter(string,fieldnames=FIELDS,extrasaction="raise",lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return string.getvalue().encode("utf-8-sig")


def atomic_publish(rows,stats,output=STAGING,audit_path=AUDIT,apply=False):
    report=create_audit(rows,stats)
    encoded=csv_bytes(rows)
    report["sha256"]=sha256(encoded).hexdigest()
    report["bytes"]=len(encoded)
    report["published"]=False
    if not apply:
        return report
    output=Path(output)
    audit_path=Path(audit_path)
    if output.exists() and not output.is_file():
        raise RuntimeError("Output path is not a regular file.")
    output.parent.mkdir(parents=True,exist_ok=True)
    audit_path.parent.mkdir(parents=True,exist_ok=True)
    temp_path=None
    try:
        with tempfile.NamedTemporaryFile(dir=output.parent,prefix=".sspds_verified_",suffix=".csv.tmp",delete=False) as f:
            f.write(encoded)
            f.flush()
            os.fsync(f.fileno())
            temp_path=Path(f.name)
        if sha256(temp_path.read_bytes()).hexdigest()!=report["sha256"]:
            raise RuntimeError("Staged file hash verification failed.")
        os.replace(temp_path,output)
        temp_path=None
        report["published"]=True
        audit_path.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
        return report
    finally:
        if temp_path is not None and temp_path.exists():
            temp_path.unlink()


def export_from_mysql(*,apply=False,output=STAGING,audit_path=AUDIT):
    rows,stats=prepare_rows(query_rows())
    report=atomic_publish(rows,stats,output=output,audit_path=audit_path,apply=apply)
    return report


def main(argv=None):
    parser=argparse.ArgumentParser(description="Read-only SSPDS provenance export from MySQL to local staging CSV.")
    parser.add_argument("--aplicar",action="store_true",
                        help="Write the validated CSV atomically. Without it, dry run.")
    arguments=parser.parse_args(argv)
    report=export_from_mysql(apply=arguments.aplicar)
    print(json.dumps({k:v for k,v in report.items() if k not in ("warnings",)},indent=2,ensure_ascii=False))


if __name__=="__main__":
    main()
