"""Fortaleza 121-bairro point-in-polygon classification; no Nominatim/web.

Covers both the SSPDS MySQL upsert and the verified local publication.
"""
from __future__ import annotations
from unittest.mock import Mock
from pathlib import Path
import sys
import pytest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts/sspds"))
from neighborhoods import bairro_fortaleza,official_bairros
from processar_dados_status_mysql import save_event
from publish_local import prepare_rows


def official_sample():
    names,codes,shapes,tree=official_bairros()
    pt=shapes[5].representative_point()
    return names[5],pt.y,pt.x

class Guard:
    def __init__(self):self.rows={}
    def check(self,row):pass
    def record(self,row):self.rows[row["id_evento"]]=row


class Cursor:
    def __init__(self):self.calls=[]
    def execute(self,*args):self.calls.append(args)


def event(lat,lon,city=64):
    return {"id":99998,"city":city,"cityName":"Fortaleza" if city==64 else "Sobral",
            "eventType":3877,"eventTypeName":"HOMICIDIO DOLOSO",
            "crimeDate":"2025-08-05","crimeHour":"13:00:00",
            "latitude":lat,"longitude":lon,
            "victimName":None,"victimSex":None,"victimAge":None}


def test_polygon_integrity_and_deterministic_attribution():
    names,ids,shapes,tree=official_bairros()
    assert len(names)==len(ids)==121
    for i in (0,5,55,120):
        p=shapes[i].representative_point()
        assert bairro_fortaleza(p.y,p.x)==names[i]
    assert bairro_fortaleza(None,None) is None
    assert bairro_fortaleza(-3.7,-38.2) is None
    assert bairro_fortaleza("invalid","-38.5") is None


def test_mysql_row_contains_bairro_when_fortaleza():
    name,lat,lon=official_sample()
    cursor=Cursor(); guard=Guard()
    fields=["id_evento","nome_vitima","sexo","idade","tipo_evento","agencia",
            "cidade","arma","data","hora","latitude","longitude","ais",
            "bairro","consolidado","tipo"]
    cols={f:"varchar(255)" for f in fields}
    cols["id_evento"]="bigint"
    cols.update(_has_unique=True,_duplicate_guard=guard)
    save_event(cursor,event(lat,lon),cols,{3877},set(),{64:"Fortaleza"})
    assert guard.rows[99998]["bairro"]==name
    assert float(guard.rows[99998]["latitude"])==lat
    assert float(guard.rows[99998]["longitude"])==lon
    assert len(cursor.calls)==2
    assert name in cursor.calls[0][1]


def test_non_fortaleza_cannot_invent_bairro():
    name,lat,lon=official_sample()
    cursor=Cursor();guard=Guard()
    fields=["id_evento","nome_vitima","sexo","idade","tipo_evento","agencia",
            "cidade","arma","data","hora","latitude","longitude","ais",
            "bairro","consolidado","tipo"]
    cols={f:"varchar(255)" for f in fields}
    cols["id_evento"]="bigint"
    cols.update(_has_unique=True,_duplicate_guard=guard)
    save_event(cursor,event(lat,lon,city=118),cols,{3877},set(),
        {64:"Fortaleza",118:"Sobral"})
    assert guard.rows[99998].get("bairro") is None


def test_local_staging_gets_bairro_using_same_polygon():
    name,lat,lon=official_sample()
    rows,stats=prepare_rows([{
       "id_evento":99998,"cidade":"Fortaleza","tipo":"CVLI","data":"2025-08-05",
       "latitude":lat,"longitude":lon,"ais":18,"bairro":None,
       "sspds_event_type_id":3877,
    }])
    assert rows[0]["bairro"]==name
    assert rows[0]["ais"]=="18"


def test_importer_does_not_reference_reverse_geocoding_services():
    text=(ROOT/"scripts/sspds/neighborhoods.py").read_text(encoding="utf8").lower()
    assert "nominatim(" not in text
    assert "from geopy" not in text
    assert "requests" not in text
    assert "urllib" not in text
