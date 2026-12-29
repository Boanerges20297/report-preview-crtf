"""SSPDS Status direct API: compare CVP scenario-event totals for Fortaleza 2024/2025.

Read-only count queries, no individual records, no database, no victim data.
Tests regional scenario catalog vs archived SSPDS citywide CVP counts.
"""
from __future__ import annotations
from pathlib import Path
import json,sys
from datetime import datetime,timezone
from dotenv import load_dotenv
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
load_dotenv(HERE/".env")
load_dotenv(ROOT.parent/"dados"/"_status"/".env",override=False)
sys.path.insert(0,str(HERE))
from status_api import Client,authenticate,normalized
sys.path.insert(0,str(ROOT))
from scripts.r616_belem_crime_type_gate import official_monthly_cvp

def fetch_scenes(cl,env):
    p=0;found=[]
    while True:
        z=cl.call("GET","/scenario",params={"environment":env,"page":p,"size":100})
        if not isinstance(z,dict) or not isinstance(z.get("content"),list):
            raise ValueError("Catalog invalid")
        found+=z["content"]
        if z.get("last"):break
        p+=1
        if p>30:raise ValueError("Scenarios infinite pages")
    return found

def run():
    c=Client(authenticate())
    cats=c.catalog("/environment")
    t=c.catalog("/event/type")
    names={int(x["id"]):str(x.get("name") or "") for x in t}
    chosen={}
    all_scenes=[]
    for envname in ("Fortaleza","Capital Leste","Capital Oeste"):
        eligible=[env for env in cats if normalized(env.get("name","")).strip()==normalized(envname).strip()]
        if len(eligible)!=1:raise ValueError(f"Env {envname} not unique")
        for s in fetch_scenes(c,eligible[0]["id"]):
            if normalized(s.get("name","")).strip()==normalized(envname+" - CVP").strip():
                detail=c.call("GET","/scenario/"+str(s["id"]))
                ids=sorted({int(v["id"] if isinstance(v,dict) else v)
                            for v in detail.get("eventTypes",[])})
                all_scenes.append({"env":envname,"scenario_id":s["id"],
                      "source_ids":detail.get("sources"),
                      "number_types":len(ids),
                      "not_in_global_type_catalog":sorted(set(ids)-set(names))})
                for ti in ids:
                    if ti in names:chosen[ti]=names[ti]
    if not chosen:raise ValueError("No current CVP scenario types")
    official=official_monthly_cvp()
    city=64 # cross-checked in prior authorized Status city catalog audit
    months={"2024-09":("2024-09-01","2024-09-30"),
            "2025-03":("2025-03-01","2025-03-31")}
    result=[]
    for month,(begin,end) in months.items():
        totals=[]
        for tid,name in sorted(chosen.items()):
            body={"eventTypesId":tid,"cityId":city,
                "dateFilter":{"beginDate":begin,"endDate":end}}
            r=c.call("POST","/event/occurrences",
               params={"page":0,"size":1,"sort":"id,asc"},json=body)
            if not isinstance(r,dict) or not isinstance(r.get("totalElements"),int):
                raise ValueError("Count response invalid")
            n=int(r["totalElements"])
            totals.append({"id":tid,"type":name,"events":n})
        n=sum(z["events"] for z in totals)
        result.append({
          "month":month,
          "official_SSPDS_citywide_CVP":int(official[month]),
          "status_scenario_type_row_sum":n,
          "observed_ratio_to_official":round(n/official[month],4),
          "positive_type_count":sum(v["events"]>0 for v in totals),
          "scenarios_type_count":len(chosen),
          "top_types":sorted(totals,key=lambda z:z["events"],reverse=True)[:9],
          "zero_types":sum(v["events"]==0 for v in totals),
          "note":"Sum across event types, not deduplicated unique incidents. Not proven same CVP legal definition.",
        })
        print(json.dumps({"month":month,"official":official[month],
               "status_row_sum":n,"types":len(chosen),
               "positive":sum(v["events"]>0 for v in totals),
               "ratio":round(n/official[month],4)},ensure_ascii=False),flush=True)
    sources={}
    try:
        r=c.catalog("/source")
        for x in r:
            if str(x.get("id")) in ("203","202"):
                sources[str(x["id"])]={"name":x.get("name"),
                  "catalog_keys":sorted(x)}
    except Exception as e:
        sources={"catalog_error":type(e).__name__}
    report={
      "schema":"CRTF_R616_STATUS_DIRECT_CVP_HISTORICAL_AUDIT_V1",
      "api":"https://spca.sspds.ce.gov.br/status",
      "queried_at":datetime.now(timezone.utc).isoformat(),
      "source_scenarios":all_scenes,"source_catalog":sources,
      "monthly_checks":result,
      "no_mysql":True,"no_event_records_saved":True,
      "coverage_cannot_be_inferred_by_presence":True,
      "2027_holdout_unread":True}
    out=ROOT/"data/runtime/research/status_direto/historical_cvp_counts.json"
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf8")
    print(json.dumps({"results":result,"sources":sources,
       "output":str(out.relative_to(ROOT))},ensure_ascii=False),flush=True)
if __name__=="__main__":run()
