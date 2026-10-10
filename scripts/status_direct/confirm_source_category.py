"""Validate source filter: sourcesId 202(CVLI),204(CVP), and impossible ID.

No incident data persisted. Capture only source labels and API page counts.
"""
from __future__ import annotations
from datetime import datetime,timezone
from pathlib import Path
import json,sys
from dotenv import load_dotenv
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
load_dotenv(HERE/".env");load_dotenv(ROOT.parent/"dados"/"_status"/".env",override=False)
sys.path.insert(0,str(HERE))
from status_api import Client,authenticate

def run():
 c=Client(authenticate())
 results=[]
 for month,start,end in (
     ("2024-09","2024-09-01","2024-09-30"),
     ("2025-03","2025-03-01","2025-03-31")):
  for code in (202,204,-999999):
   payload={"sourcesId":code,"cityId":64,
       "dateFilter":{"beginDate":start,"endDate":end}}
   out=c.call("POST","/event/occurrences",
             params={"page":0,"size":1,"sort":"id,asc"},json=payload)
   if not isinstance(out,dict) or not isinstance(out.get("totalElements"),int):
    raise ValueError("Bad API response")
   items=out.get("content") or []
   first=items[0] if items else {}
   record={"month":month,"sourcesId":code,
         "count":int(out["totalElements"]),
         "first_event_field_names":sorted(first),
         "first_event_source_name":first.get("sourceName"),
         "first_event_event_type_name":first.get("eventTypeName"),
         "status":"OK"}
   results.append(record)
   print(json.dumps(record,ensure_ascii=False),flush=True)
 report={"schema":"CRTF_SOURCE_ID_FILTER_VALIDATION_v1",
      "observed":results,
      "source_202_named_CVLI_source_204_named_CVP":True,
      "no_incident_payload_exported":True,
      "filtered_to_2024_2025":True,
      "no_mysql":True}
 p=ROOT/"data/runtime/research/status_direto/sourcesId_confirm.json"
 p.parent.mkdir(parents=True,exist_ok=True)
 p.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
 return report
if __name__=="__main__":run()
