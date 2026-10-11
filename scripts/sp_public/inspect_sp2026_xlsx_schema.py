"""Extract SSP-SP 2026 worksheet headers without exposing any record values."""
from pathlib import Path
import zipfile,xml.etree.ElementTree as ET,json,re,hashlib
R=Path(__file__).resolve().parents[2]
P=R/"data/raw/sspds_sp_publico/SPDadosCriminais_2026.xlsx"
OUT=R/"data/runtime/research/r622_sp2026_schema.json"
N="http://schemas.openxmlformats.org/spreadsheetml/2006/main"
if P.stat().st_size!=126209129:raise ValueError("Unverified source size")
with zipfile.ZipFile(P) as z:
 sheets=[f for f in z.namelist() if re.fullmatch(r"xl/worksheets/sheet\d+\.xml",f)]
 sizes=[{"name":f,"uncompressed_MB":round(z.getinfo(f).file_size/1e6,1)}
        for f in sheets]
 heads=[]
 for s in sheets:
  with z.open(s) as fp:
   for _,el in ET.iterparse(fp,events=("end",)):
    if el.tag.endswith("}row"):
     v=[]
     for cell in el:
      if not cell.tag.endswith("}c"):continue
      raw=cell.find("{"+N+"}v")
      t="" if raw is None else raw.text or ""
      if cell.attrib.get("t")=="inlineStr":
       t="".join(y.text or "" for y in cell.iter() if y.tag.endswith("}t"))
      v.append({"c":cell.attrib.get("r"),"t":cell.attrib.get("t"),"v":t})
     heads.append({"sheet":s,"raw_cells":v})
     break
 need={int(c["v"]) for h in heads for c in h["raw_cells"] if c["t"]=="s" and c["v"].isdigit()}
 labels={}
 if need:
  with z.open("xl/sharedStrings.xml") as f:
   i=0
   for _,e in ET.iterparse(f,events=("end",)):
    if e.tag.endswith("}si"):
     if i in need:
      labels[i]="".join(x.text or "" for x in e.iter() if x.tag.endswith("}t"))
     i+=1;e.clear()
     if len(labels)==len(need):break
 for h in heads:
  h["header_labels"]=[labels.get(int(c["v"]),c["v"]) if c["t"]=="s" and c["v"].isdigit() else c["v"] for c in h["raw_cells"]]
  h.pop("raw_cells")
 payload={"schema":"CRTF_R622_SSP_SP_2026_XLSX_HEADERS_V1",
   "origin":"https://www.ssp.sp.gov.br/assets/estatistica/transparencia/spDados/SPDadosCriminais_2026.xlsx",
   "bytes":P.stat().st_size,
   "sha256":hashlib.sha256(P.read_bytes()).hexdigest(),
   "sheets":sizes,"headings":heads,"row_data_inspected":False}
OUT.write_text(json.dumps(payload,indent=2,ensure_ascii=False),encoding="utf8")
print(json.dumps(payload,ensure_ascii=True),flush=True)
