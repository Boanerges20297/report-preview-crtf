"""R6.18 official Excel 2024 audit: no personal information printed or saved.

Only (municipality, date) columns streamed from SSPDS official XLSX
2009-2025; preserving each file and its unique independent SHA-256.
Never combine rows across sources or insert into MySQL/Status.
"""
from pathlib import Path
from collections import Counter
from datetime import datetime,timedelta
from hashlib import sha256
import json, zipfile, re, xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[2]
INPUTS=[
 ("CVP",ROOT/"data/raw/sspds_publicacoes/CVP_2009_a_2025.xlsx","B","D"),
 ("CVLI",ROOT/"data/raw/sspds_publicacoes/CVLI_2009_a_2025.xlsx","A","D"),
 ("FURTO",ROOT/"data/raw/sspds_publicacoes/r616_direto/Furto_2009-a-2025.xlsx","B","D"),
 ("LEI_MARIA_DA_PENHA",ROOT/"data/raw/sspds_publicacoes/r616_direto/Lei-Maria-da-Penha_2012-a-2025.xlsx","B","C"),
 ("CRIMES_SEXUAIS",ROOT/"data/raw/sspds_publicacoes/r616_direto/Crimes-Sexuais_2009-a-2025.xlsx","B","C"),
 ("ARMAS_APREENSAO_ROWS",ROOT/"data/raw/sspds_publicacoes/r616_direto/Arma-de-Fogo_2009-a-2025.xlsx","B","D"),
 ("ENTORPECENTES_APREENSAO_ROWS",ROOT/"data/raw/sspds_publicacoes/r616_direto/Entorpecente_2009-a-2025.xlsx","B","D"),
]
N={"m":"http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
OUT=ROOT/"data/runtime/research/r618_sspds_2024_official_xlsx_recovery.json"

def scan(label,path,city_col,date_col):
    if not path.is_file():raise FileNotFoundError(path)
    state_year=Counter(); fort_year=Counter(); fort_month=Counter()
    invalid=0;total=0
    with zipfile.ZipFile(path) as z:
        strings=[]
        if "xl/sharedStrings.xml" in z.namelist():
            with z.open("xl/sharedStrings.xml") as fp:
                for _,node in ET.iterparse(fp,events=("end",)):
                    if node.tag.endswith("}si"):
                        strings.append("".join(x.text or "" for x in node.iter()
                                               if x.tag.endswith("}t")))
                        node.clear()
        with z.open("xl/worksheets/sheet1.xml") as fp:
            for _,row in ET.iterparse(fp,events=("end",)):
                if not row.tag.endswith("}row"):continue
                if row.attrib.get("r")=="1":
                    row.clear();continue
                cells={}
                for cell in row.findall("m:c",N):
                    match=re.match(r"[A-Z]+",cell.attrib.get("r",""))
                    if not match or match.group(0) not in (city_col,date_col):continue
                    v=cell.find("m:v",N)
                    raw="" if v is None else v.text or ""
                    if cell.attrib.get("t")=="s" and raw:
                        raw=strings[int(raw)]
                    cells[match.group(0)]=str(raw)
                total+=1
                raw_date=cells.get(date_col,"")
                try:
                    day=datetime(1899,12,30)+timedelta(days=float(raw_date))
                except (ValueError,OverflowError,TypeError):
                    invalid+=1;row.clear();continue
                if day.year in (2023,2024,2025):
                    state_year[day.year]+=1
                    if cells.get(city_col,"").strip().casefold() in ("fortaleza","fortaleza-ce"):
                        fort_year[day.year]+=1
                        if day.year==2024:
                            fort_month[day.strftime("%Y-%m")]+=1
                row.clear()
    return {
      "indicator":label,"file":path.name,
      "sha256":sha256(path.read_bytes()).hexdigest(),
      "bytes":path.stat().st_size,
      "years_state_rows":{str(k):int(state_year[k]) for k in (2023,2024,2025)},
      "years_fortaleza_rows":{str(k):int(fort_year[k]) for k in (2023,2024,2025)},
      "fortaleza_month_2024_rows":{f"2024-{m:02d}":int(fort_month[f"2024-{m:02d}"]) for m in range(1,13)},
      "all_sheet_rows":total,"invalid_date_rows_all_years":invalid,
      "data_unit_note":("Workbook row only; may differ from published incident/victim/quantity definitions"
          if label.endswith("_ROWS") else "Workbook row count, verify indicator-specific unit"),
      "date_source":"Excel date serial as published (event date)",
      "city_source":"Published Municipio literal; only Fortaleza compared",
      "contains_bairro_column_verifiable_from_header":False,
    }

def main():
    results=[]
    for label,path,city,date in INPUTS:
        item=scan(label,path,city,date)
        results.append(item)
        print(json.dumps({"indicator":label,
            "fortaleza_2024_rows":item["years_fortaleza_rows"]["2024"],
            "ceara_2024_rows":item["years_state_rows"]["2024"],
            "size_MB":round(item["bytes"]/1e6,1),
            "all_years":item["years_fortaleza_rows"]},ensure_ascii=False),flush=True)
    record={"schema":"CRTF_R618_SSPDS_2024_EXCEL_ARCHIVE_AUDIT_V1",
      "status":"OFFICIAL_XLSX_2024_PRESENT_IN_2009_TO_2025",
      "sources":results,
      "no_status_mysql_row_merging":True,
      "personal_data_not_exported":True,"no_2026_2027_access":True}
    OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_text(json.dumps(record,indent=2,ensure_ascii=False),encoding="utf8")
if __name__=="__main__":main()
