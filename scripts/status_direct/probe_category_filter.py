"""Probe DIRECT CVLI/CVP source-code filters, never crime-type enumerations.

Only aggregate counts and response filter introspection. Detect
backend IGNORING source fields with unknown-key control.
Never export incident records, people, coords, tokens or passwords.
"""
from __future__ import annotations
import json,sys
from pathlib import Path
from datetime import datetime,timezone
from dotenv import load_dotenv
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
load_dotenv(HERE/".env")
load_dotenv(ROOT.parent/"dados"/"_status"/".env",override=False)
sys.path.insert(0,str(HERE))
from status_api import Client,authenticate
OUT=ROOT/"data/runtime/research/status_direto/source_filter_probe.json"
PERIODS=(("2024-09","2024-09-01","2024-09-30"),("2025-03","2025-03-01","2025-03-31"))
# 202: CVLI, 204: CVP (read directly from /source catalog).
CASES=(("no_source_filter",{}),
       ("sourceId_202",{"sourceId":202}),
       ("sourceId_204",{"sourceId":204}),
       ("sourceId_impossible",{"sourceId":-999999}),
       ("sourcesId_204",{"sourcesId":204}),
       ("sourceIds_204",{"sourceIds":[204]}),
       ("sources_204",{"sources":[204]}),
       ("source_204",{"source":204}))
def run():
    api=Client(authenticate())
    results=[]
    for period,begin,end in PERIODS:
        for label,selector in CASES:
            request={"dateFilter":{"beginDate":begin,"endDate":end},
                     "cityId":64,**selector}
            try:
                output=api.call("POST","/event/occurrences",
                    params={"page":0,"size":1,"sort":"id,asc"},json=request)
                if not isinstance(output,dict) or not isinstance(output.get("totalElements"),int):
                    raise ValueError("Unexpected page count response")
                sample=(output.get("content") or [])
                record={"period":period,"variant":label,
                        "count":output["totalElements"],
                        "page_count":len(sample),
                        "event_type_filter_used":False,
                        "returned_only_field_names":sorted(sample[0]) if sample else [],
                        "status":"OK"}
            except Exception as exc:
                record={"period":period,"variant":label,
                        "status":"FAILED","error_type":type(exc).__name__,
                        "exception_first_phrase":str(exc).split("\n")[0][:100]}
            results.append(record)
            print(json.dumps({k:v for k,v in record.items()
                if k in ("period","variant","count","status","error_type")},
                ensure_ascii=False),flush=True)
    ctrl={r["period"]:r["count"] for r in results
        if r["variant"]=="no_source_filter" and r["status"]=="OK"}
    neg={r["period"]:r["count"] for r in results
        if r["variant"]=="sourceId_impossible" and r["status"]=="OK"}
    report={
      "schema":"CRTF_R616_STATUS_SOURCE_CATEGORY_PAYLOAD_PROBE_v1",
      "timestamp_utc":datetime.now(timezone.utc).isoformat(),
      "source_catalog_code_mapping":{"CVLI":202,"CVP":204},
      "criteria":"Accepted source filter must distinguish 202/204 and impossible id from no-filter control, with independent official count reconciliation",
      "no_filter_counts":ctrl,"negative_control_counts":neg,
      "probe_results":results,
      "counts_only_no_event_records_written":True,
      "no_mysql":True,"no_type_code_enumeration":True,
      "no_2026_2027":True,
      "source_filter_validated":False,
    }
    OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    return report
if __name__=="__main__":run()
