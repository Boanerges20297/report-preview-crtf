"""R6.21 SSP-SP 2024 detailed workbook FULL traversal, privacy-preserving aggregates.

Read only the official public XLSX locally. No external mirrors, MySQL,
no export of BO IDs, people, addresses, coordinates or neighborhood risks.
Technical metropolitan coarse bounding-box is a QA screen, not official polygon.
No trained risk model.
"""
from __future__ import annotations
import collections,datetime,hashlib,json,re,unicodedata,zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/"data/raw/sspds_sp_publico/SPDadosCriminais_2024.xlsx"
OUTPUT=ROOT/"data/runtime/research/r621_sp2024_original_quality_audit.json"
NS="{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
FIELDS={
    "municipio":"D","bo":"E","ano_bo":"F","data_registro":"G",
    "data_ocorrencia":"H","bairro":"L","latitude":"O","longitude":"P",
    "rubrica":"U","conduta":"V","natureza_apurada":"W",
    "mes_estatistica":"X","ano_estatistica":"Y",
}
COLS=set(FIELDS.values())
def normalize(text):
    return "".join(x for x in unicodedata.normalize("NFD",str(text or "").upper())
                   if not unicodedata.combining(x)).strip()
def to_coordinate(value):
    if value is None:return None
    try:return float(str(value).replace(",","."))
    except (ValueError,TypeError):return None
def parse_qualifiers(row, strings):
    result={}
    for cell in row:
        if cell.tag!=NS+"c":continue
        col=re.match(r"^[A-Z]+",cell.attrib.get("r",""))
        if not col or col.group() not in COLS:continue
        v=cell.find(NS+"v")
        value=(v.text if v is not None else None)
        if cell.attrib.get("t")=="s" and value is not None:
            value=strings[int(value)]
        elif cell.attrib.get("t")=="inlineStr":
            value="".join(e.text or "" for e in cell.iter() if e.tag==NS+"t")
        result[col.group()]=value
    return result

def all_strings(z):
    values=[]
    with z.open("xl/sharedStrings.xml") as stream:
        for _,elm in ET.iterparse(stream,events=("end",)):
            if elm.tag==NS+"si":
                values.append("".join(n.text or "" for n in elm.iter() if n.tag==NS+"t"))
                elm.clear()
    print(json.dumps({"phase":"shared_strings_loaded",
        "string_count":len(values)}),flush=True)
    return values

def scan(max_rows=None):
    if SOURCE.stat().st_size!=197574881:
        raise ValueError("Source byte size mismatch, abort QA")
    hist=collections.Counter()
    sheets=[]
    rubrics=collections.Counter()
    applied=collections.Counter()
    monthly=collections.Counter()
    missing=collections.Counter()
    seen_ids=set()
    with zipfile.ZipFile(SOURCE) as z:
        strings=all_strings(z)
        names=[x for x in z.namelist() if re.fullmatch(r"xl/worksheets/sheet\d+\.xml",x)]
        for name in sorted(names):
            if name.endswith("sheet1.xml"):continue
            count=0
            selected=0
            with z.open(name) as fp:
                for _,elem in ET.iterparse(fp,events=("end",)):
                    if elem.tag!=NS+"row":continue
                    if elem.attrib.get("r")=="1":
                        elem.clear();continue
                    count+=1
                    vals=parse_qualifiers(elem,strings)
                    city=normalize(vals.get("D"))
                    if city in ("SAO PAULO","S. PAULO"):
                        selected+=1
                        hist["capital_total_rows"]+=1
                        year=str(vals.get("Y") or "")
                        hist["capital_estatistica_2024" if year=="2024" else "capital_other_estatistica_year"]+=1
                        bairro=normalize(vals.get("L"))
                        if not bairro or bairro in ("NAO INFORMADO","IGNORADO","S/ INF.","NULL"):
                            missing["bairro_missing"]+=1
                        else:hist["bairro_present"]+=1
                        lat=to_coordinate(vals.get("O"))
                        lon=to_coordinate(vals.get("P"))
                        if lat is None or lon is None or (lat==0 and lon==0):
                            missing["coords_missing_or_zero"]+=1
                        else:
                            hist["coords_numbers_present"]+=1
                            # Loose bounding box around São Paulo city, NOT official municipality polygon.
                            if -24.2<lat<-23.2 and -47.1<lon<-46.1:
                                hist["coords_plausible_CAPITAL_COARSE_BOX"]+=1
                            else:missing["coords_out_of_coarse_box"]+=1
                        rubric=normalize(vals.get("U"))
                        nature=normalize(vals.get("W"))
                        applied[rubric]+=1
                        rubrics[nature]+=1
                        if "ROUBO" in rubric or "ROUBO" in nature:
                            hist["rubric_or_nature_contains_ROUBO"]+=1
                        if "HOMICIDIO" in rubric or "LATROCINIO" in rubric or "HOMICIDIO" in nature or "LATROCINIO" in nature:
                            hist["homicide_like_label_NOT_DEDUP_NOT_VICTIM"]+=1
                        if "FURTO" in rubric or "FURTO" in nature:
                            hist["rubric_or_nature_contains_FURTO"]+=1
                        k=(str(vals.get("E") or ""),str(vals.get("F") or ""))
                        if all(k):
                            # Hash not exported; in-memory uniqueness only.
                            digest=hashlib.blake2b(("|".join(k)).encode("utf-8"),digest_size=16).digest()
                            if digest in seen_ids:
                                hist["capital_repeated_bo_identifier_rows"]+=1
                            else:seen_ids.add(digest)
                        else:missing["bo_identifier_missing"]+=1
                        month=str(vals.get("X") or "")
                        monthly[month]+=1
                    elem.clear()
                    if count%100000==0:
                        print(json.dumps({"phase":"sheet_rows",
                           "sheet":name,"rows_read":count,
                           "capital_rows_this_sheet":selected}),flush=True)
                    if max_rows is not None and count>=max_rows:break
            sheets.append({"sheet":name,"rows_examined":count,
               "capital_rows":selected,"early_sample":bool(max_rows)})
    audit={
        "schema":"CRTF_R621_SSP_SP_ORIGINAL_2024_COVERAGE_AND_SCHEMA_V1",
        "source_file":SOURCE.name,"source_size_bytes":SOURCE.stat().st_size,
        "scope":"Municipio Sao Paulo only, 2024 official XLSX by publication file",
        "sampled":max_rows is not None,
        "method":"Read each XML row from official XLSX and aggregate only",
        "sheets":sheets,"capital_aggregate":dict(hist),
        "missingness":dict(missing),
        "top_rubricas":applied.most_common(25),
        "top_naturezas_apuradas":rubrics.most_common(15),
        "mes_estatistica_counts":dict(sorted(monthly.items())),
        "not_validated_against_official_city_indicator":True,
        "not_equivalent_to_CVLI_victims":True,
        "not_deduped_as_occurrences":True,
        "does_not_export_BO_ids_or_coordinates_or_neighborhood_counts":True,
        "no_SSP_SP_2025_2026_data_used":True,
        "no_Ceara_MYSQL_or_2027B1":True,
    }
    if max_rows is None:
        OUTPUT.parent.mkdir(parents=True,exist_ok=True)
        OUTPUT.write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(audit,ensure_ascii=False),flush=True)
    return audit
if __name__=="__main__":
    import sys
    sample=int(sys.argv[1]) if len(sys.argv)>1 else None
    scan(sample)
