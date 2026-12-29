"""Download verified PUBLIC SSPDS raw XLSX direct from ce.gov.br (not DB).

Discovered at official portal:
https://www.ce.gov.br/sspds/estatisticas/dados-detalhados/
Each URL below is explicit link from official page, not guessed.
Read-only original XLSX downloads, SHA256 fingerprints and basic ZIP
checks only. No XLSX rows, people, addresses or incident details printed.
"""
from __future__ import annotations
from pathlib import Path
from urllib.request import Request,urlopen
from hashlib import sha256
import json,zipfile,io
ROOT=Path(__file__).resolve().parents[1]
OUTPUT=ROOT/"data/raw/sspds_publicacoes/r616_direto"
OUTPUT.mkdir(parents=True,exist_ok=True)
BASE="https://www.ce.gov.br/sspds/wp-content/uploads/sites/66/2026/01/"
FILES={
 "maria_2012_2025":"Lei-Maria-da-Penha_2012-a-2025.xlsx",
 "furto_2009_2025":"Furto_2009-a-2025.xlsx",
 "crimes_sexuais_2009_2025":"Crimes-Sexuais_2009-a-2025.xlsx",
 "entorpecentes_2009_2025":"Entorpecente_2009-a-2025.xlsx",
 "armas_2009_2025":"Arma-de-Fogo_2009-a-2025.xlsx",
}
def run():
    rows=[]
    for name,file in FILES.items():
        url=BASE+file
        entry={"name":name,"url":url,"source":"SSPDS official 2009-2025 detailed data catalog"}
        try:
            req=Request(url,headers={"User-Agent":"Mozilla/5.0 (compatible; CRTF academic public data audit)"})
            with urlopen(req,timeout=40) as response:
                payload=response.read(90_000_001)
                entry["http_code"]=response.status
                entry["content_type"]=response.headers.get("Content-Type")
            if len(payload)>90_000_000:
                raise ValueError("Exceeds 90MB guard")
            if not payload.startswith(b"PK") or not zipfile.is_zipfile(io.BytesIO(payload)):
                raise ValueError("Not a valid OOXML ZIP container")
            with zipfile.ZipFile(io.BytesIO(payload)) as z:
                if "xl/workbook.xml" not in z.namelist() or not any(
                    p.startswith("xl/worksheets/sheet") for p in z.namelist()):
                    raise ValueError("Archive has no OOXML worksheet")
                entry["worksheet_parts"] = sum(
                    p.startswith("xl/worksheets/sheet") and p.endswith(".xml")
                    for p in z.namelist())
            destination=OUTPUT/file
            destination.write_bytes(payload)
            entry["local_path"]=str(destination.relative_to(ROOT))
            entry["sha256"]=sha256(payload).hexdigest()
            entry["bytes"]=len(payload)
            entry["status"]="downloaded_integrity_verified"
        except Exception as e:
            entry["status"]="not_downloaded"
            entry["error"]=str(e)[:240]
        rows.append(entry)
        print(json.dumps(entry,ensure_ascii=False),flush=True)
    (OUTPUT/"r616_official_sspds_xlsx_download_manifest.json").write_text(json.dumps({
        "schema":"CRTF_R616_OFFICIAL_DIRECT_XLSX_DOWNLOAD_V1",
        "source_catalog":"https://www.ce.gov.br/sspds/estatisticas/dados-detalhados/",
        "downloads":rows,
        "source_not_internal_bank":True,
        "no_model_fit":True,
        "2026_data_not_loaded":True,
        "2027_holdout_not_read":True,
    },ensure_ascii=False,indent=2),encoding="utf8")
    return rows
if __name__=="__main__":run()
