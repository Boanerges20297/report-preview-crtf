"""R6.15 Belém replication feasibility audit: ONLY anonymous aggregates.

Investigates whether Fortaleza's raw datasets can support Pred2Town's
crime-type monthly features. Nothing is trained, plotted or deployed.
Source completeness cannot be inferred from existence of records; the
current Status mirror is NOT an SSPDS-verified 34-type longitudinal panel.
Never print incident-level rows, coordinates, names or other identifiers.
"""
from __future__ import annotations
from collections import Counter
from pathlib import Path
import hashlib
import json
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
ENRICHED=ROOT/"data/raw/dados_status_ocorrencias_gerais_ENRIQUECIDO.csv"
VERIFIED=ROOT/"data/raw/sspds_cvli_cvp_verificados.csv"
OUT=ROOT/"data/runtime/research/r615_belem_feature_feasibility.json"


def norm(x):
    return " ".join(str(x).strip().upper().split())


def profile(*,save=True):
    cols=("cidade","data","tipo","tipo_evento","nature","bairro",
          "latitude","longitude","name","id_evento")
    df=pd.read_csv(ENRICHED,low_memory=False,usecols=list(cols))
    year=pd.to_datetime(df.data,errors="coerce").dt.year
    city=df.cidade.fillna("").astype(str).str.strip().str.upper()
    fortified=df.loc[city.eq("FORTALEZA")&year.isin((2023,2024,2025)),:].copy()
    fortified["year"]=year.loc[fortified.index]
    generic=pd.read_csv(VERIFIED,low_memory=False,usecols=[
      "cidade","data","tipo","bairro","proveniencia"])
    verified=generic.loc[generic.cidade.fillna("").str.upper().eq("FORTALEZA")&
               generic.data.fillna("").astype(str).str[:4].isin(("2023","2024","2025"))]
    grouped_year=fortified.groupby("year").size().to_dict()
    categories=fortified.tipo_evento.fillna("").astype(str).map(norm)
    nature=fortified.nature.fillna("").astype(str).map(norm)
    group=fortified.tipo.fillna("").astype(str).map(norm)
    # Print no location-by-time nor types-by-location counts, only city aggregates.
    top=categories.value_counts().head(28)
    by_year={
      str(y):{
          "total":int(n),
          "non_empty_bairro_fraction":round(float(
            fortified.loc[fortified.year==y,"bairro"].notna().mean()),4),
          "non_empty_type_fraction":round(float(
            fortified.loc[fortified.year==y,"tipo_evento"].notna().mean()),4),
          "unique_labels":int(categories.loc[fortified.year==y].nunique()),
          "unique_natures":int(nature.loc[fortified.year==y].nunique()),
      } for y,n in sorted(grouped_year.items())
    }
    doc={
      "schema":"CRTF_R615_BELEM_FEATURE_FEASIBILITY_V1",
      "source":"Local mirror data/raw/dados_status_ocorrencias_gerais_ENRIQUECIDO.csv",
      "source_sha256":hashlib.sha256(ENRICHED.read_bytes()).hexdigest(),
      "verified_source_sha256":hashlib.sha256(VERIFIED.read_bytes()).hexdigest(),
      "source_n_total":int(len(df)),
      "fortaleza_2023_2025_n":int(len(fortified)),
      "city_annual_rows":by_year,
      "fortaleza_3year_tipo_group":{
         k:int(v) for k,v in group.value_counts().to_dict().items()},
      "fortaleza_3year_top_type_evento_citywide":{
         k:int(v) for k,v in top.items() if k and k not in ("NAN","NONE")},
      "fortaleza_unique_tipo_evento":int(categories.nunique()),
      "fortaleza_unique_nature":int(nature.nunique()),
      "verified_sspds_2023_2025_total":int(len(verified)),
      "verified_sspds_tipo_groups":{
         k:int(v) for k,v in verified.tipo.value_counts().to_dict().items()},
      "fortaleza_bairro_total_missing":int(fortified.bairro.isna().sum()),
      "year_completeness_against_official_sspds_34crime_catalog":"UNVERIFIED",
      "safe_to_use_zero_for_missing_types_or_months":False,
      "can_reproduce_original_34_features":False,
      "belem_reference":{
          "paper":"Ribeiro et al., Prediction of Homicides in Urban Centers",
          "paper_url":"https://arxiv.org/abs/2008.06979",
          "reference_34_crime_features":True,
          "reference_outcome":"next month homicide presence by neighbourhood",
          "reference_random_stratified_split":"70% training 30% test (years mixed)",
          "reference_accuracy_reported":0.76,
          "reference_2016_2018_vs_2016_2019_publication_date_range_discrepancy":True,
      },
      "no_fit_or_test_set_used":True,
      "2027_blind_holdout_unread":True,
      "no_incident_records_exported":True,
    }
    if save:
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(doc,ensure_ascii=False,indent=2),encoding="utf8")
    return doc


if __name__=="__main__":
    r=profile()
    print(json.dumps({
       "city_rows":r["source_n_total"],
       "fortaleza_2023_25":r["fortaleza_2023_2025_n"],
       "years":r["city_annual_rows"],
       "tipo":r["fortaleza_3year_tipo_group"],
       "labels":r["fortaleza_unique_tipo_evento"],
       "top_event_types":r["fortaleza_3year_top_type_evento_citywide"],
       "verified":r["verified_sspds_tipo_groups"],
       "original_34_features_certified":r["can_reproduce_original_34_features"]
       },ensure_ascii=False))
