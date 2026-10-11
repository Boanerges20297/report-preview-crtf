"""SSP-SP 2024 public-data quality gate, privacy-safe aggregation ONLY.

Read original untouched XLSX in OOXML streaming mode. Counts public
BO rows in municipality of Sao Paulo, presence/validity of coordinates,
date and rubrica; no personal data, precise points or BO IDs exported.
City literal is decoded from shared strings before row traversal.
Rows are counts of table records, not necessarily unique incidents/victims.
"""
from pathlib import Path
import re,json,zipfile,xml.etree.ElementTree as ET,collections,time,unicodedata,math
ROOT=Path(__file__).resolve().parents[2]
P=ROOT/"data/raw/sspds_sp_publico/SPDadosCriminais_2024.xlsx"
OUT=ROOT/"data/runtime/research/r621_sp2024_original_city_geo_audit.json"
N="{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
def norm(x):
 return "".join(c for c in unicodedata.normalize("NFKD",str(x or "").upper()) if not unicodedata.combining(c)).strip()
def city_shared_string_ids(z):
 indexes=set();highlights={}
 with z.open("xl/sharedStrings.xml") as f:
  i=0
  for _,elem in ET.iterparse(f,events=("end",)):
   if elem.tag.endswith("}si"):
    s="".join(el.text or "" for el in elem.iter() if el.tag.endswith("}t"))
    if norm(s) in ("SAO PAULO","S.PAULO"):indexes.add(str(i))
    i+=1;elem.clear()
 print(json.dumps({"found_city_shared_string_indices":len(indexes),
                  "shared_strings_scanned":i,"city_token_found":bool(indexes)}),flush=True)
 if not indexes:raise ValueError("City Sao Paulo not in dictionary")
 return indexes
def number(cell):
 if cell is None:return None
 val=cell.find(N+"v")
 if val is None or not val.text:return None
 if cell.attrib.get("t")=="s":return None
 try:
  raw=float(val.text)
  return raw if math.isfinite(raw) else None
 except (TypeError,ValueError):return None
def get_cell(row,col):
 for c in row.findall(N+"c"):
  if c.attrib.get("r","").rstrip("0123456789")==col:return c
 return None
def check():
 result={"schema":"R621_SP_SSP_ORIGINAL_2024_CAPITAL_GEO_GATE_V1",
         "path":str(P.relative_to(ROOT)),
         "source_type":"Official published SSP-SP criminal BO table 2024",
         "source_bytes":P.stat().st_size,
         "source_SHA256":"b58715efaf1128c971fc5113b5a856cbb29e3e09ece8706e2eec1827fbf10d26",
         "capital_SAO_PAULO_by_original_municipality_label":True,
         "has_official_neighborhood_boundaries_loaded":False,
         "no_personal_BO_numbers_or_precise_locations_exported":True,
         "records_are_not_verified_unique_crimes_or_victims":True}
 with zipfile.ZipFile(P) as z:
  city_ids=city_shared_string_ids(z)
  sheets=[f for f in z.namelist() if re.fullmatch(r"xl/worksheets/sheet[23]\.xml",f)]
  if len(sheets)!=2:raise ValueError("Unexpected split source")
  sheet_stats=[]
  for sheet in sheets:
   t=time.monotonic()
   co=collections.Counter()
   sample_nature_ids=collections.Counter()
   monthly=collections.Counter()
   n=0
   # parse large OOXML in streaming. Need city token in column D.
   with z.open(sheet) as f:
    it=ET.iterparse(f,events=("start","end"))
    event,root=next(it)
    for event,row in it:
     if event!="end" or not row.tag.endswith("}row"):continue
     row_num=int(row.get("r","0"))
     if row_num==1:
      row.clear();continue
     n+=1
     city=get_cell(row,"D")
     if city is None:
      co["city_missing"]+=1;row.clear();continue
     val=city.find(N+"v")
     if val is None or val.text not in city_ids:
      co["other_municipalities"]+=1
      row.clear();continue
     co["SP_city_rows"]+=1
     lat=number(get_cell(row,"O"))
     lon=number(get_cell(row,"P"))
     if lat is None or lon is None:co["geo_missing_or_non_numeric"]+=1
     else:
      co["geo_numeric"]+=1
      if -24.2<=lat<=-23.2 and -47.15<=lon<=-46.1:
       co["geo_within_conservative_metro_bbox"]+=1
      else:co["geo_outside_conservative_metro_bbox"]+=1
     date=get_cell(row,"H")
     dv=date.find(N+"v") if date is not None else None
     if dv is not None and dv.text:co["crime_date_present"]+=1
     else:co["crime_date_missing"]+=1
     bairro=get_cell(row,"L")
     bv=bairro.find(N+"v") if bairro is not None else None
     if bv is not None and bv.text:co["bairro_present"]+=1
     else:co["bairro_missing"]+=1
     nature=get_cell(row,"U")
     nv=nature.find(N+"v") if nature is not None else None
     if nv is not None and nv.text and nature.get("t")=="s":
      sample_nature_ids[nv.text]+=1
     else:co["nature_missing"]+=1
     for column in ("Y","X"):
      c=get_cell(row,column)
      v=c.find(N+"v") if c is not None else None
      if v is not None and v.text:
       if column=="Y":co["year_stat_present"]+=1
       else:co["month_stat_present"]+=1
     row.clear()
     if n%250000==0:
      root.clear()
      print(json.dumps({"sheet":sheet,"processed_rows":n,
                        "SP_city":co["SP_city_rows"],
                        "elapsed_s":round(time.monotonic()-t,1)}),flush=True)
   sheet_stats.append({"worksheet":sheet,"row_count":n,"aggregate":dict(co),
      "distinct_rubrica_sharedIDs":len(sample_nature_ids),
      "nature_categories_by_id_counts":dict(sample_nature_ids)})
   print(json.dumps({"sheet_done":sheet,"row_count":n,
      "city_count":co["SP_city_rows"],"geo_numeric":co["geo_numeric"],
      "time_s":round(time.monotonic()-t,1)}),flush=True)
 result["sheet_aggregates"]=sheet_stats
 # resolve only nature ID codes that appeared in capital municipality.
 z=zipfile.ZipFile(P)
 names={int(k) for sheet in sheet_stats for k in sheet["nature_categories_by_id_counts"]}
 categories={}
 if names:
  with z.open("xl/sharedStrings.xml") as f:
   i=0
   for _,elem in ET.iterparse(f,events=("end",)):
    if elem.tag.endswith("}si"):
     if i in names:categories[str(i)]="".join(el.text or "" for el in elem.iter() if el.tag.endswith("}t"))
     i+=1;elem.clear()
 result["nature_label_aggregate"]={}
 for sheet in sheet_stats:
  for id,n in sheet.pop("nature_categories_by_id_counts").items():
   label=categories.get(id,"[UNKNOWN_SHARED_STRING]")
   result["nature_label_aggregate"][label]=result["nature_label_aggregate"].get(label,0)+n
 result["nature_label_aggregate"]=dict(sorted(result["nature_label_aggregate"].items(),key=lambda x:-x[1]))
 totals=collections.Counter()
 for s in sheet_stats:totals.update(s["aggregate"])
 result["capital_totals"]=dict(totals)
 OUT.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf8")
 print(json.dumps({"capital_totals":result["capital_totals"],
  "nature_label_aggregate_top20":list(result["nature_label_aggregate"].items())[:20],
  "complete_and_saved":str(OUT.relative_to(ROOT))},ensure_ascii=True),flush=True)
if __name__=="__main__":check()
