"""Clone API-only Python functions from local SSPDS Status connector.

Never copy .env, passwords, MySQL imports or database functions.
Captures SHA256 of source and vendored code for provenance.
"""
from __future__ import annotations
from pathlib import Path
from hashlib import sha256
import ast,json

ROOT=Path(__file__).resolve().parents[2]
SRC=ROOT.parent/"dados"/"_status"/"processar_dados_status_mysql.py"
DEST=ROOT/"scripts"/"status_direct"/"status_api.py"
SELECT={"Client","authenticate","months","normalized",
        "discover_crimes","build_occurrence_body"}
CONSTS={"ORIGIN","BASE","OIDC_KEY","CRIMINAL_SCENARIO"}

def run():
    content=SRC.read_text(encoding="utf8")
    sections=[]
    for node in ast.parse(content).body:
        if isinstance(node,(ast.FunctionDef,ast.ClassDef)) and node.name in SELECT:
            sections.append((node.lineno,ast.get_source_segment(content,node)))
        elif isinstance(node,ast.Assign) and all(
            isinstance(t,ast.Name) and t.id in CONSTS for t in node.targets):
            sections.append((node.lineno,ast.get_source_segment(content,node)))
    if len(sections)!=len(SELECT)+len(CONSTS):
        raise ValueError("Critical connector source changed. No unsafe partial clone.")
    header='''"""Vendored API-only clone from _status. NO MYSQL and NO CREDENTIALS.

Used by status_collector.py. Regenerate with vendor_connector.py.
"""
import argparse,calendar,json,os,time,requests,unicodedata
from datetime import date,timedelta
from pathlib import Path

'''
    output=header+"\n\n".join(t for _,t in sorted(sections))+"\n"
    ast.parse(output)
    DEST.parent.mkdir(parents=True,exist_ok=True)
    DEST.write_text(output,encoding="utf8")
    (DEST.parent/"connector_origin.json").write_text(
       json.dumps({
        "source_location":"Sibling local project dados/_status/processar_dados_status_mysql.py",
        "source_sha256":sha256(content.encode("utf8")).hexdigest(),
        "vendored_sha256":sha256(output.encode("utf8")).hexdigest(),
        "copied_symbols":sorted(SELECT),
        "no_database_writes_or_secrets_cloned":True,
        "constrained_purpose":"direct Status API to separate local research files",
        },ensure_ascii=False,indent=2),encoding="utf8")
    print(f"API CLONED: {DEST.relative_to(ROOT)}; {len(SELECT)} symbols; no MySQL; credentials not cloned")
if __name__=="__main__":run()
