"""List Fortaleza/Capital scenario names safely and discover ALL CRIMES menu alias."""
import json,sys
from pathlib import Path
from dotenv import load_dotenv
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
load_dotenv(HERE/".env");load_dotenv(ROOT.parent/"dados"/"_status"/".env",override=False)
sys.path.insert(0,str(HERE))
from status_api import Client,authenticate,normalized
def run():
 c=Client(authenticate())
 envs=c.catalog("/environment")
 print(json.dumps({"environment_names":[{"id":e.get("id"),"name":e.get("name")}
                       for e in envs]},ensure_ascii=False),flush=True)
 for e in envs:
  if normalized(str(e.get("name",""))).strip() not in ("FORTALEZA","CAPITAL LESTE","CAPITAL OESTE"):continue
  vals=[];page=0
  while True:
   d=c.call("GET","/scenario",params={"environment":e["id"],"page":page,"size":100})
   vals += d["content"]
   if d["last"]:break
   page+=1
  print(json.dumps({"environment":e["name"],"scenarios":[
    {"id":x.get("id"),"name":x.get("name")} for x in vals]},ensure_ascii=False),flush=True)
if __name__=="__main__":run()
