"""Historical Status Maria da Penha cross-endpoint verification, counts only.

This never prints or saves records, locations, identities or tokens.
"""
from __future__ import annotations
from pathlib import Path
from datetime import datetime,timezone
import json,sys
from dotenv import load_dotenv
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
load_dotenv(HERE/".env");load_dotenv(ROOT.parent/"dados"/"_status"/".env",override=False)
sys.path.insert(0,str(HERE))
from status_api import Client,authenticate

AUDIT=ROOT/"data/runtime/research/status_direto/historical_type_mapping_audit.json"
RESULT=ROOT/"data/runtime/research/status_direto/historical_endpoint_crosscheck.json"

def run():
    doc=json.loads(AUDIT.read_text(encoding="utf8"))
    cl=Client(authenticate())
    rows=[]
    scenes=[s for s in doc["scenarios"] if s["environment"].lower()=="fortaleza" and "maria da penha" in s["scenario_name"].lower()]
    if len(scenes)!=2:raise ValueError(f"Unexpected Maria scene count {len(scenes)}")
    for scene in scenes:
        for year in (2024,2025):
            query={"scenario":int(scene["id"]),
              "dateFilter":{"beginDate":f"{year}-03-01","endDate":f"{year}-03-31"},
              "timeFilter":{"beginTime":"00:00:00","endTime":"23:59:59"},
              "weekDays":[0,1,2,3,4,5,6]}
            try:
                response=cl.call("POST","/algorithms/load_events",json=query)
                if not isinstance(response,list):raise ValueError("Unexpected algorithm return type")
                count=len(response)
                rows.append({"scenario_id":scene["id"],"year":year,
                    "api":"/algorithms/load_events","n":count,
                    "response":"ok"})
            except Exception as exc:
                rows.append({"scenario_id":scene["id"],"year":year,
                    "api":"/algorithms/load_events","response":"error",
                    "error_type":type(exc).__name__,"error":str(exc)[:130]})
    for typ in (3838,3827,4042):
        for year in (2024,2025):
            payload={"eventTypesId":typ,
                     "dateFilter":{"beginDate":f"{year}-03-01","endDate":f"{year}-03-31"},
                     "cityId":64}
            response=cl.call("POST","/event/occurrences",
                      params={"page":0,"size":1,"sort":"id,asc"},json=payload)
            rows.append({"type_id":typ,"year":year,"api":"/event/occurrences",
                         "n":response.get("totalElements"),"response":"ok"})
    record={"schema":"CRTF_STATUS_HISTORICAL_ENDPOINT_CROSSCHECK_V1",
            "queried_at":datetime.now(timezone.utc).isoformat(),
            "checks":rows,"no_event_payload_stored":True,
            "no_db_or_mysql":True,
            "2027_holdout_unread":True}
    RESULT.write_text(json.dumps(record,indent=2,ensure_ascii=False),encoding="utf8")
    print(json.dumps(record,ensure_ascii=False))
if __name__=="__main__":run()
