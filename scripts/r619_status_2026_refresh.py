"""R6.19 explicitly-authorized 2026 CLOSED MONTHS Status source API refresh.

No 2027B1. 2026 Jan-Sep only, strictly past months as of 2026-10-10.
Uses vetted sourcesId 202 CVLI / 204 CVP, not classification types.
Writes ONLY to Status-direct category/month isolated, minimized JSONL.
Does not use MySQL or the SSPDS consolidated spreadsheets for data.
"""
from __future__ import annotations
from pathlib import Path
import sys,json
from datetime import date
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.status_direct.status_source_collector import (
    SOURCES,CITY_ID,Client,authenticate,get_block,normalized
)
MONTHS=tuple((date(2026,m,1),date(2026,m+1,1)-__import__("datetime").timedelta(days=1)) for m in range(1,9))+((date(2026,9,1),date(2026,9,30)),)
def run():
    c=Client(authenticate())
    catalog={int(x["id"]):normalized(x.get("name") or "").strip()
             for x in c.catalog("/source")}
    assert all(catalog.get(code)==name for name,code in SOURCES.items())
    city=[x for x in c.catalog("/city")
          if normalized(x.get("name") or "").strip()=="FORTALEZA"]
    assert len(city)==1 and int(city[0]["id"])==CITY_ID
    results=[]
    for start,end in MONTHS:
        for category in SOURCES:
            outcome=get_block(c,category,start,end,force=False)
            results.append(outcome)
            print(json.dumps(outcome,ensure_ascii=False),flush=True)
    print(json.dumps({"schema":"CRTF_R619_STATUS_2026_CLOSED_MONTHS_SOURCE_REFRESH",
       "months":"2026-01..2026-09",
       "completely_queried_month_blocks":len(results),
       "CVLI_api_rows":sum(x["rows"] for x in results if x["category"]=="CVLI"),
       "CVP_api_rows":sum(x["rows"] for x in results if x["category"]=="CVP"),
       "no_2026_october_or_2027":True,
       "not_independent_source_coverage_certification":True,
       "no_mysql_or_SSPDS_row_mix":True,
    },ensure_ascii=False),flush=True)
if __name__=="__main__":run()
