"""STATUS all-crimes capability probe: count-only, no records persisted."""
from pathlib import Path
import json,sys
from dotenv import load_dotenv
H=Path(__file__).resolve().parent
R=H.parents[1]
load_dotenv(H/".env");load_dotenv(R.parent/"dados"/"_status"/".env",override=False)
sys.path.insert(0,str(H))
from status_api import Client,authenticate
def main():
 cl=Client(authenticate())
 rows=[]
 for yy,mm in [(2024,3),(2024,9),(2025,3)]:
  x=f"{yy}-{mm:02d}"
  for mode in ["all_no_type","all_null_type","all_empty_types","control_cvp"]:
   body={"dateFilter":{"beginDate":x+"-01",
          "endDate":x+("-31" if mm==3 else "-30")},"cityId":64}
   if mode=="all_null_type":body["eventTypesId"]=None
   if mode=="all_empty_types":body["eventTypesId"]=[]
   if mode=="control_cvp":body["eventTypesId"]=4042
   record={"period":x,"method":mode}
   try:
    p=cl.call("POST","/event/occurrences",
        params={"page":0,"size":1,"sort":"id,asc"},json=body)
    record["n"]=p.get("totalElements")
    record["fields"]=sorted((p.get("content") or [{}])[0].keys())
    record["page_shape_valid"]=isinstance(p.get("totalElements"),int)
   except Exception as e:
    record["error_type"]=type(e).__name__
    record["error"]=str(e)[:125]
   rows.append(record)
   print(json.dumps(record,ensure_ascii=False),flush=True)
 out=R/"data/runtime/research/status_direto/all_crimes_endpoint_probe.json"
 out.write_text(json.dumps({"schema":"CRTF_STATUS_ALL_CRIMES_NO_TYPE_QUERY_PROBE",
        "city_id":64,"periods":[2024,2025],"records":rows,
        "personal_data_persisted":False,"mysql_used":False,
        "year_2027_accessed":False},indent=2,ensure_ascii=False),encoding="utf8")
if __name__=="__main__":main()
