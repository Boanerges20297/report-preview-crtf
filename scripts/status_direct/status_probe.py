"""Read-only SSPDS Status API probe, WITHOUT MySQL or PII exports.

Uses credentials only in memory via pre-existing local .env in
dados/_status; does NOT copy the file or print tokens and passwords.
Checks Maria da Penha 2024 API availability at two months.
"""
from __future__ import annotations
from pathlib import Path
from hashlib import sha256
import json,os,sys
from dotenv import load_dotenv

ROOT=Path(__file__).resolve().parents[2]
ORIGINAL_ENV=ROOT.parent/"dados"/"_status"/".env"
# fallback to an independent local environment if user moves project
LOCAL_ENV=Path(__file__).resolve().parent/".env"
load_dotenv(LOCAL_ENV)
if ORIGINAL_ENV.exists():
    load_dotenv(ORIGINAL_ENV,override=False)
sys.path.insert(0,str(Path(__file__).resolve().parent))
from status_api import Client,authenticate,normalized,discover_crimes,build_occurrence_body

OUT=ROOT/"data/runtime/research/status_direto/status_probe_2024.json"
def run():
    client=Client(authenticate())
    cities=client.catalog("/city")
    matches=[c for c in cities if normalized(str(c.get("name",""))).strip()=="FORTALEZA"]
    if len(matches)!=1:raise ValueError("City not unique")
    city=int(matches[0]["id"])
    all_types=client.catalog("/event/type")
    types,cvli,cvp,defs=discover_crimes(client,all_types)
    maria=[d for d in defs if "MARIA DA PENHA" in normalized(d["name"])]
    maria_ids=sorted({int(t) for d in maria for t in d["eventTypes"]})
    # Direct API event types sometimes exist outside scenario.
    by_name=[int(t["id"]) for t in all_types
             if "MARIA DA PENHA" in normalized(str(t.get("name","")))]
    union=sorted(set(maria_ids)|set(by_name))
    rows=[]
    for type_id in union:
        for start,end in (("2024-03-01","2024-03-31"),("2024-09-01","2024-09-30"),
                          ("2025-03-01","2025-03-31")):
            body=build_occurrence_body(start,end,type_id,city)
            data=client.call("POST","/event/occurrences",
                params={"page":0,"size":1,"sort":"id,asc"},json=body)
            if not isinstance(data,dict) or not isinstance(data.get("totalElements"),int):
                raise ValueError("API returned unknown count form")
            # DO NOT persist sample incident content, only field names.
            listing=data.get("content",[])
            item=listing[0] if listing else {}
            rows.append({"event_type_id":type_id,"period":start[:7],
                         "total_events_reported":data["totalElements"],
                         "listing_field_names":sorted(item.keys())})
    report={
        "schema":"CRTF_STATUS_DIRECT_NO_DB_PROBE_V1",
        "api_origin":"https://spca.sspds.ce.gov.br/status",
        "municipio":"Fortaleza",
        "municipio_id":city,
        "scenario_maria_de_penha_names":[d["name"] for d in maria],
        "type_ids_from_scenarios":maria_ids,
        "type_ids_with_label_maria_da_penha":by_name,
        "queried_type_ids":union,
        "rows":rows,
        "no_personal_data_saved":True,
        "no_mysql_used":True,
        "env_copied":False,
        "2027_holdout_unread":True,
    }
    OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    print(json.dumps({
        "maria_scenarios":report["scenario_maria_de_penha_names"],
        "type_count":len(union),
        "2024_march":sum(x["total_events_reported"] for x in rows if x["period"]=="2024-03"),
        "2024_sept":sum(x["total_events_reported"] for x in rows if x["period"]=="2024-09"),
        "2025_march":sum(x["total_events_reported"] for x in rows if x["period"]=="2025-03"),
        "listing_fields":rows[0]["listing_field_names"] if rows else [],
        "probe_saved":str(OUT.relative_to(ROOT)),
    },ensure_ascii=False))
if __name__=="__main__":run()
