"""SSP-SP 2024 original XLSX static schema audit, no occurrence data printed.

Only zip names/compressed sizes, first row cell values and string lookup
needed for header; no people, coordinates, areas, or events printed.
"""
from pathlib import Path
import zipfile,xml.etree.ElementTree as ET,json,re,hashlib
R=Path(__file__).resolve().parents[2]
P=R/"data/raw/sspds_sp_publico/SPDadosCriminais_2024.xlsx"
N="http://schemas.openxmlformats.org/spreadsheetml/2006/main"
assert P.stat().st_size==197574881
with zipfile.ZipFile(P) as z:
 sheets=[f for f in z.namelist() if re.fullmatch(r"xl/worksheets/sheet\d+\.xml",f)]
 tops=sorted(({"name":x.filename,"compressed_mb":round(x.compress_size/1e6,2),
               "uncompressed_mb":round(x.file_size/1e6,2)}
          for x in z.infolist()),key=lambda x:x["compressed_mb"],reverse=True)[:12]
 rows=[]
 for sn in sheets[:5]:
  with z.open(sn) as fp:
   for _,el in ET.iterparse(fp,events=("end",)):
    if el.tag.endswith("}row"):
     raw=[]
     for cell in el:
      if not cell.tag.endswith("}c"):continue
      v=cell.find("{"+N+"}v")
      text=(v.text or "") if v is not None else ""
      if cell.attrib.get("t")=="inlineStr":
       text="".join(e.text or "" for e in cell.iter() if e.tag.endswith("}t"))
      raw.append({"cell":cell.attrib.get("r"),"type":cell.attrib.get("t"),"raw":text})
     rows.append({"sheet":sn,"raw_first_row":raw})
     break
 # Header shared-string dictionary: find necessary indices only, parse till max index.
 indexes={int(x["raw"]) for x in rows[0]["raw_first_row"]
            if x["type"]=="s" and x["raw"].isdigit()} if rows else set()
 lookup={}
 if indexes:
  with z.open("xl/sharedStrings.xml") as fp:
   si=0
   for event,elem in ET.iterparse(fp,events=("end",)):
    if not elem.tag.endswith("}si"):continue
    if si in indexes:
     lookup[si]="".join(n.text or "" for n in elem.iter() if n.tag.endswith("}t"))
    si+=1
    elem.clear()
    if len(lookup)==len(indexes):break
 for obj in rows:
  obj["column_labels"]=[lookup.get(int(x["raw"]),x["raw"]) if x["type"]=="s" and x["raw"].isdigit() else x["raw"] for x in obj["raw_first_row"]]
 print(json.dumps({"size_bytes":P.stat().st_size,
    "sha256":hashlib.sha256(P.read_bytes()).hexdigest(),
    "sheets_count":len(sheets),"zip_largest_members":tops,
    "first_rows":rows,"only_column_headers_no_records_printed":True},ensure_ascii=True),flush=True)
