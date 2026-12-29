"""SSPDS STATUS DIRECT 'TODOS OS CRIMES' extractor, read-only, NO MySQL.

CRITICAL CONTRACT: /event/occurrences BODY with dateFilter+cityId
and NO 'eventTypesId'. Empty event type arrays cause HTTP 400.
This retrieves ALL records currently visible to THIS API user, which
is not a promise of historical completeness in SIP/SIP3W.

Writes only anonymized/minimal event fields to separate local files:
data/raw/status_direto/todos_os_crimes/YYYY-MM.jsonl.
No original IDs, unique IDs, victim/agency names or address.
Atomic complete-month write, SHA256 and exact API page count, idempotent
and resume-safe. Years 2023..2025 only, no 2026/2027 blind data.
"""
from __future__ import annotations
import argparse,calendar,hashlib,hmac,json,os,sys,secrets
from datetime import date,datetime,timezone,timedelta
from pathlib import Path
from dotenv import load_dotenv

LOCAL=Path(__file__).resolve().parent
ROOT=LOCAL.parents[1]
load_dotenv(LOCAL/".env")
load_dotenv(ROOT.parent/"dados"/"_status"/".env",override=False)
sys.path.insert(0,str(LOCAL))
from status_api import Client,authenticate,normalized

OUTPUT=ROOT/"data/raw/status_direto/todos_os_crimes"
AUDIT=ROOT/"data/runtime/research/status_direto/all_crimes_direct_run.json"
KEY=ROOT/"data/runtime/research/status_direto/.event_hmac_private_key"
SCHEMA="CRTF_STATUS_ALL_CRIMES_DIRECT_YEAR_MONTH_v1"
PAGE_SIZE=100
END_YEAR=2025
MAX_MONTHS=36

def atomic_write_json(dest,data):
    dest.parent.mkdir(parents=True,exist_ok=True)
    tmp=dest.with_suffix(dest.suffix+".tmp")
    tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf8")
    os.replace(tmp,dest)

def get_private_key():
    KEY.parent.mkdir(parents=True,exist_ok=True)
    if not KEY.exists():
        secret=secrets.token_bytes(32)
        # Exclusive creation, never overwrite on resume.
        try:
            with open(KEY,"xb") as f:f.write(secret)
        except FileExistsError:
            pass
    key=KEY.read_bytes()
    if len(key)!=32:raise ValueError("Invalid private local pseudonymization key")
    return key

def pseudonym(eid,key):
    if not isinstance(eid,int):raise ValueError("Source event ID missing")
    return hmac.new(key,f"STATUS_EVENT:{eid}".encode(),hashlib.sha256).hexdigest()

def monthly_ranges(start,end):
    if (start.year<2023 or end.year>END_YEAR or start>end or
        start.day!=1 or end.day!=calendar.monthrange(end.year,end.month)[1]):
        raise ValueError("Require complete calendar months, only 2023–2025")
    total=(end.year-start.year)*12+end.month-start.month+1
    if total>MAX_MONTHS:raise ValueError("Month limit exceeded")
    for i in range(total):
        m=start.month+i
        year=start.year+(m-1)//12
        month=(m-1)%12+1
        yield date(year,month,1),date(year,month,calendar.monthrange(year,month)[1])

def safe_coord(value,lo,hi):
    if value is None or value=="":return None
    try:x=float(value)
    except (TypeError,ValueError):return None
    if not (lo<=x<=hi):return None
    return x

def anonymize(item,*,begin,end,key):
    if not isinstance(item,dict):raise ValueError("Unexpected event item")
    record_id=item.get("id")
    if not isinstance(record_id,int):raise ValueError("API ID absent")
    day=date.fromisoformat(str(item.get("crimeDate") or "")[:10])
    if not(begin<=day<=end):raise ValueError("Out-of-range incident in response")
    if normalized(str(item.get("cityName") or "")).strip()!="FORTALEZA":
        raise ValueError("City filter violated by API")
    return {
       "source":"STATUS_API_ALL_EVENT_TYPES",
       "source_record_hmac":pseudonym(record_id,key),
       "date":str(day),
       "time":str(item.get("crimeHour") or "")[:8] or None,
       "type_name":str(item.get("eventTypeName") or "") or None,
       "latitude":safe_coord(item.get("latitude"),-90,90),
       "longitude":safe_coord(item.get("longitude"),-180,180),
       "ais_text":str(item.get("aisName") or "") or None,
       "source_name":str(item.get("sourceName") or "") or None,
       "consolidated":item.get("consolidated"),
       "semantic_unit":"STATUS list item; victim versus occurrence uncertain",
    }

def assert_page(d,page,expected):
    if not isinstance(d,dict) or not isinstance(d.get("content"),list):
        raise ValueError("Unexpected STATUS response")
    if not isinstance(d.get("totalElements"),int) or d["totalElements"]<0:
        raise ValueError("No valid totalElements")
    if d.get("number")!=page or not isinstance(d.get("last"),bool):
        raise ValueError("STATUS paging contract changed")
    if expected is not None and d["totalElements"]!=expected:
        raise ValueError("STATUS count changed mid-download")
    if len(d["content"])>PAGE_SIZE:
        raise ValueError("Response overflows requested page")
    if not d["content"] and not d["last"]:
        raise ValueError("Empty intermediate API page")
    return d["totalElements"]

def download_one(client,city,begin,end,key,*,force=False):
    period=begin.strftime("%Y-%m")
    dest=OUTPUT/(period+".jsonl")
    meta=OUTPUT/(period+".meta.json")
    if dest.exists() and meta.exists() and not force:
        old=json.loads(meta.read_text(encoding="utf8"))
        got=hashlib.sha256(dest.read_bytes()).hexdigest()
        if old.get("file_sha256")==got and old.get("state")=="complete_api_snapshot" and (
            old.get("start"),old.get("end"))==(str(begin),str(end)):
            return {"period":period,"status":"reused_verified","n":old["count"]}
        raise ValueError(f"Corrupt or conflicting existing block {period}")
    OUTPUT.mkdir(parents=True,exist_ok=True)
    tmp=dest.with_suffix(".jsonl.tmp")
    if tmp.exists():tmp.unlink()
    n=0;page=0;expected=None
    names={}; missing_type=0;missing_coord=0
    seen=set()
    sha=hashlib.sha256()
    body={"cityId":int(city),"dateFilter":{
        "beginDate":str(begin),"endDate":str(end)}}
    if "eventTypesId" in body:raise AssertionError("No nature filter allowed")
    try:
        with tmp.open("wb") as f:
            while True:
                d=client.call("POST","/event/occurrences",
                       params={"page":page,"size":PAGE_SIZE,"sort":"id,asc"},
                       json=body)
                expected=assert_page(d,page,expected)
                for item in d["content"]:
                    eid=item.get("id")
                    if eid in seen:raise ValueError("Duplicate ID across pages")
                    seen.add(eid)
                    row=anonymize(item,begin=begin,end=end,key=key)
                    name=row["type_name"] or "UNKNOWN_FROM_API"
                    names[name]=names.get(name,0)+1
                    missing_type+=int(row["type_name"] is None)
                    missing_coord+=int(row["latitude"] is None or row["longitude"] is None)
                    data=(json.dumps(row,ensure_ascii=False,separators=(",",":"))+"\n").encode()
                    f.write(data);sha.update(data);n+=1
                if d["last"]:break
                page+=1
                if page>20000:raise ValueError("Unexpected excessive pages")
        if n!=expected:raise ValueError(f"Count mismatch {n}!={expected}")
        metadata={
          "schema":SCHEMA,"source":"STATUS API only, not SSPDS annual XLSX",
          "start":str(begin),"end":str(end),"period":period,"city_id":int(city),
          "request_type_filter":"OMITTED_INTENTIONALLY_FOR_ALL_TYPES",
          "endpoint":"/status/event/occurrences",
          "count":n,"totalElements":expected,"pages":page+1,
          "file_sha256":sha.hexdigest(),
          "missing_type_name":missing_type,
          "missing_coordinates":missing_coord,
          "current_api_type_name_counts":names,
          "downloaded_at_utc":datetime.now(timezone.utc).isoformat(),
          "not_mysql":True,"not_official_historical_completeness_proof":True,
          "event_ids_pseudonymized_hmac_private_local_key":True,
          "2027_holdout_unread":True,
          "state":"complete_api_snapshot" if n else "zero_api_snapshot_historically_unverified"
        }
        os.replace(tmp,dest)
        atomic_write_json(meta,metadata)
        return {"period":period,"status":metadata["state"],"n":n,
                "type_label_missing":missing_type,"coordinate_missing":missing_coord}
    except Exception:
        if tmp.exists():tmp.unlink()
        raise

def run(argv=None):
    pa=argparse.ArgumentParser()
    pa.add_argument("--inicio",type=date.fromisoformat,required=True)
    pa.add_argument("--fim",type=date.fromisoformat,required=True)
    pa.add_argument("--max-meses",type=int,default=0,
                    help="Optional cap on months completed in this invocation")
    pa.add_argument("--reprocessar",action="store_true")
    a=pa.parse_args(argv)
    periods=list(monthly_ranges(a.inicio,a.fim))
    if a.max_meses<0:pa.error("Invalid max-meses")
    client=Client(authenticate())
    cities=client.catalog("/city")
    city=[int(x["id"]) for x in cities if normalized(str(x.get("name",""))).strip()=="FORTALEZA"]
    if len(city)!=1:raise ValueError("Ambiguous Fortaleza ID")
    secret=get_private_key()
    results=[]
    for begin,end in periods:
        if a.max_meses and len(results)>=a.max_meses:break
        status=download_one(client,city[0],begin,end,secret,force=a.reprocessar)
        results.append(status)
        print(json.dumps(status,ensure_ascii=False),flush=True)
    report={
        "schema":"CRTF_STATUS_ALL_CRIMES_DIRECT_EXECUTION_v1",
        "requested_begin":str(a.inicio),"requested_end":str(a.fim),
        "api_city_id":city[0],
        "source":"STATUS_API_NOT_MYSQL_OR_XLSX",
        "all_types_filter":"NO_eventTypesId",
        "completed_months_this_invocation":len(results),
        "requested_months":len(periods),
        "scope_fully_attempted":len(results)==len(periods),
        "results":results,
        "zero_api_snapshot_not_certified_as_real_zero":True,
        "all_years_only_2023_to_2025":True,
        "2027_holdout_not_accessed":True
    }
    atomic_write_json(AUDIT,report)
    print(json.dumps({"total_rows_collected_or_reused":sum(x["n"] for x in results),
          "months_checked":len(results),"months_requested":len(periods),
          "complete_requested_scope":report["scope_fully_attempted"],
          "unknown_type_rows":sum(x.get("type_label_missing",0) for x in results),
          "metadata_path":str(AUDIT.relative_to(ROOT))},ensure_ascii=False),
          flush=True)
    return report
if __name__=="__main__":run()
