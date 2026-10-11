"""R6.19 input audit 2025/2026; aggregates only, no SQL or identity export."""
from pathlib import Path
import json
import pandas as pd
from collections import Counter
R=Path(__file__).resolve().parents[1]
files=[R/"data/raw/sspds_cvli_cvp_verificados.csv",
       R/"data/raw/dados_status_ocorrencias_gerais_ENRIQUECIDO.csv"]
for f in files:
    head=pd.read_csv(f,nrows=2,low_memory=False)
    fields=list(head.columns)
    timefield=next((c for c in ("data","data_ocorrencia","crimeDate","data_fato","date") if c in fields),None)
    cityfield=next((c for c in ("cidade","municipio","city","municipality") if c in fields),None)
    typefield=next((c for c in ("tipo","tipo_evento","crime_type") if c in fields),None)
    print(json.dumps({"file":f.name,"columns":fields[:40],
       "temporal_field":timefield,"city_field":cityfield,"type_field":typefield},ensure_ascii=False),flush=True)
    select=[c for c in [timefield,cityfield,typefield,"lat","lon","latitude","longitude","bairro","proveniencia"] if c is not None and c in fields]
    d=pd.read_csv(f,low_memory=False,usecols=list(dict.fromkeys(select)))
    days=pd.to_datetime(d[timefield],errors="coerce")
    mask=(days.dt.year.isin((2025,2026))) & (
        d[cityfield].fillna("").astype(str).str.upper().str.strip().eq("FORTALEZA") if cityfield else True)
    subset=d.loc[mask].copy()
    subset["year"]=days.loc[mask].dt.year
    subset["month"]=days.loc[mask].dt.to_period("M").astype(str)
    types=subset[typefield].fillna("EMPTY").astype(str).str.upper() if typefield else pd.Series(["ALL"]*len(subset))
    if typefield:subset["group"]=types
    print(json.dumps({"file":f.name,"2025_26_total":len(subset),
      "years":{str(k):int(v) for k,v in subset.year.value_counts().sort_index().items()},
      "by_year_group":{str(y):{str(k):int(v) for k,v in chunk["group"].value_counts().head(12).items()}
             for y,chunk in subset.groupby("year")} if typefield else {},
      "monthly_groups":{str(m):{str(k):int(v) for k,v in chunk["group"].value_counts().head(7).items()}
             for m,chunk in subset.groupby("month")},
      "has_geo":sum(x in fields for x in ("lat","lon","latitude","longitude")),
      "latest_data_month":max(subset.month,default=None)
      },ensure_ascii=False),flush=True)
base=R/"data/raw/status_direto/fontes"
for category in ("CVLI","CVP"):
    path=base/category
    files=sorted(path.glob("2026-*.meta.json")) if path.exists() else []
    print(json.dumps({"2026_status_api_category":category,"local_month_meta_count":len(files)}))
