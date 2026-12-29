"""Check whether Status accepts bigger paging without changing semantics."""
from pathlib import Path
import sys,json
from dotenv import load_dotenv
H=Path(__file__).resolve().parent
R=H.parents[1]
load_dotenv(H/".env");load_dotenv(R.parent/"dados"/"_status"/".env",override=False)
sys.path.insert(0,str(H))
from status_api import Client,authenticate
c=Client(authenticate())
base={"cityId":64,"dateFilter":{"beginDate":"2025-03-01","endDate":"2025-03-31"}}
for size in (100,500,1000):
 try:
  d=c.call("POST","/event/occurrences",params={
   "page":0,"size":size,"sort":"id,asc"},json=base)
  print(json.dumps({"requested_size":size,"reported_total":d.get("totalElements"),
    "records_on_page":len(d.get("content",[])),
    "page_size_echo":d.get("size"),"last":d.get("last")}),flush=True)
 except Exception as exc:
  print(json.dumps({"requested_size":size,"error":str(exc)[:120]}),flush=True)
