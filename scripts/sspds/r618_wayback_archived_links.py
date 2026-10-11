"""Recover 2024 vintage SSPDS XLSX URL references via public Wayback CDX.

Metadata-only scan; no protected records; a 2024 indexed URL is
not proof of current file availability or official data completeness.
"""
import requests,json,re,concurrent.futures
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
BASE="https://web.archive.org/cdx/search/cdx"
URLS=[
 "www.sspds.ce.gov.br/estatistica-sspds/",
 "www.sspds.ce.gov.br/estatisticas/",
 "www.sspds.ce.gov.br/estatisticas/dados-detalhados/",
 "www.supesp.ce.gov.br/estatistica-sspds/",
 "www.supesp.ce.gov.br/estatisticas/",
 "www.sspds.ce.gov.br/wp-content/uploads/sites/24/2024/10/HASH-SITE.pdf",
]
def get(path):
 try:
    r=requests.get(BASE,params={"url":path,"output":"json","fl":"timestamp,original,statuscode,mimetype",
                 "filter":"statuscode:200","from":"2024","to":"2025","collapse":"timestamp:4","limit":"20"},
                 timeout=22)
    x=r.json() if r.ok else []
    return {"url":path,"http_status":r.status_code,
            "captures":x[1:] if isinstance(x,list) else []}
 except Exception as e:return {"url":path,"error":type(e).__name__}
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
 results=list(pool.map(get,URLS))
result_path=ROOT/"data/runtime/research/r618_wayback_2024_sites.json"
result_path.parent.mkdir(parents=True,exist_ok=True)
result_path.write_text(json.dumps(results,indent=2,ensure_ascii=False),encoding="utf8")
for x in results:
 print(json.dumps({"url":x["url"],"status":x.get("http_status"),
         "captures":x.get("captures",[])[:7],"error":x.get("error")},ensure_ascii=False),flush=True)
