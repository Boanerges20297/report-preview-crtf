"""Unit tests: public SSPDS count contracts and safe candidate export."""
from __future__ import annotations
from collections import Counter
from datetime import date,timedelta
from pathlib import Path
import sys

import pytest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts/sspds"))
from auditar_planilhas_publicas import excel_day
from auditar_municipios_2022 import normalize_city
from conciliar_contagens_oficiais import monthly_csv
from exportar_cvli_2022_candidato import (
    validate_rows,persist_atomic,csv_payload,PROVENANCE
)


def example_source():
    return [{
      "id_evento":101,"cidade":"Fortaleza","tipo":"CVLI",
      "data":date(2022,5,10),"hora":"08:15:00",
      "latitude":-3.74,"longitude":-38.56,"ais":None
    },{
      "id_evento":102,"cidade":"Maracanaú","tipo":"CVLI",
      "data":date(2022,5,11),"hora":"18:00:00",
      "latitude":-3.87,"longitude":-38.65,"ais":12
    }]


def test_excel_dates_and_city_normalization():
    # 39814 is a valid day serial from the public Excel 2009 sheet.
    assert excel_day("39814")==date(2009,1,1)
    assert excel_day("10/05/2022")==date(2022,5,10)
    assert excel_day("2022-05-10")==date(2022,5,10)
    assert excel_day("no-date") is None
    assert normalize_city("  Maracanaú ")=="maracanau"
    assert normalize_city(" FORTALEZA ")=="fortaleza"


def test_future_reference_discrepancy_blocks_export():
    source=example_source()
    actual=Counter({("fortaleza","2022-05"):1,("maracanau","2022-05"):1})
    rows,stats=validate_rows(source,actual)
    assert len(rows)==2
    assert stats["municipality_month_cells_verified"]==2
    assert all(row["nivel_proveniencia"]==PROVENANCE for row in rows)
    assert all("vitima" not in row for row in rows)
    expected=actual.copy()
    expected[("fortaleza","2022-05")]=2
    with pytest.raises(RuntimeError,match="not exact"):
        validate_rows(source,expected)


def test_duplicate_or_missing_identity_is_refused():
    bad=example_source()
    bad[1]["id_evento"]=101
    with pytest.raises(RuntimeError,match="duplicate"):
        validate_rows(bad,Counter())
    with pytest.raises(ValueError,match="source unavailable"):
        validate_rows([],Counter())


def test_persist_atomic_idempotent(tmp_path):
    p=tmp_path/"raw/a.csv"
    data=b"private research data\n"
    assert persist_atomic(p,data)=="CREATED_OR_UPDATED"
    assert persist_atomic(p,data)=="UNCHANGED"
    assert p.read_bytes()==data
    assert persist_atomic(p,b"replacement\n")=="CREATED_OR_UPDATED"
    assert p.read_bytes()==b"replacement\n"


def test_monthly_csv_supports_ceara_and_fortaleza_without_scope_blend(tmp_path):
    p=tmp_path/"sample.csv"
    p.write_text(
        "id_evento,cidade,tipo,data\n"
        "1,Fortaleza,CVLI,2022-01-01\n"
        "2,Sobral,CVLI,2022-01-02\n"
        "3,Sobral,CVP,2022-01-02\n",
        encoding="utf8"
    )
    from conciliar_contagens_oficiais import monthly_csv
    city=monthly_csv(p,scope="FORTALEZA")
    state=monthly_csv(p,scope="CEARA")
    assert city[("CVLI","2022-01")]["records"]==1
    assert state[("CVLI","2022-01")]["records"]==2
    assert ("CVP","2022-01") not in city
    assert state[("CVP","2022-01")]["records"]==1
    with pytest.raises(ValueError,match="Scope"):
        monthly_csv(p,scope="BRASIL")
