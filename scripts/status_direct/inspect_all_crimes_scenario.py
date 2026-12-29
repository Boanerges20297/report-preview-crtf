"""Catalog-only discovery of the official STATUS ALL CRIMES scenario.

Never invent a scenario by unioning unrelated event types. No records
fetched, and no credentials or personal information printed or persisted.
"""
from __future__ import annotations
import os,sys,json
from pathlib import Path
from dotenv import load_dotenv
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
load_dotenv(HERE/".env")
load_dotenv(ROOT.parent/"dados"/"_status"/".env",override=False)
sys.path.insert(0,str(HERE))
from status_api import Client,authenticate,normalized
def paged(client,path,params):
    out=[];page=0
    while True:
        p=client.call("GET",path,params={**params,"page":page,"size":100})
        if not isinstance(p,dict) or not isinstance(p.get("content"),list):
            raise ValueError("Scenario list not valid")
        out+=p["content"]
        if p.get("last"):return out
        page+=1
        if page>=30:raise ValueError("scenario discovery pages too many")
def run():
    c=Client(authenticate())
    environments=c.catalog("/environment")
    wanted={"FORTALEZA","CAPITAL LESTE","CAPITAL OESTE"}
    found=[]
    for e in environments:
        env=normalized(str(e.get("name",""))).strip()
        if env not in wanted:continue
        rows=paged(c,"/scenario",{"environment":e["id"]})
        for r in rows:
            name=normalized(str(r.get("name","")))
            if any(t in name for t in ("TODOS","CRIME","CRIMINAL","GERAL","OCORREN")):
                full=c.call("GET","/scenario/"+str(r["id"]))
                candidates=full.get("eventTypes") or []
                found.append({"environment":e["name"],"environment_id":e["id"],
                     "scenario_id":r["id"],"name":r["name"],
                     "type_count":len(candidates),
                     "source_ids":full.get("sources"),
                     "full":full})
    compact=[{k:v for k,v in s.items() if k!="full"} for s in found]
    print(json.dumps({"matches":compact,"count":len(compact)},
                ensure_ascii=False),flush=True)
    p=ROOT/"data/runtime/research/status_direto/scenario_all_crimes_candidates.json"
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps({"schema":"CRTF_STATUS_ALL_CRIMES_CANDIDATE_REVIEW_V1",
           "matches":compact,"source_only_api":True},indent=2,ensure_ascii=False),
           encoding="utf8")
if __name__=="__main__":run()
