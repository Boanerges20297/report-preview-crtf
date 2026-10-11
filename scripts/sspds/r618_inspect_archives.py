"""Inspect public SSPDS workbooks' actual header schemas; print headers only."""
from pathlib import Path
import zipfile, xml.etree.ElementTree as ET, json,re
R=Path(__file__).resolve().parents[2]
A=[R/"data/raw/sspds_publicacoes/CVP_2009_a_2025.xlsx",
R/"data/raw/sspds_publicacoes/CVLI_2009_a_2025.xlsx"]
A+=sorted((R/"data/raw/sspds_publicacoes/r616_direto").glob("*.xlsx"))
N={"s":"http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
for path in A:
    strings=[]
    with zipfile.ZipFile(path) as z:
        if "xl/sharedStrings.xml" in z.namelist():
            with z.open("xl/sharedStrings.xml") as f:
                for _,item in ET.iterparse(f,events=("end",)):
                    if item.tag.endswith("}si"):
                        strings.append("".join(n.text or "" for n in item.iter() if n.tag.endswith("}t")))
                        item.clear()
        worksheet=next((n for n in z.namelist() if re.fullmatch(r"xl/worksheets/sheet\d+\.xml",n)),None)
        if not worksheet:raise ValueError(f"No sheet in {path.name}")
        head=[]
        with z.open(worksheet) as f:
            for _,item in ET.iterparse(f,events=("end",)):
                if not item.tag.endswith("}row"):continue
                if int(item.attrib.get("r","0"))>4:break
                vals=[]
                for cell in item.findall("s:c",N):
                    v=cell.find("s:v",N)
                    text="" if v is None else v.text or ""
                    if cell.attrib.get("t")=="s" and text:
                        text=strings[int(text)]
                    elif cell.attrib.get("t")=="inlineStr":
                        text="".join(z.text or "" for z in cell.iter() if z.tag.endswith("}t"))
                    vals.append(str(text)[:100])
                head.append(vals)
                item.clear()
    print(json.dumps({"file":path.name,"bytes":path.stat().st_size,"first_four_rows":head},ensure_ascii=False),flush=True)
