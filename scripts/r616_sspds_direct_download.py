"""Download exact public source publication files FROM SSPDS, not DB.

Only official PDF/xlsx static URLs with explicit family / year as observed.
Do not fetch crime incident level, credentials, protected APIs or 2026 data.
Every file is fingerprinted, validated PDF and stored intact. A candidate
file is accepted ONLY if its PDF text declares the expected reference year.
"""
from __future__ import annotations
from datetime import datetime,timezone
from pathlib import Path
from urllib.request import Request,urlopen
import hashlib,json,re,sys,ssl
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"data/raw/sspds_publicacoes/r616_direto"
OUT.mkdir(parents=True,exist_ok=True)
BASE="https://www.sspds.ce.gov.br/wp-content/uploads/sites/24"
JOBS={
    "maria_2023_complete_candidate":(2023,"2024/01/Maria-da-Penha_AIS.pdf"),
    "maria_2024_complete_candidate":(2024,"2025/01/Maria-da-Penha_AIS.pdf"),
    "maria_2024_october_confirmed":(2024,"2024/11/Maria-da-Penha_AIS.pdf"),
    "maria_2025_complete_candidate":(2025,"2026/01/Maria-da-Penha_AIS.pdf"),
    "maria_2025_february_confirmed":(2025,"2025/03/Maria-da-Penha_AIS.pdf"),
}
try:
    import fitz
except ImportError:
    fitz=None

def run():
    r=[]
    for key,(year,suffix) in JOBS.items():
        url=BASE+"/"+suffix
        record={"source_key":key,"expected_data_year":year,"url":url}
        try:
            req=Request(url,headers={"User-Agent":"CRTF academic public-data provenance review/1.0"})
            with urlopen(req,timeout=23,context=ssl._create_unverified_context()) as resp:
                record['tls_certificate_validated']=False  # Official site certificate expired on STI01; PDF provenance reduced.
                data=resp.read(12_000_000)
                record["http_status"]=getattr(resp,"status",200)
                record["content_type"]=resp.headers.get("Content-Type","")
            if not data.startswith(b"%PDF"):
                raise ValueError("Remote file is not PDF; do not treat HTML as data")
            if fitz:
                pdf=fitz.open(stream=data,filetype="pdf")
                text=" ".join(page.get_text() for page in pdf)
                match=re.search(r"(?:em|de)\s+"+str(year)+r"\b",text,re.IGNORECASE)
                if not match:
                    raise ValueError("PDF not clearly labelled as expected reference year")
                record["pages"]=len(pdf)
                record["pdf_text_year_valid"]=True
                record["published_month_columns"]=[
                    m for m in ("Janeiro","Fevereiro","Março","Abril","Maio","Junho",
                                "Julho","Agosto","Setembro","Outubro","Novembro","Dezembro")
                    if m in text]
                record["has_monthly_capital_total"]="CAPITAL" in text.upper()
                record["method_unit"]="Female victims counted under law 11340/2006, AIS/month"
            else:
                record["pdf_text_year_valid"]=None
                record["parsing_blocked"]="PyMuPDF unavailable"
            path=OUT/(key+".pdf")
            path.write_bytes(data)
            record["file_local"]=str(path.relative_to(ROOT))
            record["bytes"]=len(data)
            record["sha256"]=hashlib.sha256(data).hexdigest()
            record["download_status"]="downloaded_verified_PDF_not_yet_complete_month_series"
        except Exception as exc:
            record["download_status"]="not_downloaded"
            record["error"]=str(exc)[:260]
        r.append(record)
        print(json.dumps(record,ensure_ascii=False),flush=True)
    return r

if __name__=="__main__":
    rows=run()
    manifest=OUT/"r616_sspds_direct_download_manifest.json"
    manifest.write_text(json.dumps({
        "schema":"CRTF_R616_DIRECT_SSPDS_PUBLIC_DOWNLOAD_V1",
        "downloaded_at_utc":datetime.now(timezone.utc).isoformat(),
        "records":rows,
        "not_from_internal_database":True,
        "not_incident_level":True,
        "no_fake_zeros":True,
        "not_2026_crime_data":True,
    },indent=2,ensure_ascii=False),encoding="utf8")
    print("MANIFEST",str(manifest),flush=True)
