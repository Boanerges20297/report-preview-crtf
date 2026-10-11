"""Read public 2024 SUPESP Wayback page HTML links, without downloading data.

A preserved archive HTML page can demonstrate that an XLSX link existed
at the time. It does not guarantee archived XLSX bytes themselves.
"""
from pathlib import Path
from urllib.parse import urljoin
from html.parser import HTMLParser
import json,re,requests
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/"data/runtime/research/r618_wayback_2024_excel_links.json"
PAGES={
    "2024-11-03":"https://web.archive.org/web/20241103132235id_/https://www.supesp.ce.gov.br/estatistica-sspds/",
    "2025-03-11":"https://web.archive.org/web/20250311092202id_/https://www.supesp.ce.gov.br/estatistica-sspds/",
}
class Parser(HTMLParser):
 def __init__(self):
    super().__init__();self.hrefs=[]
 def handle_starttag(self,tag,attrs):
    if tag!="a":return
    attrs=dict(attrs)
    if attrs.get("href"):self.hrefs.append(attrs["href"])
def investigate(arg):
 label,url=arg
 r=requests.get(url,timeout=35,headers={"User-Agent":"Mozilla/5.0"})
 entry={"capture":label,"url":url,"status":r.status_code,"bytes":len(r.content)}
 if r.status_code==200:
    hp=Parser();hp.feed(r.text)
    links=[urljoin(url,l) for l in hp.hrefs
       if re.search(r"\.(?:xlsx?|csv|ods)(?:[?#]|$)",l,re.I)]
    raw=[l for l in hp.hrefs if re.search(r"\.(?:xlsx?|csv|ods)(?:[?#]|$)",l,re.I)]
    entry["link_count"]=len(raw)
    entry["excel_links"]=list(dict.fromkeys(raw))[:120]
    entry["page_title"]=re.findall(r"<title[^>]*>(.*?)</title",r.text,re.I|re.S)[:1]
    entry["html_contains_2024"]="2024" in r.text
 else:entry["body_preview"]=r.text[:80]
 return entry
result=[]
for item in PAGES.items():
 try:x=investigate(item)
 except Exception as e:x={"capture":item[0],"error":str(e)[:180]}
 result.append(x)
 print(json.dumps(x,ensure_ascii=False),flush=True)
OUT.parent.mkdir(parents=True,exist_ok=True)
OUT.write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding="utf8")
