"""Offline contracts of the migrated source-code SSPDS collector and CSV publisher.

No SSPDS network connection, no MySQL writes, and no personal data.
"""
from __future__ import annotations

from copy import deepcopy
import csv
import hashlib
import json
from pathlib import Path
import sys

import pytest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts/sspds"))
from publish_local import prepare_rows,atomic_publish,FIELDS,CVLI_TYPES,STAGING,AUDIT


def source_event(eid=12,category="CVLI",type_id=3877,year="2025",city="FORTALEZA"):
    return {
       "id_evento":eid,"cidade":city,"tipo":category,
       "data":year+"-01-15","hora":"13:20:00",
       "latitude":-3.75,"longitude":-38.52,"ais":None,
       "bairro":None,"tipo_evento":"HOMICIDIO DOLOSO",
       "consolidado":None,"agencia":None,"arma":None,
       "sspds_event_type_id":type_id,
       "nome_vitima":"SENSITIVE_NAME_DO_NOT_EXPORT",
       "full_original_json":"NEVER_PUBLISH_RAW_JSON"
    }


def test_source_provenance_and_minimal_columns():
    rows,stats=prepare_rows([source_event(),source_event(13,"CVP",3801)])
    assert len(rows)==2
    assert stats["CVLI"]==1 and stats["CVP"]==1
    assert set(rows[0])==set(FIELDS)
    assert all("SENSITIVE_NAME" not in str(x) for x in rows)
    assert all("NEVER_PUBLISH_RAW_JSON" not in str(x) for x in rows)
    assert set(stats["cvli_event_type_ids"])<=CVLI_TYPES


def test_duplicate_id_fails_closed():
    with pytest.raises(RuntimeError,match="duplicated"):
        prepare_rows([source_event(),source_event()])


def test_non_official_cvli_type_blocks_publication():
    with pytest.raises(RuntimeError,match="non-official type"):
        prepare_rows([source_event(type_id=500000)])


def test_impossible_coordinates_block_publication():
    with pytest.raises(RuntimeError,match="Invalid geographic"):
        prepare_rows([source_event() | {"latitude":999}])


def test_empty_dataset_cannot_overwrite():
    with pytest.raises(RuntimeError,match="No source-provenanced"):
        prepare_rows([])


def test_only_explicit_apply_writes_atomic_snapshot(tmp_path):
    rows,stats=prepare_rows([source_event(),source_event(13,"CVP",3801)])
    out=tmp_path/"raw"/"staging.csv"
    audit=tmp_path/"meta"/"publish.json"
    dry=atomic_publish(rows,stats,output=out,audit_path=audit,apply=False)
    assert dry["published"] is False
    assert dry["status"].startswith("STAGING")
    assert not out.exists()
    report=atomic_publish(rows,stats,output=out,audit_path=audit,apply=True)
    assert out.exists() and audit.exists()
    assert report["published"] is True
    assert hashlib.sha256(out.read_bytes()).hexdigest()==report["sha256"]
    with out.open(encoding="utf-8-sig",newline="") as inp:
        saved=list(csv.DictReader(inp))
    assert [x["id_evento"] for x in saved]==["12","13"]
    assert set(saved[0])==set(FIELDS)
    assert "SENSITIVE_NAME" not in out.read_text(encoding="utf-8-sig")
    # Repeat publication is deterministic at the source bytes level.
    again=atomic_publish(rows,stats,output=out,audit_path=audit,apply=True)
    assert again["sha256"]==report["sha256"]


def test_canonical_crtf_dataset_not_replaced():
    assert STAGING.name=="sspds_cvli_cvp_verificados.csv"
    assert STAGING.name!="dados_status_ocorrencias_gerais_ENRIQUECIDO.csv"
    assert AUDIT.is_relative_to(ROOT/"data/migration")


def test_collector_requires_explicit_mysql_write_authorization():
    text=(ROOT/"scripts/sspds/processar_dados_status_mysql.py").read_text(encoding="utf8")
    assert "--confirmar-gravacao" in text
    assert "if not args.validar_fonte and not args.confirmar_gravacao:" in text
    assert "export_from_mysql(apply=True)" in text


@pytest.mark.skipif(not (ROOT/"data/raw/dados_status_ocorrencias_gerais_ENRIQUECIDO.csv").exists(),
      reason="Local source data not mounted")
def test_local_raw_is_gitignored():
    # The CSV contains sensitive event-level information, and must never be tracked.
    import subprocess
    proc=subprocess.run(["git","check-ignore","-q",
        "data/raw/dados_status_ocorrencias_gerais_ENRIQUECIDO.csv"],cwd=ROOT)
    assert proc.returncode==0
