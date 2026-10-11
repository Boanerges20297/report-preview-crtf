"""R6.22 — SSP-SP original 2025 schema-aware full quality scan.

Safely reads a public XLSX locally, aggregates indicators for Sao Paulo
municipality ONLY. No BO numbers, addresses, names, precise coordinates,
neighborhood-level counts, or row details are exported. All spreadsheet
columns discovered by their header names, not fixed A/B/... positions.
No mixing with Ceara, no API calls, no training.
"""
from __future__ import annotations
import collections,datetime,hashlib,json,math,re,unicodedata,zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT=Path(__file__).resolve().parents[2]
SOURCE=ROOT/"data/raw/sspds_sp_publico/SPDadosCriminais_2025.xlsx"
OUT=ROOT/"data/runtime/research/r622_sp2025_capital_source_quality.json"
SOURCE_SHA="4ab5b40229d245a0f50b65e74ea9e9b7750bbdb3bff7b02d961d78b9c4143d8c"
NS="{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
REQUIRED=("NOME_MUNICIPIO","DATA_OCORRENCIA_BO","DATA_REGISTRO",
          "BAIRRO","LATITUDE","LONGITUDE","RUBRICA","DESCR_CONDUTA",
          "NUM_BO","ANO_BO","MES_ESTATISTICA","ANO_ESTATISTICA")
CITY_NAMES={"S.PAULO","SAO PAULO","SÃO PAULO","S PAULO"}
LABEL_FIELDS=("RUBRICA","DESCR_CONDUTA","NATUREZA_APURADA")

def normalize(x):
    return "".join(t for t in unicodedata.normalize("NFKD",str(x or "").upper().strip())
                   if not unicodedata.combining(t))

def cell_value(c):
    if c is None:return None
    v=c.find(NS+"v")
    if v is not None and v.text is not None:return v.text
    if c.attrib.get("t")=="inlineStr":
        return "".join(x.text or "" for x in c.iter() if x.tag==NS+"t")
    return None

def decode(cell,dictionary):
    v=cell_value(cell)
    if v is None:return None
    if cell is not None and cell.attrib.get("t")=="s":
        return dictionary.get(int(v),f"[SHARED_ID:{v}]")
    return v

def valid_coord(c):
    if c is None or c.attrib.get("t")=="s":return None
    val=cell_value(c)
    try:
        n=float(val)
        return n if math.isfinite(n) else None
    except (TypeError,ValueError):return None

def indexed_cells(row,wanted_cols):
    return {re.match(r"[A-Z]+",c.attrib.get("r","")).group():c for c in row.findall(NS+"c")
            if re.match(r"[A-Z]+",c.attrib.get("r",""))
            and re.match(r"[A-Z]+",c.attrib.get("r","")).group() in wanted_cols}

def shared_dictionary(z):
    # Loading all strings would be memory-heavy and unsafe. Capture
    # only potential city names and month/year numerals; label IDs
    # actually used in the target city are decoded in a second pass.
    relevant={}
    city_ids=set()
    with z.open("xl/sharedStrings.xml") as fp:
        i=0
        for _,e in ET.iterparse(fp,events=("end",)):
            if e.tag==NS+"si":
                s="".join(n.text or "" for n in e.iter() if n.tag==NS+"t")
                key=normalize(s)
                if key in {normalize(x) for x in CITY_NAMES}:
                    city_ids.add(str(i)); relevant[i]=s
                elif re.fullmatch(r"(?:202[0-9]|20[12][0-9]|[1-9]|1[0-2])",s.strip()):
                    relevant[i]=s.strip()
                i+=1
                e.clear()
    if not city_ids:raise ValueError("Sao Paulo city not indexed in 2025 file")
    return city_ids,relevant,i

def source_headers(z,dictionary):
    headers=[]
    for name in ("xl/worksheets/sheet2.xml","xl/worksheets/sheet3.xml"):
        with z.open(name) as f:
            for _,row in ET.iterparse(f,events=("end",)):
                if row.tag!=NS+"row":continue
                if row.attrib.get("r")!="1":raise ValueError("Missing header row")
                mapping={}
                for cell in row.findall(NS+"c"):
                    label=decode(cell,dictionary)
                    # labels IDs must be found via prior targeted mapping
                    mapping[label]=re.match(r"[A-Z]+",cell.attrib["r"]).group()
                if not all(x in mapping for x in REQUIRED):
                    raise ValueError("Unexpected schema "+str(sorted(mapping)))
                headers.append((name,mapping))
                break
    if headers[0][1]!=headers[1][1]:
        raise ValueError("Sheets have incompatible schemas")
    return headers

def resolve_names(z,ids):
    lookup={}
    with z.open("xl/sharedStrings.xml") as fp:
        i=0
        for _,e in ET.iterparse(fp,events=("end",)):
            if e.tag==NS+"si":
                if i in ids:
                    lookup[i]="".join(n.text or "" for n in e.iter() if n.tag==NS+"t")
                i+=1;e.clear()
                if len(lookup)==len(ids):break
    return lookup

def run(save=True):
    if SOURCE.stat().st_size!=195899014:raise ValueError("Source incomplete")
    if hashlib.sha256(SOURCE.read_bytes()).hexdigest()!=SOURCE_SHA:
        raise ValueError("Source SHA mismatch")
    with zipfile.ZipFile(SOURCE) as z:
        # First retrieve first-row header IDs without loading row payload.
        hi=set()
        for name in ("xl/worksheets/sheet2.xml","xl/worksheets/sheet3.xml"):
            with z.open(name) as fp:
                for _,r in ET.iterparse(fp,events=("end",)):
                    if r.tag!=NS+"row":continue
                    for c in r.findall(NS+"c"):
                        v=cell_value(c)
                        if c.attrib.get("t")=="s" and v and v.isdigit():
                            hi.add(int(v))
                    break
        # Read needed header strings first using a short streaming pass.
        hdict=resolve_names(z,hi)
        city_ids,lowmap,nstrings=shared_dictionary(z)
        schema=source_headers(z,hdict)
        agg=collections.Counter()
        monthstat=collections.Counter()
        yearstat=collections.Counter()
        occurrence_month=collections.Counter()
        nature_codes=collections.Counter()
        conduct_codes=collections.Counter()
        seen_ids=set()
        per_sheet=[]
        for sn,header in schema:
            wanted={header[n] for n in REQUIRED}
            sheetcount=0;citycount=0
            with z.open(sn) as f:
                it=ET.iterparse(f,events=("start","end"))
                _,xmlroot=next(it)
                for ev,row in it:
                    if ev!="end" or row.tag!=NS+"row":continue
                    if row.attrib.get("r")=="1":row.clear();continue
                    sheetcount+=1
                    cells=indexed_cells(row,wanted)
                    city=cells.get(header["NOME_MUNICIPIO"])
                    cv=cell_value(city)
                    is_city=(city is not None and
                             ((city.attrib.get("t")=="s" and cv in city_ids)
                              or (city.attrib.get("t")!="s" and normalize(cv) in {normalize(x) for x in CITY_NAMES})))
                    if not is_city:
                        row.clear()
                        if sheetcount%150000==0:xmlroot.clear()
                        continue
                    citycount+=1
                    agg["city_rows"]+=1
                    b=cell_value(cells.get(header["BAIRRO"]))
                    if b:agg["bairro_nonempty_cell"]+=1
                    else:agg["bairro_blank"]+=1
                    la=valid_coord(cells.get(header["LATITUDE"]))
                    lo=valid_coord(cells.get(header["LONGITUDE"]))
                    if la is not None and lo is not None:
                        agg["geo_numeric"]+=1
                        if -24.2<=la<=-23.2 and -47.15<=lo<=-46.1:
                            agg["geo_conservative_SP_metro_bbox"]+=1
                        else:agg["geo_outside_conservative_box"]+=1
                    else:agg["geo_missing_or_non_numeric"]+=1
                    d=cell_value(cells.get(header["DATA_OCORRENCIA_BO"]))
                    if d:agg["occurrence_date_nonempty"]+=1
                    else:agg["occurrence_date_blank"]+=1
                    if d:
                        occ_cell=cells.get(header["DATA_OCORRENCIA_BO"])
                        if occ_cell.attrib.get("t")!="s":
                            try:
                                day=datetime.datetime(1899,12,30)+datetime.timedelta(days=float(d))
                                occurrence_month[day.strftime("%Y-%m")]+=1
                                agg["occurrence_date_serial_parsed"]+=1
                            except (TypeError,ValueError,OverflowError):agg["occurrence_date_serial_failed"]+=1
                        else:agg["occurrence_date_shared_string"]+=1
                    reg=cell_value(cells.get(header["DATA_REGISTRO"]))
                    if reg:agg["registration_date_nonempty"]+=1
                    year=decode(cells.get(header["ANO_ESTATISTICA"]),lowmap)
                    month=decode(cells.get(header["MES_ESTATISTICA"]),lowmap)
                    if year:yearstat[str(year)]+=1
                    if month:monthstat[str(month)]+=1
                    for label,store in (("RUBRICA",nature_codes),("DESCR_CONDUTA",conduct_codes)):
                        c=cells.get(header[label])
                        v=cell_value(c)
                        if v:
                            if c.attrib.get("t")=="s":
                                store[int(v)]+=1
                            else:store[v]+=1
                    bo=cell_value(cells.get(header["NUM_BO"]))
                    ano=cell_value(cells.get(header["ANO_BO"]))
                    if bo and ano:
                        h=hashlib.blake2b(f"{bo}|{ano}".encode(),digest_size=12).digest()
                        if h in seen_ids:agg["repeated_BO_year_token_rows"]+=1
                        else:seen_ids.add(h)
                    else:agg["bo_or_year_blank"]+=1
                    row.clear()
                    if sheetcount%150000==0:
                        xmlroot.clear()
                        print(json.dumps({"sheet":sn,"rows_processed":sheetcount,
                             "city_rows_so_far":citycount}),flush=True)
            per_sheet.append({"sheet":sn,"total_rows":sheetcount,
                              "capital_rows":citycount})
        labels=resolve_names(z,{i for i in nature_codes if isinstance(i,int)} |
                            {i for i in conduct_codes if isinstance(i,int)})
        rubricas=collections.Counter()
        condutas=collections.Counter()
        for k,n in nature_codes.items():rubricas[labels.get(k,str(k))]+=n
        for k,n in conduct_codes.items():condutas[labels.get(k,str(k))]+=n
        result={
         "schema":"CRTF_R622_SSP_SP_2025_CAPITAL_SPATIAL_GATE_V1",
         "source_original":"SSP-SP SPDadosCriminais_2025.xlsx",
         "source_url":"https://www.ssp.sp.gov.br/assets/estatistica/transparencia/spDados/SPDadosCriminais_2025.xlsx",
         "source_sha256":SOURCE_SHA,"size_bytes":SOURCE.stat().st_size,
         "official_last_modified_http":"2026-06-30T12:53:42Z",
         "not_year_closed":False,
         "shared_dictionary_entries_scanned":nstrings,
         "columns_count":len(schema[0][1]),
         "schema_column_mapping":{x:y for x,y in schema[0][1].items()
                                   if x not in ("NUM_BO","LOGRADOURO","NUMERO_LOGRADOURO")},
         "per_sheet":per_sheet,
         "totals":dict(agg),
         "year_stat_counts":dict(sorted(yearstat.items())),
         "month_stat_counts":dict(sorted(monthstat.items())),
         "actual_occurrence_month_counts":dict(sorted(occurrence_month.items())),
         "top_rubricas":rubricas.most_common(22),
         "top_condutas":condutas.most_common(20),
         "geometry_method":"coarse metropolitan bbox QA only, official polygon not yet applied",
         "unique_BO_year_token_count_in_memory":len(seen_ids),
         "repeated_BO_rows_cannot_be_interpreted_as_duplicates_without_event_semantics":True,
         "contains_bairro_and_coordinates":True,
         "not_CVLI_victim_target_validated":True,
         "no_individual_records_or_spatial_risk_exported":True,
         "no_Ceara_MYSQL_or_GitHub_connector_used":True,
         "2027B1_not_read":True}
        if save:
            OUT.parent.mkdir(parents=True,exist_ok=True)
            OUT.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf8")
        print(json.dumps({
           "per_sheet":per_sheet,"totals":dict(agg),
           "yearstat":dict(yearstat),"monthstat":dict(sorted(monthstat.items())),
           "occ_month":dict(sorted(occurrence_month.items())),
           "top_rubricas":rubricas.most_common(18),
           "top_condutas":condutas.most_common(15),
           "saved":str(OUT.relative_to(ROOT))},ensure_ascii=False),flush=True)
        return result
if __name__=="__main__":run()
