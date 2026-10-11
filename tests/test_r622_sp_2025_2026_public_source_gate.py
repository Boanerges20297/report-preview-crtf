"""R6.22: SP official 2026 original data and spatial-methodology gates.
These are documentation/quality tests, not a training run.
"""
import hashlib,json,zipfile
from pathlib import Path
from shapely.geometry import shape
R=Path(__file__).resolve().parents[1]
RA=R/"data/raw/sspds_sp_publico"
RT=R/"data/runtime/research"
SHA26="a2f003954f8c1c9912d242081fabb5736439af5fb2f7792298f9dc13305eff29"
SHA25="4ab5b40229d245a0f50b65e74ea9e9b7750bbdb3bff7b02d961d78b9c4143d8c"

def r26():
    return json.loads((RT/"r622_sp2026_capital_source_quality.json").read_text(encoding="utf8"))

def test_2026_original_complete_not_merely_http_head():
    p=RA/"SPDadosCriminais_2026.xlsx"
    assert p.stat().st_size==126209129
    assert hashlib.sha256(p.read_bytes()).hexdigest()==SHA26
    with zipfile.ZipFile(p) as z:
        assert z.testzip() is None
        assert len([n for n in z.namelist() if n in (
            "xl/worksheets/sheet2.xml","xl/worksheets/sheet3.xml")])==2

def test_2025_original_download_complete_and_2024_unmodified():
    a=RA/"SPDadosCriminais_2025.xlsx"
    b=RA/"SPDadosCriminais_2024.xlsx"
    assert a.stat().st_size==195899014
    assert hashlib.sha256(a.read_bytes()).hexdigest()==SHA25
    assert b.stat().st_size==197574881

def test_dynamic_schema_identifies_insertion_2026():
    info=json.loads((RT/"r622_sp2026_schema.json").read_text(encoding="utf8"))
    sheets=[x["header_labels"] for x in info["headings"] if x["sheet"].endswith(("sheet2.xml","sheet3.xml"))]
    assert len(sheets)==2 and sheets[0]==sheets[1]
    columns=sheets[0]
    assert len(columns)==30
    assert columns.index("LATITUDE")>columns.index("BAIRRO")
    assert columns.index("DESCR_TIPOLOCAL")+1==columns.index("DESCR_SUBTIPOLOCAL")
    assert "DATA_OCORRENCIA_BO" in columns and "ANO_ESTATISTICA" in columns

def test_2026_capital_candidate_does_not_pass_target_gate():
    report=r26()
    assert report["source_sha256"]==SHA26
    assert not report["not_CVLI_victim_target_validated"] is False
    assert report["totals"]["city_rows"]==296282
    assert report["totals"]["geo_numeric"]==288354
    assert report["totals"]["geo_conservative_SP_metro_bbox"]==255420
    assert report["totals"]["geo_outside_conservative_box"]==32934
    assert report["totals"]["geo_missing_or_non_numeric"]==7928
    assert report["totals"]["bairro_nonempty_cell"]==296258
    assert report["totals"]["occurrence_date_serial_parsed"]==296282
    assert report["no_individual_records_or_spatial_risk_exported"]

def test_2026_status_months_only_Jan_Aug_and_older_crimes_present():
    report=r26()
    assert report["year_stat_counts"]=={"2026":296282}
    assert set(report["month_stat_counts"])=={str(i) for i in range(1,9)}
    assert sum(report["month_stat_counts"].values())==296282
    assert report["actual_occurrence_month_counts"]["2025-12"]>0
    assert not any(x.startswith("2026-09") for x in report["actual_occurrence_month_counts"])
    assert report["not_year_closed"]

def test_public_ibge_municipality_geometry_exists_and_valid():
    p=RA/"IBGE_3550308_snapshot_20261010.geojson"
    doc=json.loads(p.read_text(encoding="utf8"))
    assert doc["type"]=="FeatureCollection" and len(doc["features"])==1
    poly=shape(doc["features"][0]["geometry"])
    assert poly.is_valid and poly.area>0
    assert -47<poly.bounds[0]<-46 and -24.5<poly.bounds[1]<-23
    assert hashlib.sha256(p.read_bytes()).hexdigest()=="f1bdf75deb96e3f7a990387b2e74cde752ddb8e87eebe448de006e36926bb718"

def test_2025_and_2026_no_Ceara_source_or_private_sql_mixing():
    for year in (2025,2026):
        report=json.loads((RT/f"r622_sp{year}_capital_source_quality.json").read_text(encoding="utf8"))
        assert report["source_original"]==f"SSP-SP SPDadosCriminais_{year}.xlsx"
        assert report["no_Ceara_MYSQL_or_GitHub_connector_used"]
        assert report["2027B1_not_read"]
        assert report["contains_bairro_and_coordinates"]
        assert report["not_CVLI_victim_target_validated"]
