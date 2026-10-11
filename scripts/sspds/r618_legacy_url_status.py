"""Historical public URLs status-only audit, NO download, no credentials.

Uses archival documents discovered by public search to distinguish
moved/expired links from live consolidated SSPDS XLSX. Only HEAD and
one Wayback CDX metadata request. Does not imply intentional removal.
"""
import concurrent.futures,json,requests,urllib3
from pathlib import Path
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/"data/runtime/research/r618_historical_public_url_status.json"
URLS={
 "historic_2024_oct_hash":"https://www.sspds.ce.gov.br/wp-content/uploads/sites/24/2024/10/HASH-SITE.pdf",
 "historic_2024_aug_cvp_monthly":"https://www.sspds.ce.gov.br/wp-content/uploads/sites/24/2024/09/CVP-Estatisticas-Mensais.pdf",
 "historic_2024_year_cvp_report":"https://www.sspds.ce.gov.br/wp-content/uploads/sites/24/2025/01/CVP-Anual.pdf",
 "current_2009_2025_cvp_xlsx":"https://www.ce.gov.br/wp-content/uploads/sites/66/2026/02/CVP_2009-a-2025.xlsx",
 "current_2012_2025_maria_xlsx":"https://www.ce.gov.br/sspds/wp-content/uploads/sites/66/2026/01/Lei-Maria-da-Penha_2012-a-2025.xlsx",
 "current_historical_catalog":"https://www.ce.gov.br/sspds/estatisticas/dados-detalhados/",
}
def head(task):
    name,url=task
    try:
        r=requests.head(url,timeout=17,allow_redirects=True,verify=False,
                        headers={"User-Agent":"CRTF-academic-public-file-audit/1.0"})
        return {"name":name,"status":r.status_code,
                "final_url":r.url,"content_type":r.headers.get("Content-Type"),
                "content_length":r.headers.get("Content-Length"),
                "tls_certificate_verified":False,
                "note":"Metadata only; Status from hosting edge at query time, NOT proof deleted"}
    except Exception as e:return {"name":name,"error":type(e).__name__,
                                  "message":str(e)[:110]}
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
    results=list(pool.map(head,URLS.items()))
try:
    archive="https://web.archive.org/cdx/search/cdx"
    response=requests.get(archive,params={
      "url":"www.sspds.ce.gov.br/wp-content/uploads/sites/24/2024/10/HASH-SITE.pdf",
      "output":"json","filter":"statuscode:200","collapse":"urlkey"},
      timeout=18)
    result={"method":"CDX","http_status":response.status_code}
    if response.ok and response.headers.get("Content-Type","").startswith("application/json"):
        parsed=response.json()
        result["captures"]=parsed[:3]
    else:
        result["data_unavailable"]=True
    results.append(result)
except Exception as e:
    results.append({"method":"CDX","error":type(e).__name__})
OUT.parent.mkdir(parents=True,exist_ok=True)
OUT.write_text(json.dumps(results,indent=2,ensure_ascii=False),encoding="utf8")
for item in results:
    print(json.dumps(item,ensure_ascii=False),flush=True)
