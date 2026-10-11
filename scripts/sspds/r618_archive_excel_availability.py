"""Check whether original 2024 official SSPDS XLSX links still exist or are Wayback saved.

All 11 URLs were EXTRACTED from a genuine dated Nov 3 2024 SUPESP
Wayback page. No invented URLs. No personal data or spreadsheets downloaded.
"""
from pathlib import Path
import requests,json,concurrent.futures
ROOT=Path(__file__).resolve().parents[2]
DOC=json.loads((ROOT/"data/runtime/research/r618_wayback_2024_excel_links.json").read_text(encoding="utf8"))
LINKS=DOC[0]["excel_links"]
OUT=ROOT/"data/runtime/research/r618_2024_archived_xlsx_availability.json"
CDX="https://web.archive.org/cdx/search/cdx"
def check(url):
 record={"url_from_2024_page":url}
 try:
    r=requests.head(url,timeout=17,allow_redirects=True)
    record["live_status"]=r.status_code
    record["live_redirect_to"]=r.url
    record["live_type"]=r.headers.get("Content-Type")
 except Exception as e:
    record["live_error"]=type(e).__name__
 try:
    r=requests.get(CDX,params={"url":url,"output":"json",
          "fl":"timestamp,original,statuscode,mimetype,digest,length",
          "filter":"statuscode:200","from":"2024","to":"2026",
          "collapse":"digest","limit":"10"},timeout=32)
    record["cdx_status"]=r.status_code
    if r.ok:
        rows=r.json()
        record["archived_captures"]=rows[1:] if isinstance(rows,list) else []
    else:record["archived_captures"]=[]
 except Exception as e:
    record["archive_error"]=type(e).__name__
 return record
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
 results=list(pool.map(check,LINKS))
OUT.parent.mkdir(parents=True,exist_ok=True)
OUT.write_text(json.dumps(results,indent=2,ensure_ascii=False),encoding="utf8")
for x in results:
 print(json.dumps({"file":x["url_from_2024_page"].split("/")[-1],
                    "live_status":x.get("live_status"),
                    "cdx_status":x.get("cdx_status"),
                    "captures":x.get("archived_captures",[])[:3],
                    "errors":[x.get("live_error"),x.get("archive_error")]},
                   ensure_ascii=False),flush=True)
