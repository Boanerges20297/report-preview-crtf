"""Status 202/204 source-only collector tests; offline/no network, synthetic data."""
from datetime import date
import json
import pytest
from scripts.status_direct import status_source_collector as c

def sample(**changed):
    data={"id":12345,"sourceName":"CVLI","cityName":"Fortaleza",
        "crimeDate":"2024-09-15","crimeHour":"10:30:00",
        "latitude":-3.75,"longitude":-38.5,
        "victimName":"CONFIDENTIAL HUMAN NAME","victimAge":31,
        "victimSex":"F","cpf":"SENSITIVE","eventTypeName":"HOMICIDIO DOLOSO",
        "aisName":"AIS 01","uniqueId":"SENSITIVE UNIQUE ID"}
    data.update(changed)
    return data

def test_source_ids_are_only_cvli_and_cvp():
    assert c.SOURCES=={"CVLI":202,"CVP":204}
    with pytest.raises(ValueError):
        c.api_body(203,date(2024,9,1),date(2024,9,30))
    assert c.api_body(204,date(2024,9,1),date(2024,9,30))=={
        "sourcesId":204,"cityId":64,
        "dateFilter":{"beginDate":"2024-09-01","endDate":"2024-09-30"}}

def test_excludes_all_identity_and_unnecessary_event_type_fields():
    clean=c.minimize_event(sample(),"CVLI",date(2024,9,1),date(2024,9,30))
    body=json.dumps(clean,ensure_ascii=False)
    for private in ("CONFIDENTIAL","SENSITIVE","victimName","cpf",
                    "victimAge","victimSex","uniqueId","eventTypeName"):
        assert private not in body
    assert clean["category"]=="CVLI"
    assert clean["source_code"]==202
    assert clean["crime_date"]=="2024-09-15"

def test_source_mismatch_city_mismatch_or_date_mismatch_rejected():
    d=date(2024,9,1);e=date(2024,9,30)
    with pytest.raises(ValueError):
        c.minimize_event(sample(sourceName="CVP"),"CVLI",d,e)
    with pytest.raises(ValueError):
        c.minimize_event(sample(cityName="Recife"),"CVLI",d,e)
    with pytest.raises(ValueError):
        c.minimize_event(sample(crimeDate="2025-03-15"),"CVLI",d,e)

def test_fail_closed_if_api_changes_during_paging(tmp_path,monkeypatch):
    monkeypatch.setattr(c,"OUTPUT",tmp_path)
    class Source:
        def call(self,method,endpoint,*,params,json):
            return {"number":0,"totalElements":2,"last":True,
                "content":[sample()]}
    with pytest.raises(ValueError,match="API returned 1 of 2"):
        c.get_block(Source(),"CVLI",date(2024,9,1),date(2024,9,30))
    assert not (tmp_path/"CVLI"/"2024-09.jsonl").exists()

def test_zero_remains_unverified_not_a_true_zero(tmp_path,monkeypatch):
    monkeypatch.setattr(c,"OUTPUT",tmp_path)
    class Source:
        def call(self,method,endpoint,*,params,json):
            assert json["sourcesId"]==204
            return {"number":0,"totalElements":0,"last":True,"content":[]}
    out=c.get_block(Source(),"CVP",date(2024,9,1),date(2024,9,30))
    assert out["state"]=="zero_in_API_unverified_as_historic_absence"
    assert not (tmp_path/"CVP"/"2024-09.jsonl").exists()
    meta=json.loads((tmp_path/"CVP"/"2024-09.meta.json").read_text(encoding="utf8"))
    assert meta["official_historical_completeness_verified"] is False
    assert meta["use_absence_as_true_zero"] is False

def test_previous_data_reused_only_when_hash_and_source_match(tmp_path,monkeypatch):
    monkeypatch.setattr(c,"OUTPUT",tmp_path)
    class Source:
        def call(self,method,endpoint,*,params,json):
            return {"number":0,"totalElements":1,"last":True,
                    "content":[sample()]}
    start=date(2024,9,1);end=date(2024,9,30)
    created=c.get_block(Source(),"CVLI",start,end)
    reused=c.get_block(Source(),"CVLI",start,end)
    assert created["rows"]==reused["rows"]==1
    assert reused["state"]=="reused_hash_verified"
    assert len(list((tmp_path/"CVLI").glob("*.jsonl")))==1

def test_temporal_safety_and_month_batch_limit():
    with pytest.raises(ValueError):
        list(c.periods(date(2027,1,1),date(2027,2,1)))
    with pytest.raises(ValueError):
        list(c.periods(date(2023,1,1),date(2025,12,31)))
    assert len(list(c.periods(date(2024,1,1),date(2024,12,31))))==12
