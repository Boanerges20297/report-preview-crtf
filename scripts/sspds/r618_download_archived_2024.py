"""Preserve original 2024 SSPDS XLSX copies captured by Internet Archive.

Download ONLY Wayback URLs proved by CDX status 200, validate OOXML ZIP,
no macros, SHA256 vs 2024 published hashes. Keep separate from current
consolidated SSPDS XLSX; never merge records, no DB operations.
"""
import json,zipfile,io,requests,hashlib,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
PROBES=ROOT/"data/runtime/research/r618_2024_archived_xlsx_availability.json"
OUT=ROOT/"data/raw/sspds_publicacoes/arquivo_web_2024"
MANIFEST=OUT/"r618_recovered_2024_wayback_manifest.json"
PUBLISHED_HASH={
 "CVP_2024.xlsx":"e9e514ef56d2e801c411b8ef46765d30d234d907487e4d80f81d2a5799ea9225",
 "Lei-Maria-da-Penha_2024-2.xlsx":"ff94d1ad14e1a7b09657f2cd74d06197ccfebec290dfd9710c1d6c0e281d843c",
}
OUT.mkdir(parents=True,exist_ok=True)
records=[]
for record in json.loads(PROBES.read_text(encoding="utf8")):
    origin=record["url_from_2024_page"]
    basename=origin.rsplit("/",1)[-1]
    cap=record.get("archived_captures",[])
    if not cap:
        records.append({"file":basename,"status":"not_archived_confirmed_so_far"})
        continue
    stamp,original,status,mime,digest,length=cap[0]
    url=f"https://web.archive.org/web/{stamp}id_/{original}"
    result={"file":basename,"capture_timestamp":stamp,
       "original_url_from_2024_official_page":origin,
       "wayback_archive_url":url,"cdx_digest":digest,
       "published_sha256_2024":PUBLISHED_HASH.get(basename)}
    try:
        response=requests.get(url,timeout=65,
            headers={"User-Agent":"Mozilla/5.0 (academic historical public data archiving)"})
        if response.status_code!=200:
            raise ValueError("Wayback GET status "+str(response.status_code))
        b=response.content
        if len(b)>30_000_000 or not b.startswith(b"PK"):
            raise ValueError("Response is not small XLSX container")
        with zipfile.ZipFile(io.BytesIO(b)) as zipped:
            files=zipped.namelist()
            if not {"xl/workbook.xml","[Content_Types].xml"}<=set(files):
                raise ValueError("Not a valid Excel workbook archive")
            if any("vbaproject.bin" in name.lower() for name in files):
                raise ValueError("Potential macro file rejected")
        h=hashlib.sha256(b).hexdigest()
        result["status"]="retrieved_valid_ooxml"
        result["sha256"]=h
        result["bytes"]=len(b)
        if basename in PUBLISHED_HASH:
            result["matches_published_2024_sha256"]=(
                  h==PUBLISHED_HASH[basename])
        location=OUT/basename
        if location.exists() and hashlib.sha256(location.read_bytes()).hexdigest()!=h:
            raise ValueError("File exists with different bytes; do not overwrite")
        if not location.exists():
            location.write_bytes(b)
        result["local_path"]=str(location.relative_to(ROOT))
    except Exception as exc:
        result["status"]="not_retrieved"
        result["error"]=str(exc)[:200]
    records.append(result)
    print(json.dumps(result,ensure_ascii=False),flush=True)
MANIFEST.write_text(json.dumps({
 "schema":"R618_2024_ORIGINAL_XLSX_WAYBACK_RETRIEVAL",
 "captured_in":"2024-11 (partial-year vintage)",
 "records":records,
 "no_mysql_status_merging":True,
 "not_current_2024_final":True,
 "2027_holdout_unread":True,
},ensure_ascii=False,indent=2),encoding="utf8")
print("MANIFEST",str(MANIFEST.relative_to(ROOT)),flush=True)
