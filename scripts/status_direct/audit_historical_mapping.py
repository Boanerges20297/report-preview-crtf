"""Audit *current* SSPDS Status catalog IDs/scenarios and 2024 historic coverage.

Authenticated read-only catalog, count=only queries, no names, event rows,
credentials, token, MySQL or detail endpoint. No inference of zero crimes.
"""
from __future__ import annotations
from pathlib import Path
from datetime import datetime, timezone
from collections import defaultdict
import json,sys
from dotenv import load_dotenv

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
load_dotenv(HERE/".env")
load_dotenv(ROOT.parent/"dados"/"_status"/".env",override=False)
sys.path.insert(0,str(HERE))
from status_api import Client,authenticate,normalized

def fetch_scenarios(client,environment):
    items=[];page=0
    while True:
        p=client.call("GET","/scenario",params={
            "environment":int(environment),"page":page,"size":100})
        if not isinstance(p,dict) or not isinstance(p.get("content"),list):
            raise ValueError("Unexpected scenario catalog")
        items.extend(p["content"])
        if p.get("last"):return items
        page+=1
        if page>30:raise ValueError("Infinite catalog paging")

def event_count(client,tid,begin,end,city=None):
    body={"eventTypesId":int(tid),
      "dateFilter":{"beginDate":begin,"endDate":end}}
    if city is not None:body["cityId"]=int(city)
    d=client.call("POST","/event/occurrences",
       params={"page":0,"size":1,"sort":"id,asc"},json=body)
    if not isinstance(d,dict) or not isinstance(d.get("totalElements"),int):
        raise ValueError("Unexpected count response")
    return int(d["totalElements"])

def run():
    client=Client(authenticate())
    envs=client.catalog("/environment")
    cities=client.catalog("/city")
    fort=[x for x in cities if normalized(x.get("name"))=="FORTALEZA"]
    if len(fort)!=1:raise ValueError("Ambiguous Fortaleza ID")
    city=int(fort[0]["id"])
    types=client.catalog("/event/type")
    idname={int(t["id"]):str(t.get("name","")) for t in types}
    words=("MARIA DA PENHA","VIOLENCIA DOMESTICA","VIOLENCIA CONTRA A MULHER",
           "LES\u00c3O CORPORAL","LESAO CORPORAL","AMEACA","MEDIDA PROTETIVA",
           "FEMINICIDIO","AGRESSAO","VIOLENCIA FISICA","MULHER")
    chosen={id_:name for id_,name in idname.items()
       if any(w in normalized(name) for w in words)}
    regions=("FORTALEZA","CAPITAL LESTE","CAPITAL OESTE")
    scenario=[]
    for e in envs:
        if normalized(e.get("name","")) not in regions:continue
        for s in fetch_scenarios(client,e["id"]):
            name=str(s.get("name",""))
            if any(w in normalized(name) for w in words):
                detailed=client.call("GET","/scenario/"+str(s["id"]))
                raw=detailed.get("eventTypes") or []
                tids=sorted(int(a["id"] if isinstance(a,dict) else a) for a in raw)
                scenario.append({
                    "environment":e.get("name"),"id":s["id"],
                    "scenario_name":name,
                    "source_ids":detailed.get("sources"),
                    "event_types":[{"id":z,"name":idname.get(z,"UNKNOWN_CATALOG")}
                                  for z in tids],
                })
                for z in tids:
                    if z in idname:chosen[z]=idname[z]
    # Maximum a few dozen; test 2024-09 + 2025-03 and zero city filter
    # to detect historical city ID mismatch or data source onset.
    checks=[]
    if len(chosen)>90:raise ValueError("Too many candidate types; revise scope")
    for tid,name in sorted(chosen.items()):
        a=event_count(client,tid,"2024-09-01","2024-09-30",city)
        b=event_count(client,tid,"2025-03-01","2025-03-31",city)
        checks.append({"id":tid,"name":name,
                       "sep_2024_fortaleza":a,"mar_2025_fortaleza":b})
    # Nationwide control only for existing 2025-positive 2024-zero IDs;
    # distinguish city filter from total blank.
    for r in checks:
        if r["sep_2024_fortaleza"]==0 and r["mar_2025_fortaleza"]>0:
            r["sep_2024_all_cities"]=event_count(
                client,r["id"],"2024-09-01","2024-09-30")
    report={
      "schema":"CRTF_STATUS_V2_HISTORICAL_FAMILY_MAPPING_AUDIT",
      "queried_at_utc":datetime.now(timezone.utc).isoformat(),
      "api":"https://spca.sspds.ce.gov.br/status",
      "city_id":city,"types_in_catalog":len(types),
      "candidate_count":len(chosen),
      "environments_reviewed":[x["environment"] for x in scenario],
      "scenarios":scenario,"candidate_counts":checks,
      "read_only_no_mysql":True,"no_personal_data_exported":True,
      "2027_holdout_unread":True,
      "warning":"Historical zeros from Status are NOT proof of zero incidence; independent SIP/SIP3W monthly SSPDS sources are separate.",
    }
    out=ROOT/"data/runtime/research/status_direto/historical_type_mapping_audit.json"
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf8")
    print(json.dumps({
        "catalog_count":len(types),"candidate_types":len(chosen),
        "scenario_names":[{"env":v["environment"],"name":v["scenario_name"],
                          "type_count":len(v["event_types"]),
                          "source_ids":v["source_ids"]} for v in scenario],
        "nonzero_2024":[v for v in checks if v["sep_2024_fortaleza"]>0],
        "nonzero_2025":[v for v in checks if v["mar_2025_fortaleza"]>0],
        "nationwide_old_source_detected":[v for v in checks
              if v.get("sep_2024_all_cities",0)>0],
        "local_audit":str(out.relative_to(ROOT)),
    },ensure_ascii=False))
if __name__=="__main__":run()
