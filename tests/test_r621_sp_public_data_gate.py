"""R6.21 real SSP-SP public 2024 XLSX data-source quality assertions.
Requires the independently downloaded official RAW and generated local
aggregate metadata; does not disclose BO, exact event coordinates or names.
"""
from pathlib import Path
import json,hashlib,zipfile
import pytest

ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/"data/raw/sspds_sp_publico/SPDadosCriminais_2024.xlsx"
REPORT=ROOT/"data/runtime/research/r621_sp2024_original_city_geo_audit.json"
SHA="b58715efaf1128c971fc5113b5a856cbb29e3e09ece8706e2eec1827fbf10d26"
@pytest.fixture(scope="module")
def source():
    if not RAW.exists() or not REPORT.exists():
        pytest.skip("SSP-SP public originals are locally archived only; not in Git")
    return json.loads(REPORT.read_text(encoding="utf8"))

def test_public_archive_integrity(source):
    assert RAW.stat().st_size==197574881
    assert source["source_SHA256"]==SHA
    assert zipfile.is_zipfile(RAW)

def test_real_world_2024_capital_location_counts(source):
    x=source["capital_totals"]
    assert x["SP_city_rows"]==476913
    assert x["other_municipalities"]==714901
    assert x["SP_city_rows"]+x["other_municipalities"]==1191814
    assert x["geo_numeric"]+x["geo_missing_or_non_numeric"]==x["SP_city_rows"]
    assert x["geo_numeric"]==420436
    assert x["geo_within_conservative_metro_bbox"]==382301
    assert x["geo_outside_conservative_metro_bbox"]==38135

def test_neighborhood_date_and_competency_fields(source):
    x=source["capital_totals"]
    assert x["crime_date_present"]==476913
    assert x["bairro_present"]==475478
    assert x["bairro_missing"]==1435
    assert x["year_stat_present"]==476913
    assert x["month_stat_present"]==476913

def test_nature_fields_are_broad_and_not_cvli_truth(source):
    labels=source["nature_label_aggregate"]
    assert labels["Furto (art. 155)"]==283640
    assert labels["Roubo (art. 157)"]==127746
    assert labels["Homicídio (art. 121)"]==1062
    assert source["records_are_not_verified_unique_crimes_or_victims"]

def test_source_data_not_committed_or_exported(source):
    assert source["no_personal_BO_numbers_or_precise_locations_exported"]
    assert not source["has_official_neighborhood_boundaries_loaded"]
    assert "data/raw/sspds_sp_publico/SPDadosCriminais_2024.xlsx"==source["path"].replace("\\","/")
    assert len(source["sheet_aggregates"])==2
    assert sum(x["row_count"] for x in source["sheet_aggregates"])==1191814
