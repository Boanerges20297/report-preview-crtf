"""R6.10: aggregate OFFICIAL SSPDS CVP xlsx to anonymous DAY×AIS counts.

Stdlib OOXML streaming of 832,770 Ceará occurrences. Output is ONLY
day/AIS counts for Fortaleza, no case/person/lat-long/individual data.
Fail closed against the independently reconciled R6.9 monthly source
and exact annual totals. 2026, 2027 never accessed. Research-only.
"""
from __future__ import annotations
from collections import Counter
from datetime import datetime,timedelta
from hashlib import sha256
from pathlib import Path
import json,re,zipfile,xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[2]
PATH=ROOT/"data/raw/sspds_publicacoes/CVP_2009_a_2025.xlsx"
MONTHLY=ROOT/"data/runtime/research/r69_official_cvp_AIS_months.json"
OUT=ROOT/"data/runtime/research/r610_official_cvp_day_ais.json"
NS={"m":"http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
YEARS=(2023,2024,2025)
OFFICIAL={2023:29121,2024:25085,2025:19033}


def aggregate(*,save=True):
    if not PATH.is_file() or not MONTHLY.is_file():
        raise FileNotFoundError("Verified source and monthly control required")
    control=json.loads(MONTHLY.read_text(encoding="utf8"))
    assert control["schema"]=="CRTF_R69_OFFICIAL_CVP_AIS_MONTHLY_AUDIT"
    if control["source_sha256"]!=sha256(PATH.read_bytes()).hexdigest():
        raise ValueError("Official source hash changed since R6.9")
    counts=Counter()
    date_bad=0
    total_years=Counter()
    with zipfile.ZipFile(PATH) as z:
        strings=[]
        with z.open("xl/sharedStrings.xml") as fp:
            for _,element in ET.iterparse(fp,events=("end",)):
                if element.tag.endswith("}si"):
                    strings.append("".join(v.text or "" for v in element.iter()
                                           if v.tag.endswith("}t")))
                    element.clear()
        with z.open("xl/worksheets/sheet1.xml") as fp:
            for _,row in ET.iterparse(fp,events=("end",)):
                if not row.tag.endswith("}row"):continue
                if row.attrib.get("r")=="1":row.clear();continue
                vals={}
                for c in row.findall("m:c",NS):
                    pos=re.match(r"[A-Z]+",c.attrib.get("r",""))
                    if pos is None or pos.group(0) not in ("A","B","D"):continue
                    v=c.find("m:v",NS)
                    s=v.text if v is not None else None
                    if c.attrib.get("t")=="s" and s is not None:
                        s=strings[int(s)]
                    vals[pos.group(0)]=s
                if (vals.get("B") or "").strip().casefold()!="fortaleza":
                    row.clear();continue
                try:
                    d=datetime(1899,12,30)+timedelta(days=float(vals.get("D")))
                except (TypeError,ValueError,OverflowError):
                    date_bad+=1;row.clear();continue
                if d.year not in YEARS:
                    row.clear();continue
                a=re.sub(r"\s+"," ",(vals.get("A") or "").strip()).upper()
                counts[(d.strftime("%Y-%m-%d"),a)]+=1
                total_years[d.year]+=1
                row.clear()
    if date_bad or dict(total_years)!=OFFICIAL:
        raise ValueError(f"Missing dates or annual mismatches: {date_bad}, {dict(total_years)}")
    old={(x["month"],x["ais"]):int(x["cvp"])
         for x in control["monthly_ais_rows"] if x["month"][:4] in ("2023","2024","2025")}
    derived=Counter()
    for (day,ais),num in counts.items():
        derived[(day[:7],ais)]+=num
    if dict(old)!=dict(derived):
        mismatch=[(k,old.get(k),derived.get(k)) for k in set(old)|set(derived)
                  if old.get(k)!=derived.get(k)]
        raise ValueError(f"Day/month aggregation mismatch: {mismatch[:10]}")
    output={
        "schema":"crtf-r610-official-cvp-day-ais-aggregate-v1",
        "source_file_name":PATH.name,
        "source_sha256":control["source_sha256"],
        "year_totals":{str(k):v for k,v in total_years.items()},
        "daily_rows":[{"day":d,"ais":a,"n":int(n)}
                      for (d,a),n in sorted(counts.items())],
        "failed_dates":0,
        "checked_against_all_monthly_ais_rows":True,
        "no_individual_data":True,
        "2026_2027_excluded":True,
        "not_a_geocoded_bairro_source":True,
    }
    if save:
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(output,ensure_ascii=False,indent=2),encoding="utf8")
    return output


if __name__=="__main__":
    data=aggregate()
    print(json.dumps({"years":data["year_totals"],
                      "days_x_ais":len(data["daily_rows"]),
                      "reconciled":data["checked_against_all_monthly_ais_rows"],
                      "file":str(OUT)},ensure_ascii=False))
