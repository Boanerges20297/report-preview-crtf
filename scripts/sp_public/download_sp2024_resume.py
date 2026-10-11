"""Resumable read-only download of official SSP-SP 2024 public XLSX.

Resume contiguous prefix with verified HTTP Content-Range; maintain .part
until full 197574881 bytes, then validate ZIP and SHA256. Never send
credentials, use alternative data sources, or alter repos beyond raw.
"""
from pathlib import Path
import requests,time,zipfile,hashlib,json
root=Path(__file__).resolve().parents[2]
dir=root/"data/raw/sspds_sp_publico"
file=dir/"SPDadosCriminais_2024.xlsx"
part=file.with_suffix(".xlsx.part")
url="https://www.ssp.sp.gov.br/assets/estatistica/transparencia/spDados/SPDadosCriminais_2024.xlsx"
TOTAL=197574881
STEP=4*1024*1024
if file.exists():
 if file.stat().st_size==TOTAL and zipfile.is_zipfile(file):
  print(json.dumps({"state":"already_valid_source","bytes":TOTAL}),flush=True)
  raise SystemExit(0)
 raise ValueError("Existing destination mismatch, refusing overwrite")
if not part.exists():part.touch()
pos=part.stat().st_size
if pos>TOTAL:raise ValueError("Source partial bigger than expected")
print(json.dumps({"state":"resume","from_byte":pos,"total_bytes":TOTAL}),flush=True)
last_print=pos
with part.open("ab") as f:
 while pos<TOTAL:
  target=min(pos+STEP,TOTAL)-1
  for attempt in range(5):
   try:
    r=requests.get(url,headers={"Range":f"bytes={pos}-{target}",
       "Connection":"close","User-Agent":"CRTF-academic-public-source/1.0"},
       timeout=(15,45))
    expect=f"bytes {pos}-{target}/{TOTAL}"
    if r.status_code!=206 or r.headers.get("Content-Range")!=expect:
     raise RuntimeError(f"Wrong range HTTP {r.status_code} {r.headers.get('Content-Range')}")
    data=r.content
    if len(data)!=target-pos+1:raise RuntimeError("Truncated range")
    f.write(data);f.flush();pos=target+1
    break
   except Exception as exc:
    print(json.dumps({"state":"retry","byte":pos,"attempt":attempt+1,
        "error":type(exc).__name__}),flush=True)
    if attempt==4:raise
    time.sleep(min(2**attempt,8))
  if pos//(16*1024*1024)!=last_print//(16*1024*1024) or pos==TOTAL:
   print(json.dumps({"state":"progress","received_mb":round(pos/1e6,2),
                    "expected_mb":round(TOTAL/1e6,2)}),flush=True)
   last_print=pos
if part.stat().st_size!=TOTAL:raise ValueError("Not full")
if not zipfile.is_zipfile(part):raise ValueError("Invalid ZIP container")
sha=hashlib.sha256()
with part.open("rb") as f:
 while chunk:=f.read(1024*1024):sha.update(chunk)
part.rename(file)
print(json.dumps({"state":"downloaded_verified_zip","bytes":TOTAL,
       "SHA256":sha.hexdigest(),"file":str(file.relative_to(root))}),flush=True)
