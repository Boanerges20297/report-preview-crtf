"""Direct SSPDS Status -> isolated on-disk research files, NO MySQL.

Uses cloned Status API connector and preexisting credentials from the
local _status .env, never copies/prints secrets. ONLY Fortaleza, dates
explicit, discovered type IDs. One file per calendar month and event
type, atomic replace and SHA256 manifest. No names/age/sex/victim fields.
No Status rows are merged with SSPDS public aggregate spreadsheets.

Caveat: API might not expose older types (Maria da Penha 2024).
ZERO from API => observed_zero_unverified, never a genuine zero crime.
Snapshot pagination can change; detect/count and fail closed.
"""
from __future__ import annotations
import argparse,calendar,hashlib,json,os,sys,time
from datetime import date,datetime,timezone,timedelta
from pathlib import Path
from urllib.parse import urlparse
from dotenv import load_dotenv

ROOT=Path(__file__).resolve().parents[2]
LOCAL=Path(__file__).resolve().parent
load_dotenv(LOCAL/".env")
# Reuse existing credentials ON THE SAME LOCAL COMPUTER only.
# Never copy these bytes to CRTF.
load_dotenv(ROOT.parent/"dados"/"_status"/".env",override=False)
sys.path.insert(0,str(LOCAL))
from status_api import Client,authenticate,normalized,discover_crimes,build_occurrence_body

RAW=ROOT/"data/raw/status_direto"
CATALOG=ROOT/"data/runtime/research/status_direto/catalog_current.json"
CATEGORIES={
    "maria-da-penha":("MARIA DA PENHA",),
    "cvp":("CVP",),
    "cvli":("CVLI",),
    "furto":("FURTO",),
    "crime-geral":("MARIA DA PENHA","CVP","CVLI","FURTO","TRAFICO",
                    "LES\u00c3O CORPORAL","DISPARO DE ARMA"),
}
SCHEMA="crtf-status-direct-data-minimization-v1"
MONTH_LIMIT=24
PAGE_SIZE=100

def atomic_json(path,object):
    path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_suffix(path.suffix+".tmp")
    temp.write_text(json.dumps(object,ensure_ascii=False,indent=2),encoding="utf8")
    os.replace(temp,path)

def ranges(start,end):
    if start>end:raise ValueError("Start later than end")
    if (end.year-start.year)*12+end.month-start.month>MONTH_LIMIT:
        raise ValueError("More than 24 months: collect in reviewed batches")
    cursor=start
    while cursor<=end:
        last=date(cursor.year,cursor.month,calendar.monthrange(cursor.year,cursor.month)[1])
        finish=min(end,last)
        yield cursor,finish
        cursor=finish+timedelta(days=1)

def validate_api_snapshot(page,data,expected):
    if not isinstance(data,dict) or not isinstance(data.get("content"),list):
        raise ValueError("API page not a paginated JSON object")
    if not isinstance(data.get("totalElements"),int) or data["totalElements"]<0:
        raise ValueError("API totalElements absent/invalid")
    if data.get("number")!=page:
        raise ValueError("API response page number diverges")
    if expected is not None and data["totalElements"]!=expected:
        raise ValueError("Source changed while traversing pages: block remains uncommitted")
    if not isinstance(data.get("last"),bool):
        raise ValueError("API lacks explicit last page")
    return data["totalElements"]

def minimal_event(item,*,type_id,begin,end,city_name="FORTALEZA"):
    if not isinstance(item,dict) or not isinstance(item.get("id"),int):
        raise ValueError("Event id missing or changed")
    date_string=str(item.get("crimeDate") or "")[:10]
    event_date=date.fromisoformat(date_string)
    if event_date<begin or event_date>end:
        raise ValueError("Status date filtering not respected")
    if normalized(str(item.get("cityName",""))).strip()!=normalized(city_name):
        raise ValueError("Status city filtering not respected")
    def coordinate(field,lo,hi):
        value=item.get(field)
        if value is None or value=="":return None
        try:n=float(value)
        except (ValueError,TypeError):raise ValueError(f"Invalid {field}")
        if not (lo<=n<=hi):
            raise ValueError(f"Out-of-range {field}")
        return n
    # Stable source ID is useful for duplicate checks, but never stored
    # in raw form and never mixed across independent sources.
    event_fingerprint=hashlib.sha256(
        f"status|{item['id']}".encode("utf8")).hexdigest()
    return {
      "source":"STATUS_API",
      "source_event_sha256":event_fingerprint,
      "event_type_id":int(type_id),
      "event_type_name":str(item.get("eventTypeName") or ""),
      "event_date":date_string,
      "event_hour":str(item.get("crimeHour") or "")[:8] or None,
      "city":"Fortaleza",
      "ais_name":str(item.get("aisName") or "") or None,
      "source_name":str(item.get("sourceName") or "") or None,
      "latitude":coordinate("latitude",-90,90),
      "longitude":coordinate("longitude",-180,180),
      "consolidated":item.get("consolidated"),
      "bairro":"NOT_PRESENT_IN_OCCURRENCES_LISTING",
      "data_unit":"API event listing row, victim/event semantics not independently certified",
    }

def discover(client,group):
    cities=client.catalog("/city")
    matches=[c for c in cities if normalized(str(c.get("name",""))).strip()=="FORTALEZA"]
    if len(matches)!=1:raise ValueError("Fortaleza absent or ambiguous")
    city_id=int(matches[0]["id"])
    types=client.catalog("/event/type")
    ids,cvli,cvp,definitions=discover_crimes(client,types)
    accepted=tuple(normalized(x) for x in CATEGORIES[group])
    wanted={int(v) for d in definitions
             if any(term in normalized(str(d["name"])) for term in accepted)
             for v in d["eventTypes"]}
    # Important: some standalone 'Maria da Penha' types are NOT in
    # every scenario. Include explicit matching catalog names.
    direct={int(x["id"]) for x in types
        if any(term in normalized(str(x.get("name",""))) for term in accepted)}
    candidates=wanted|direct
    named={int(x["id"]):str(x.get("name","")) for x in types}
    if not candidates or not candidates<=set(named):
        raise ValueError("No auditable type ids found in Status catalog")
    summary={
       "api_base":"https://spca.sspds.ce.gov.br/status",
       "city":"Fortaleza","city_id":city_id,
       "group":group,
       "selected_types":[{"id":v,"name":named[v]} for v in sorted(candidates)],
       "selection_rule":"scenario or exact nature label family, discovered live, no fixed scenario ID",
       "event_type_count":len(candidates),
       "no_mysql_connection":True,
       "sensitive_token_stored":False,
    }
    atomic_json(CATALOG,summary)
    return city_id,summary

def collect_one(client,*,city_id,type_id,type_name,begin,end,force=False):
    destination=RAW/f"{begin.year:04d}-{begin.month:02d}"/f"tipo_{type_id}.jsonl"
    metadata=destination.with_suffix(".meta.json")
    if metadata.exists() and destination.exists() and not force:
        meta=json.loads(metadata.read_text(encoding="utf8"))
        digest=hashlib.sha256(destination.read_bytes()).hexdigest()
        if (meta.get("state")=="complete_nonzero" and
            meta.get("file_sha256")==digest and
            meta.get("date_start")==str(begin) and
            meta.get("date_end")==str(end) and
            meta.get("type_id")==type_id):
            return {"type_id":type_id,"start":str(begin),
                    "count":meta["observed_count"],"status":"reused_integrity_checked"}
        raise ValueError("Existing data conflicts with current requested period; use --reprocessar")
    path_tmp=destination.with_suffix(".jsonl.tmp")
    destination.parent.mkdir(parents=True,exist_ok=True)
    if path_tmp.exists():path_tmp.unlink()
    body=build_occurrence_body(begin,end,type_id,city_id)
    expected=None
    page=0;found=0;seen=set()
    h=hashlib.sha256()
    try:
        with path_tmp.open("wb") as fp:
            while True:
                payload=client.call("POST","/event/occurrences",
                         params={"page":page,"size":PAGE_SIZE,"sort":"id,asc"},json=body)
                expected=validate_api_snapshot(page,payload,expected)
                records=payload["content"]
                if not records and not payload["last"]:
                    raise ValueError("Empty middle page")
                for item in records:
                    key=item.get("id")
                    if key in seen:raise ValueError("Duplicate event across pages")
                    seen.add(key)
                    safe=minimal_event(item,type_id=type_id,begin=begin,end=end)
                    b=(json.dumps(safe,ensure_ascii=False,separators=(",",":"))+"\n").encode("utf8")
                    fp.write(b);h.update(b);found+=1
                if payload["last"]:break
                page+=1
        if found!=expected:raise ValueError(f"Total mismatch {found}!={expected}")
        manifest={
          "schema":SCHEMA,"source":"STATUS_API_NOT_PUBLIC_SSPDS_XLSX",
          "api_endpoint":"/status/event/occurrences",
          "city_id":city_id,"type_id":type_id,"type_name_current_catalog":type_name,
          "date_start":str(begin),"date_end":str(end),
          "total_reported_api":expected,"observed_count":found,
          "retrieved_at_utc":datetime.now(timezone.utc).isoformat(),
          "file_sha256":h.hexdigest(),
          "pages":page+1,
          "sensitive_fields_excluded":True,
          "snapshot_changes_detected":False,
          "api_pagination_complete":True,
          "historical_source_coverage_certified":False,
          "official_reporting_denominator_reconciled":False,
          "do_not_interpret_missing_as_zero":True,
          "not_from_mysql":True,
          "publication_family":"Status API; cannot be silently joined to SSPDS XLSX",
          "2027_holdout_not_accessed":True
        }
        if found==0:
            # A zero response cannot close a historical 2024 month
            # when independent source documents show real events.
            path_tmp.unlink()
            manifest["state"]="zero_from_api_not_real_zero"
            manifest["requires_historical_type_or_source_review"]=True
            atomic_json(metadata,manifest)
            return {"type_id":type_id,"start":str(begin),"count":0,
                    "status":manifest["state"]}
        os.replace(path_tmp,destination)
        manifest["state"]="complete_nonzero"
        atomic_json(metadata,manifest)
        return {"type_id":type_id,"start":str(begin),"count":found,
                "status":"complete_nonzero"}
    except Exception:
        if path_tmp.exists():path_tmp.unlink()
        # Existing complete files and metadata remain unchanged.
        raise

def run(argv=None):
    parser=argparse.ArgumentParser(description="STATUS API -> local research files; zero MySQL")
    parser.add_argument("--inicio",type=date.fromisoformat,required=True)
    parser.add_argument("--fim",type=date.fromisoformat,required=True)
    parser.add_argument("--familia",choices=tuple(CATEGORIES),default="maria-da-penha")
    parser.add_argument("--tipo-id",type=int,help="Collect one discovered ID only, for source probe")
    parser.add_argument("--max-blocos",type=int,default=0,help="Limit attempted (month,type) blocks in this run; 0 means all")
    parser.add_argument("--reprocessar",action="store_true")
    args=parser.parse_args(argv)
    if args.inicio.year>=2026 or args.fim.year>=2026:
        parser.error("Research backfill explicitly limited to 2023-2025. Do not touch 2026/2027.")
    if args.inicio.year<2023:parser.error("Date before approved research scope")
    if args.max_blocos<0:parser.error("Invalid max-blocks")
    client=Client(authenticate())
    city,discovery=discover(client,args.familia)
    types={int(row["id"]):row["name"] for row in discovery["selected_types"]}
    if args.tipo_id is not None:
        if args.tipo_id not in types:
            parser.error("Type ID not present in discovered family; fail closed")
        types={args.tipo_id:types[args.tipo_id]}
    progress=[]
    for begin,end in ranges(args.inicio,args.fim):
        for tid,name in sorted(types.items()):
            if args.max_blocos and len(progress)>=args.max_blocos:
                break
            item=collect_one(client,city_id=city,type_id=tid,type_name=name,
                begin=begin,end=end,force=args.reprocessar)
            progress.append(item)
            print(json.dumps(item,ensure_ascii=False),flush=True)
        if args.max_blocos and len(progress)>=args.max_blocos:break
    manifest={
        "schema":"CRTF_STATUS_API_DIRECT_RUN_V1",
        "source":"STATUS_API_ONLY",
        "not_public_spreadsheet":True,
        "mysql_used":False,
        "family":args.familia,
        "city_id":city,
        "requested_begin":str(args.inicio),
        "requested_end":str(args.fim),
        "selected_type_ids":sorted(types),
        "downloaded_blocks":progress,
        "all_requested_blocks_attempted":len(progress)==len(types)*len(list(ranges(args.inicio,args.fim))),
        "api_zero_months_are_unverified":True,
        "nonzero_api_page_complete_does_not_mean_historical_completeness":True,
        "no_db_or_sspds_xlsx_join":True,
        "2027_holdout_unread":True,
    }
    audit=ROOT/"data/runtime/research/status_direto"/"last_direct_download.json"
    atomic_json(audit,manifest)
    print(json.dumps({"completed_nonzero_blocks":sum(v["status"]=="complete_nonzero" for v in progress),
                      "zero_unverified":sum(v["status"]=="zero_from_api_not_real_zero" for v in progress),
                      "attempted_blocks":len(progress),
                      "complete_requested_scope":manifest["all_requested_blocks_attempted"],
                      "audit":str(audit.relative_to(ROOT)),
                      "output_root":str(RAW.relative_to(ROOT))},
                     ensure_ascii=False),flush=True)
    return manifest

if __name__=="__main__":
    run()
