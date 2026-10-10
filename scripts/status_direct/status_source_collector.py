"""Status -> CRTF: ONLY 2 official API source codes, CVLI=202, CVP=204.

Read-only authenticated Status API. No MySQL, no 43-type reconstruction.
One minimal JSONL per (category, calendar-month), atomic SHA256 manifest.
No names, ages, sex, documents, victim details, agents, uniqueId, tombo.
"API snapshot complete" does not mean "official history complete".
CSV/public SSPDS is a SEPARATE comparator and NEVER joined into rows.
"""
from __future__ import annotations
import argparse,calendar,hashlib,json,os,sys
from datetime import date,datetime,timedelta,timezone
from pathlib import Path
from dotenv import load_dotenv
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
load_dotenv(HERE/".env")
load_dotenv(ROOT.parent/"dados"/"_status"/".env",override=False)
sys.path.insert(0,str(HERE))
from status_api import Client,authenticate,normalized

SOURCES={"CVLI":202,"CVP":204}
OUTPUT=ROOT/"data/raw/status_direto/fontes"
CITY_ID=64
PAGE_SIZE=100
MAX_MONTHS=24
SCHEMA="CRTF_STATUS_SOURCES_202_204_MINIMIZED_V1"

def periods(first,last):
    if first>last or first.year<2023 or last.year>=2026:
        raise ValueError("Only approved 2023-2025 history, in increasing order")
    if (last.year-first.year)*12+(last.month-first.month)+1>MAX_MONTHS:
        raise ValueError("Split requests into at most 24 monthly blocks")
    start=first
    while start<=last:
        stop=min(last,date(start.year,start.month,calendar.monthrange(
                start.year,start.month)[1]))
        yield start,stop
        start=stop+timedelta(days=1)

def api_body(source_code,start,stop):
    if source_code not in SOURCES.values():raise ValueError("Unknown Status source")
    return {"sourcesId":source_code,"cityId":CITY_ID,
        "dateFilter":{"beginDate":start.isoformat(),"endDate":stop.isoformat()}}

def minimize_event(row,category,start,stop):
    if not isinstance(row,dict) or not isinstance(row.get("id"),int):
        raise ValueError("Invalid event row/id")
    if normalized(str(row.get("sourceName") or "")).strip()!=category:
        raise ValueError("Status returned source outside requested category")
    if normalized(str(row.get("cityName") or "")).strip()!="FORTALEZA":
        raise ValueError("Wrong municipality in source response")
    event_date=date.fromisoformat(str(row.get("crimeDate",""))[:10])
    if not start<=event_date<=stop:raise ValueError("Wrong date in source response")
    def coord(field,lower,upper):
        v=row.get(field)
        if v in (None,""):return None
        number=float(v)
        if not lower<=number<=upper:raise ValueError("Invalid coordinate")
        return number
    return {"source":"STATUS_API",
      "category":category,
      "source_code":SOURCES[category],
      "event_sha256":hashlib.sha256(f"STATUS:{row['id']}".encode()).hexdigest(),
      "crime_date":event_date.isoformat(),
      "crime_hour":str(row.get("crimeHour") or "")[:8] or None,
      "ais_name":row.get("aisName") or None,
      "latitude":coord("latitude",-90,90),
      "longitude":coord("longitude",-180,180),
      "consolidated":row.get("consolidated"),
      "bairro":"NOT_PROVIDED_AS_FIELD",
    }

def write_atomic(path,content):
    path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_suffix(path.suffix+".tmp")
    temp.write_text(json.dumps(content,ensure_ascii=False,indent=2),encoding="utf8")
    os.replace(temp,path)

def get_block(client,category,start,stop,*,force=False):
    code=SOURCES[category]
    prefix=OUTPUT/category/f"{start.year:04d}-{start.month:02d}"
    path=prefix.with_suffix(".jsonl")
    meta=prefix.with_suffix(".meta.json")
    if meta.exists() and path.exists() and not force:
        m=json.loads(meta.read_text(encoding="utf8"))
        if (m.get("source_code")==code and m.get("date_start")==str(start)
            and m.get("date_end")==str(stop) and
            m.get("sha256")==hashlib.sha256(path.read_bytes()).hexdigest() and
            m.get("state")=="retrieved_api_snapshot_not_officially_reconciled"):
            return {"category":category,"month":str(start)[:7],
                    "rows":m["rows"],"state":"reused_hash_verified"}
        raise ValueError("Existing source block differs: explicit --refazer required")
    # For a prior API zero, re-query; zero is NOT reusable as complete history.
    temp=path.with_suffix(".jsonl.tmp")
    temp.parent.mkdir(parents=True,exist_ok=True)
    if temp.exists():temp.unlink()
    page=0;expected=None;rows=0;seen=set();digest=hashlib.sha256()
    payload=api_body(code,start,stop)
    try:
        with temp.open("wb") as fd:
            while True:
                page_obj=client.call("POST","/event/occurrences",
                    params={"page":page,"size":PAGE_SIZE,"sort":"id,asc"},
                    json=payload)
                if not isinstance(page_obj,dict):
                    raise ValueError("Non-paginated response")
                total=page_obj.get("totalElements")
                if not isinstance(total,int) or total<0 or page_obj.get("number")!=page:
                    raise ValueError("Invalid page count/number")
                if expected is None:expected=total
                if expected!=total:raise ValueError("Source changed during paging")
                items=page_obj.get("content")
                if not isinstance(items,list) or not isinstance(page_obj.get("last"),bool):
                    raise ValueError("Invalid page content")
                if not items and not page_obj["last"]:
                    raise ValueError("Empty nonfinal page")
                for event in items:
                    ident=event.get("id") if isinstance(event,dict) else None
                    if ident in seen:raise ValueError("Duplicate source ID during paging")
                    seen.add(ident)
                    reduced=minimize_event(event,category,start,stop)
                    text=(json.dumps(reduced,ensure_ascii=False,separators=(",",":"))+"\n").encode()
                    fd.write(text);digest.update(text);rows+=1
                if page_obj["last"]:break
                page+=1
                if page>10000:raise ValueError("Exceeded safety bound")
        if rows!=expected:raise ValueError(f"API returned {rows} of {expected}")
        result={
          "schema":SCHEMA,"category":category,"source_code":code,
          "api":"https://spca.sspds.ce.gov.br/status/event/occurrences",
          "date_start":str(start),"date_end":str(stop),
          "rows":rows,"api_total_elements":expected,
          "pages":page+1,"sha256":digest.hexdigest() if rows else None,
          "retrieved_at_utc":datetime.now(timezone.utc).isoformat(),
          "api_pagination_verified":True,
          "official_historical_completeness_verified":False,
          "use_absence_as_true_zero":False,
          "no_mysql":True,"no_nature_type_enumeration":True,
          "no_personal_details_saved":True,"no_2026_2027_access":True}
        if rows:
            os.replace(temp,path)
            result["state"]="retrieved_api_snapshot_not_officially_reconciled"
        else:
            temp.unlink()
            result["state"]="zero_in_API_unverified_as_historic_absence"
        write_atomic(meta,result)
        return {"category":category,"month":str(start)[:7],
                "rows":rows,"state":result["state"]}
    except BaseException:
        if temp.exists():temp.unlink()
        raise

def run(argv=None):
    parser=argparse.ArgumentParser()
    parser.add_argument("--categoria",choices=("CVLI","CVP","AMBOS"),default="AMBOS")
    parser.add_argument("--inicio",type=date.fromisoformat,required=True)
    parser.add_argument("--fim",type=date.fromisoformat,required=True)
    parser.add_argument("--refazer",action="store_true")
    parser.add_argument("--max-blocos",type=int,default=0)
    opts=parser.parse_args(argv)
    dates=list(periods(opts.inicio,opts.fim))
    if opts.max_blocos<0:parser.error("Invalid maximum")
    choices=tuple(SOURCES) if opts.categoria=="AMBOS" else (opts.categoria,)
    conn=Client(authenticate())
    # Validate source catalog live before any historical data.
    catalog={int(o["id"]):normalized(o.get("name") or "").strip()
             for o in conn.catalog("/source")}
    for category in choices:
        if catalog.get(SOURCES[category])!=category:
            raise ValueError("Source code changed in live Status API")
    city=[x for x in conn.catalog("/city")
          if normalized(x.get("name") or "").strip()=="FORTALEZA"]
    if len(city)!=1 or int(city[0]["id"])!=CITY_ID:
        raise ValueError("City code changed in live catalog")
    results=[]
    for start,stop in dates:
        for category in choices:
            if opts.max_blocos and len(results)>=opts.max_blocos:break
            ans=get_block(conn,category,start,stop,force=opts.refazer)
            results.append(ans)
            print(json.dumps(ans,ensure_ascii=False),flush=True)
        if opts.max_blocos and len(results)>=opts.max_blocos:break
    print(json.dumps({
        "attempted_blocks":len(results),
        "completed_scope":len(results)==len(dates)*len(choices),
        "records_returned":sum(x["rows"] for x in results),
        "by_category":{
           label:sum(x["rows"] for x in results if x["category"]==label)
           for label in choices},
        "all_data_status_only":True,
        "completeness_of_original_source_not_claimed":True,
        "2027_unread":True},ensure_ascii=False))
if __name__=="__main__":run()
