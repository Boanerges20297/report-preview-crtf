"""Read-only Status source-catalog: identify provenance of 2023/24 records.

No credentials, event records, names or crime locations persisted.
"""
from __future__ import annotations
from pathlib import Path
import json,sys
from dotenv import load_dotenv
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
load_dotenv(HERE/".env");load_dotenv(ROOT.parent/"dados"/"_status"/".env",override=False)
sys.path.insert(0,str(HERE))
from status_api import Client,authenticate,normalized

def run():
    c=Client(authenticate())
    src=c.catalog("/source")
    data=[{"id":int(z["id"]),"name":str(z.get("name") or "")} for z in src]
    data.sort(key=lambda z:z["id"])
    report={
      "schema":"CRTF_STATUS_CATALOG_ALL_SOURCES_V1",
      "source_count":len(data),"catalog_sources":data,
      "source_203_is_CIOPS":next(z for z in data if z["id"]==203)["name"]=="CIOPS",
      "not_a_database_query":True,
      "no_crime_rows_returned":True}
    p=ROOT/"data/runtime/research/status_direto/source_catalog.json"
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    print(json.dumps(report,ensure_ascii=False),flush=True)
if __name__=="__main__":run()
