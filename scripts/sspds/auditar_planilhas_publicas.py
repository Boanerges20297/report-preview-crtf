"""Auditoria de contagens oficiais SSPDS (CVLI vítimas / CVP ocorrências).

Lê exclusivamente A, B e D do detalhamento público 2009-2025 em XLSX,
sem imprimir, copiar ou exportar registros pessoais. O arquivo é XLSX
comprimido; sua leitura é feita por iterparse da planilha XML com consumo
constante de memória. Nenhum dado individual é escrito em saída.

ESSENCIAL: planilhas oficiais NÃO têm id_evento nem latitude/longitude.
NÃO usar como evento georreferenciado de treinamento CRTF; servem
somente como controle externo de contagens e cobertura.
"""
from __future__ import annotations
from collections import Counter
from datetime import date, datetime, timedelta
from hashlib import sha256
import json
from pathlib import Path
import re
from zipfile import ZipFile
from xml.etree import ElementTree as ET

ROOT=Path(__file__).resolve().parents[2]
PUBLIC=ROOT/"data/raw/sspds_publicacoes"
REPORT=ROOT/"data/runtime/research/sspds_publica_cvli_cvp_2009_2025.json"
N="{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
FILES={
  "CVLI":("CVLI_2009_a_2025.xlsx","https://www.ce.gov.br/sspds/wp-content/uploads/sites/66/2026/01/CVLI_2009-a-2025.xlsx"),
  "CVP":("CVP_2009_a_2025.xlsx","https://www.ce.gov.br/sspds/wp-content/uploads/sites/66/2026/01/CVP_2009-a-2025.xlsx"),
}


def excel_day(v):
    if v is None or not str(v).strip():
        return None
    raw=str(v).strip()
    try:
        num=float(raw)
        if not 1<=num<100000:
            return None
        return date(1899,12,30)+timedelta(days=int(num))
    except ValueError:
        pass
    for pattern in ("%d/%m/%Y","%Y-%m-%d","%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(raw,pattern).date()
        except ValueError:
            pass
    return None


def shared_strings(z):
    if "xl/sharedStrings.xml" not in z.namelist():
        return []
    strings=[]
    with z.open("xl/sharedStrings.xml") as data:
        for _,el in ET.iterparse(data,events=("end",)):
            if el.tag==N+"si":
                strings.append("".join(x.text or "" for x in el.iter(N+"t")))
                el.clear()
    return strings


def sheet_rows(z,s):
    with z.open("xl/worksheets/sheet1.xml") as data:
        for _,row in ET.iterparse(data,events=("end",)):
            if row.tag!=N+"row":
                continue
            fields={}
            for cell in row.findall(N+"c"):
                ref=cell.get("r","")
                col=re.match(r"^[A-Z]+",ref)
                if col is None or col.group() not in ("A","B","D"):
                    continue
                raw=cell.find(N+"v")
                text=raw.text if raw is not None else None
                if cell.get("t")=="s" and text is not None:
                    text=s[int(text)]
                elif cell.get("t")=="inlineStr":
                    el=cell.find(N+"is")
                    text="".join(x.text or "" for x in el.iter(N+"t")) if el is not None else None
                fields[col.group()]=text
            yield fields
            row.clear()


def count_file(file:Path,category:str,source_url:str):
    raw_digest=sha256(file.read_bytes()).hexdigest()
    if not file.is_file() or not file.name.lower().endswith(".xlsx"):
        raise ValueError("Expected official XLSX source")
    total=0
    invalid=0
    years=Counter()
    fortaleza=Counter()
    months=Counter()
    fortaleza_months=Counter()
    no_municipality=0
    with ZipFile(file) as z:
        strings=shared_strings(z)
        iterator=sheet_rows(z,strings)
        header=next(iterator,{})
        city_col="A" if category=="CVLI" else "B"
        if header.get(city_col,"").strip().lower() not in ("município","municipio") or \
           header.get("D","").strip().lower()!="data":
            raise ValueError(f"Official spreadsheet columns changed for {category}: fail closed")
        for fields in iterator:
            if not any(fields.values()):
                continue
            when=excel_day(fields.get("D"))
            if when is None or not 2009<=when.year<=2025:
                invalid+=1
                continue
            city=(fields.get(city_col) or "").strip().casefold()
            if not city:
                no_municipality+=1
            total+=1
            years[str(when.year)]+=1
            months[when.strftime("%Y-%m")]+=1
            if city=="fortaleza":
                fortaleza[str(when.year)]+=1
                fortaleza_months[when.strftime("%Y-%m")]+=1
    return {
      "source_url":source_url,
      "source_sha256":raw_digest,
      "category":category,
      "unit":"vítimas" if category=="CVLI" else "ocorrências",
      "all_ceara_total":total,
      "all_ceara_years":dict(sorted(years.items())),
      "fortaleza_years":dict(sorted(fortaleza.items())),
      "all_ceara_months":dict(sorted(months.items())),
      "fortaleza_months":dict(sorted(fortaleza_months.items())),
      "invalid_or_outside_period_rows":invalid,
      "rows_without_municipality":no_municipality,
      "contains_coordinates":False,
      "contains_official_event_ids":False,
    }


def audit(base=PUBLIC, *,save=False,destination=REPORT):
    output={}
    for category,(filename,url) in FILES.items():
        item=Path(base)/filename
        if not item.is_file():
            raise FileNotFoundError(f"Official {category} file missing: {item}")
        output[category]=count_file(item,category,url)
    report={
      "source":"Public SSPDS detailed indicators, 2009-2025",
      "observed_categories":output,
      "role":"Only monthly municipality official controls for source coverage; not geospatial events",
      "status":"COUNTS_AUDITED_NO_MYSQL_MODIFICATION",
    }
    if save:
        dest=Path(destination)
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    return report


if __name__=="__main__":
    x=audit(save=True)
    for k,v in x["observed_categories"].items():
        print(k,"UNIT",v["unit"],"CEARA 2022-25",
              {y:v["all_ceara_years"].get(y) for y in ("2022","2023","2024","2025")},
              "FORTALEZA 2022-25",
              {y:v["fortaleza_years"].get(y) for y in ("2022","2023","2024","2025")},
              "INVALID",v["invalid_or_outside_period_rows"],flush=True)
