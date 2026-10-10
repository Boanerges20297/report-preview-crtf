"""Aggregate official 2009–2025 CVP occurrence XLSX by year, month and AIS.

Only official published categories {AIS, municipio, date}; NO personal
data and NO geocoded source assumption. Uses standard OOXML streaming
so we don't add spreadsheet dependencies to runtime.
Never infer bairro counts from AIS rows.
"""
from __future__ import annotations
from collections import Counter,defaultdict
from datetime import datetime,timedelta
from hashlib import sha256
from pathlib import Path
import json,re,zipfile,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[2]
PATH=ROOT/"data/raw/sspds_publicacoes/CVP_2009_a_2025.xlsx"
OUTPUT=ROOT/"data/runtime/research/r69_official_cvp_AIS_months.json"
NS={"m":"http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
def norm(s):
    return (s or "").strip().casefold()
def main():
    if not PATH.is_file():raise FileNotFoundError(PATH)
    bucket=Counter(); AIS=defaultdict(Counter)
    total=0; bad_date=0; nomuni=0
    with zipfile.ZipFile(PATH) as z:
        strings=[]
        with z.open("xl/sharedStrings.xml") as fp:
            for ev,item in ET.iterparse(fp,events=("end",)):
                if item.tag.endswith("}si"):
                    strings.append("".join(e.text or "" for e in item.iter() if e.tag.endswith("}t")))
                    item.clear()
        with z.open("xl/worksheets/sheet1.xml") as fp:
            for ev,row in ET.iterparse(fp,events=("end",)):
                if not row.tag.endswith("}row"):continue
                rid=int(row.attrib.get("r","0"))
                if rid==1:row.clear();continue
                vals={}
                for c in row.findall("m:c",NS):
                    col=re.match(r"[A-Z]+",c.attrib.get("r",""))
                    if not col or col.group(0) not in ("A","B","D"):continue
                    v=c.find("m:v",NS)
                    raw="" if v is None else v.text
                    if c.attrib.get("t")=="s" and raw is not None:
                        raw=strings[int(raw)]
                    vals[col.group(0)]=raw
                total+=1
                city=norm(vals.get("B"))
                if city not in ("fortaleza","fortaleza-ce"):
                    row.clear();continue
                nomuni+=1
                rawdate=vals.get("D")
                try:
                    d=datetime(1899,12,30)+timedelta(days=float(rawdate))
                except (TypeError,ValueError,OverflowError):
                    bad_date+=1;row.clear();continue
                year=d.year
                area=re.sub(r"\s+"," ",(vals.get("A") or "").strip()).upper()
                m=d.strftime("%Y-%m")
                bucket[(m,area)]+=1
                AIS[year][area]+=1
                row.clear()
    out={
        "schema":"CRTF_R69_OFFICIAL_CVP_AIS_MONTHLY_AUDIT",
        "source_file":PATH.name,
        "source_sha256":sha256(PATH.read_bytes()).hexdigest(),
        "source_columns":["AIS","Município","Data"],
        "scope":"FORTALEZA ONLY; AIS means historical as recorded; no bairros",
        "full_rows_processed":total,
        "fortaleza_rows":nomuni,
        "bad_fortaleza_dates":bad_date,
        "coverage_years":{str(year):dict(sorted(items.items()))
                          for year,items in AIS.items() if 2022<=year<=2025},
        "year_totals":{str(y):int(sum(AIS[y].values())) for y in sorted(AIS) if 2022<=y<=2025},
        "monthly_ais_rows":[{"month":m,"ais":a,"cvp":int(n)}
                             for (m,a),n in sorted(bucket.items()) if m[:4] in ("2023","2024","2025")],
        "critical_note":"AIS labels MUST be versioned by calendar and official bairro membership; no extrapolation across AIS changes.",
        "ready_for_spatial_regime_model":False,
        "contains_personal_incident_details":False,
    }
    OUTPUT.parent.mkdir(parents=True,exist_ok=True)
    OUTPUT.write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding="utf8")
    print(json.dumps({
        "rows_total":total,"fortaleza":nomuni,"year_totals":out["year_totals"],
        "fortaleza_dates_invalid":bad_date,
        "areas_2023":out["coverage_years"].get("2023"),
        "areas_2024":out["coverage_years"].get("2024"),
        "areas_2025":out["coverage_years"].get("2025"),
        "saved":str(OUTPUT)},ensure_ascii=False))
if __name__=="__main__":main()
