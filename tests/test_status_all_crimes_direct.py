"""STATUS 'ALL CRIMES' no-type API archive — deterministic synthetic tests."""
from __future__ import annotations
from datetime import date
import hashlib,json
from pathlib import Path
import pytest
from scripts.status_direct import collect_all_crimes as c


class Client:
    def __init__(self,pages):
        self.pages=pages
        self.calls=[]
    def call(self,method,path,**kw):
        self.calls.append((method,path,kw))
        return self.pages[kw["params"]["page"]]

def item(id=3,**extra):
    raw={"id":id,"crimeDate":"2024-03-12","crimeHour":"12:21:00",
       "cityName":"Fortaleza","eventTypeName":"CRIME TESTE",
       "latitude":-3.752,"longitude":-38.535,
       "uniqueId":"SECRET_USER_ID","victimName":"SENSITIVE_NAME",
       "address":"SENSITIVE_ADDRESS","sourceName":"SIP",
       "aisName":None,"consolidated":True}
    return raw|extra

def page(number,content,total,last):
    return {"number":number,"content":content,
            "totalElements":total,"last":last}


def test_no_type_filter_is_only_all_crimes_query(tmp_path,monkeypatch):
    monkeypatch.setattr(c,"OUTPUT",tmp_path)
    client=Client([page(0,[item(5)],2,False),
                   page(1,[item(9,eventTypeName=None)],2,True)])
    res=c.download_one(client,64,date(2024,3,1),date(2024,3,31),
                       b"x"*32)
    assert res["n"]==2
    assert res["type_label_missing"]==1
    assert len(client.calls)==2
    for method,path,kwargs in client.calls:
        assert method=="POST"
        assert path=="/event/occurrences"
        assert "eventTypesId" not in kwargs["json"]
        assert kwargs["json"]["cityId"]==64
    content=(tmp_path/"2024-03.jsonl").read_text(encoding="utf8")
    for forbidden in ("SENSITIVE_NAME","SENSITIVE_ADDRESS",
                      "SECRET_USER_ID","\"id\":5","\"id\":9"):
        assert forbidden not in content
    safe=[json.loads(line) for line in content.splitlines()]
    assert all(len(z["source_record_hmac"])==64 for z in safe)
    meta=json.loads((tmp_path/"2024-03.meta.json").read_text(encoding="utf8"))
    assert meta["file_sha256"]==hashlib.sha256(
        (tmp_path/"2024-03.jsonl").read_bytes()).hexdigest()
    assert meta["request_type_filter"]=="OMITTED_INTENTIONALLY_FOR_ALL_TYPES"
    assert meta["state"]=="complete_api_snapshot"
    second=c.download_one(client,64,date(2024,3,1),date(2024,3,31),
                          b"x"*32)
    assert second["status"]=="reused_verified"
    assert len(client.calls)==2


def test_zero_response_does_not_certify_crime_free_month(tmp_path,monkeypatch):
    monkeypatch.setattr(c,"OUTPUT",tmp_path)
    one=Client([page(0,[],0,True)])
    z=c.download_one(one,64,date(2024,2,1),date(2024,2,29),b"g"*32)
    meta=json.loads((tmp_path/"2024-02.meta.json").read_text(encoding="utf8"))
    assert z["n"]==0
    assert meta["state"]=="zero_api_snapshot_historically_unverified"
    assert meta["not_official_historical_completeness_proof"]


@pytest.mark.parametrize("error",[
    [page(0,[item(2)],2,False),page(1,[item(3)],4,True)],
    [page(0,[item(2)],2,False),page(1,[item(2)],2,True)],
    [page(0,[item(2,cityName="Caucaia")],1,True)],
    [page(0,[item(2,crimeDate="2025-03-02")],1,True)],
])
def test_bad_page_or_cross_city_event_fails_closed(tmp_path,monkeypatch,error):
    monkeypatch.setattr(c,"OUTPUT",tmp_path)
    with pytest.raises(ValueError):
        c.download_one(Client(error),64,date(2024,3,1),
                       date(2024,3,31),b"q"*32)
    assert not (tmp_path/"2024-03.jsonl").exists()


def test_month_scope_lacquer_2027():
    assert len(list(c.monthly_ranges(date(2023,1,1),date(2025,12,31))))==36
    with pytest.raises(ValueError):
        list(c.monthly_ranges(date(2026,1,1),date(2026,1,31)))
    with pytest.raises(ValueError):
        list(c.monthly_ranges(date(2027,1,1),date(2027,6,30)))
    with pytest.raises(ValueError):
        list(c.monthly_ranges(date(2025,1,2),date(2025,1,31)))


def test_pseudonym_key_does_not_export_sequential_original_id():
    secret=b"z"*32
    assert c.pseudonym(100,secret)!=c.pseudonym(101,secret)
    assert c.pseudonym(100,secret)!=c.pseudonym(100,b"a"*32)
    assert c.pseudonym(100,secret)==c.pseudonym(100,secret)
