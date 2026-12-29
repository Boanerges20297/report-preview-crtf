"""Status historical CVP cross-endpoint check, counts only. No MySQL.

Queries the same official STATUS CVP and Maria scenarios using
/algorithms/load_events. Never saves event arrays or personal data.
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

def run():
 c=Client(authenticate())
 cases=[("CVP_Fortaleza",4809),("CVP_Capital_Leste",4512026),
        ("Maria_Fortaleza",1936936)]
 months=[("2024-09","2024-09-01","2024-09-30"),
         ("2025-03","2025-03-01","2025-03-31")]
 result=[]
 for name,scene in cases:
  for period,start,end in months:
   body={"scenario":scene,"dateFilter":{
     "beginDate":start,"endDate":end},"timeFilter":{
     "beginTime":"00:00:00","endTime":"23:59:59"},
     "weekDays":[0,1,2,3,4,5,6]}
   try:
    d=c.call("POST","/algorithms/load_events",json=body)
    if not isinstance(d,list):raise ValueError("Unexpected response")
    z={"scenario":name,"period":period,"n":len(d),"status":"OK",
       "values_written_to_disk":False}
   except Exception as e:
    z={"scenario":name,"period":period,"status":"ERROR",
       "error_type":type(e).__name__}
   result.append(z)
   print(json.dumps(z,ensure_ascii=False),flush=True)
 p=ROOT/"data/runtime/research/status_direto/historical_scenario_alt_endpoint.json"
 p.parent.mkdir(parents=True,exist_ok=True)
 p.write_text(json.dumps({
  "schema":"STATUS_CVP_SCENARIO_ALT_ENDPOINT_AUDIT_V1",
  "queried_at":datetime.now(timezone.utc).isoformat(),
  "checks":result,"no_records_exported":True,"no_mysql":True,
  "2027_holdout_unread":True},ensure_ascii=False,indent=2),encoding="utf8")
 return result
if __name__=="__main__":run()
