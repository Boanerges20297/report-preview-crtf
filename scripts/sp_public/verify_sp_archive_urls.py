"""R6.21 SP PUBLIC ORIGINAL source availability - HEAD only.
Check URLs documented by SSP website and verified external academic study.
No data rows are requested, no GitHub connector, no MYSql.
"""
import requests,json
urls=[
 "https://www.ssp.sp.gov.br/assets/estatistica/transparencia/spDados/SPDadosCriminais_2022.xlsx",
 "https://www.ssp.sp.gov.br/assets/estatistica/transparencia/spDados/SPDadosCriminais_2023.xlsx",
 "https://www.ssp.sp.gov.br/assets/estatistica/transparencia/spDados/SPDadosCriminais_2024.xlsx",
 "https://www.ssp.sp.gov.br/assets/estatistica/transparencia/spDados/SPDadosCriminais_2025.xlsx",
 "https://www.ssp.sp.gov.br/assets/estatistica/transparencia/spDados/SPDadosCriminais_2026.xlsx",
]
for url in urls:
 try:
  r=requests.head(url,timeout=25,allow_redirects=True,headers={"User-Agent":"Mozilla/5.0"})
  print(json.dumps({"file":url.split("/")[-1],"http":r.status_code,
         "length":r.headers.get("Content-Length"),
         "type":r.headers.get("Content-Type"),
         "accept_ranges":r.headers.get("Accept-Ranges"),
         "final_url":r.url},ensure_ascii=True),flush=True)
 except Exception as exc:print(json.dumps({"url":url,"error":type(exc).__name__,"msg":str(exc)[:130]}),flush=True)
