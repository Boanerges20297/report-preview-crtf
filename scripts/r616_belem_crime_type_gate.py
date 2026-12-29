"""CRTF R6.16 — Belém feature quality gate, NO model training.

City-wide 2023–25 STATUS mirror vs official SSPDS CVP per month
and CVLI victim cohort by year. Category-month and municipality
diagnostics; bairro is used only to count mapping coverage, with NO
bairro-level counts or risk rankings exported.

Critical: a 0 in a mirror is NOT "no crime" when source coverage
is unproven. Source IDs cannot in general be collapsed for CVLI
victims; mirrored CVP unique-ID totals are diagnostic only.
"""
from __future__ import annotations
from collections import Counter
from pathlib import Path
import hashlib, json, sys, unicodedata
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.crtf.cvp_historical_crosswalk import norm

SRC=ROOT/"data/raw/dados_status_ocorrencias_gerais_ENRIQUECIDO.csv"
VERIFIED=ROOT/"data/raw/sspds_cvli_cvp_verificados.csv"
SSPDS_CVP=ROOT/"data/runtime/research/r69_official_cvp_AIS_months.json"
SHAPES=ROOT/"data/geography/fortaleza_bairros_oficiais.geojson"
OUT=ROOT/"data/runtime/research/r616_belem_crime_category_provenance_gate.json"
YEARS=(2023,2024,2025)
PERIODS=pd.period_range("2023-01","2025-12",freq="M")
MIN_NATURE_CITY_YEARS=3

def canonical(s):
    if not isinstance(s,str):return ""
    s=unicodedata.normalize("NFKC",s.upper())
    return " ".join(s.split())

def official_monthly_cvp():
    blob=json.loads(SSPDS_CVP.read_text(encoding="utf8"))
    if blob.get("schema")!="CRTF_R69_OFFICIAL_CVP_AIS_MONTHLY_AUDIT":
        raise ValueError("Unverified SSPDS monthly source")
    if {y:blob["year_totals"].get(y) for y in ("2023","2024","2025")}!={
        "2023":29121,"2024":25085,"2025":19033}:
        raise ValueError("Official annual totals do not match prior independent audit")
    # Crucial: sum including AIS '' or unknown to recover city totals.
    pairs=Counter()
    for row in blob["monthly_ais_rows"]:
        m=row["month"]
        if m[:4] not in ("2023","2024","2025"):continue
        pairs[m]+=int(row["cvp"])
    if len(pairs)!=36 or any(pairs.get(str(m),0)<=0 for m in PERIODS):
        raise ValueError("Incomplete SSPDS official monthly CVP sequence")
    if any(sum(v for m,v in pairs.items() if m[:4]==str(y))!={
        2023:29121,2024:25085,2025:19033}[y] for y in YEARS):
        raise ValueError("Monthly SSPDS counts do not reconcile to year totals")
    return pairs

def gate_eligibility(*,spatial_verified,category_official_verified,
                     monthly_denominator_verified,documented_same_definition):
    """All independent factual conditions are mandatory."""
    return bool(spatial_verified and category_official_verified and
                monthly_denominator_verified and documented_same_definition)

def parse():
    cols=["cidade","tipo","tipo_evento","data","bairro","id_evento"]
    raw=pd.read_csv(SRC,low_memory=False,usecols=cols,dtype={
        "cidade":"string","tipo":"string","tipo_evento":"string",
        "data":"string","bairro":"string","id_evento":"string"})
    date=pd.to_datetime(raw["data"],errors="coerce",utc=False)
    mask=(raw.cidade.fillna("").str.strip().str.upper().eq("FORTALEZA")
          &date.dt.year.isin(YEARS))
    x=raw.loc[mask].copy()
    x["month"]=date.loc[mask].dt.strftime("%Y-%m")
    x["year"]=date.loc[mask].dt.year.astype(int)
    x["tipo"]=x.tipo.fillna("").str.strip().str.upper()
    x["natureza"]=x.tipo_evento.map(canonical)
    x["has_source_id"]=x.id_evento.notna()&x.id_evento.str.strip().ne("")
    x["bairro_key"]=x.bairro.map(norm)
    reference=json.loads(SHAPES.read_text(encoding="utf8"))
    keys={norm(row["properties"]["Nome"]) for row in reference["features"]}
    if len(keys)!=121:raise ValueError("Unexpected geo reference")
    x["known_bairro"]=x["bairro_key"].isin(keys)
    return x

def main(*,save=True):
    official=official_monthly_cvp()
    x=parse()
    audit_verified=pd.read_csv(VERIFIED,low_memory=False,
         usecols=["cidade","tipo","data","proveniencia"])
    v=audit_verified.loc[
        audit_verified.cidade.fillna("").str.strip().str.upper().eq("FORTALEZA")&
        audit_verified.data.fillna("").astype(str).str[:4].isin(("2023","2024","2025"))]
    ss=v[v.tipo.eq("CVLI")&v.proveniencia.eq("dados_status_json")]
    if {str(y):int((ss.data.astype(str).str[:4]==str(y)).sum()) for y in YEARS} !={
        "2023":738,"2024":834,"2025":743}:
        raise ValueError("Verified CVLI victim source did not match official years")

    known=x[x.has_source_id]
    repeated=known.id_evento.duplicated(keep=False)
    ids_type=known.groupby("id_evento",sort=False).tipo.nunique()
    cross_type_reuse=int((ids_type>1).sum())
    cvp=x[x.tipo.eq("CVP")].copy()
    if cvp.empty:raise ValueError("No CVP diagnostic rows")
    # Unique IDs are diagnostic counts, not assumed exact occurrence
    # numbers from different systems; CVLI victims never deduplicated.
    unique_month=cvp.loc[cvp.has_source_id].drop_duplicates(
        subset=["month","id_evento"]).groupby("month").size()
    raw_month=cvp.groupby("month").size()
    rows=[]
    city_whole_ratios={}
    for year in YEARS:
        for p in PERIODS[PERIODS.year==year]:
            s=str(p)
            official_n=int(official[s])
            mirrored_n=int(raw_month.get(s,0))
            unique_n=int(unique_month.get(s,0))
            rows.append({
              "period":s,"source_cvp_rows":mirrored_n,
              "source_cvp_unique_ID_within_month":unique_n,
              "official_sspds_cvp_occurrences":official_n,
              "raw_rows_per_official_occurrence":round(mirrored_n/official_n,5),
              "unique_ids_per_official_occurrence":round(unique_n/official_n,5),
              "raw_shortfall":official_n-mirrored_n,
              "source_month_coverage_certified":False,
            })
        official_y=sum(int(official[str(m)]) for m in PERIODS if m.year==year)
        view=cvp.loc[cvp.year.eq(year)]
        unique=view.loc[view.has_source_id].drop_duplicates("id_evento")
        city_whole_ratios[str(year)]={
            "official_cvp":official_y,
            "mirror_cvp_raw_rows":int(len(view)),
            "mirror_cvp_unique_ids_diagnostic":int(len(unique)),
            "mirror_raw_ratio":round(len(view)/official_y,5),
            "mirror_unique_ids_ratio":round(len(unique)/official_y,5),
            "months_mirror_raw_below_official":sum(
                r["source_cvp_rows"]<r["official_sspds_cvp_occurrences"]
                for r in rows if r["period"][:4]==str(year)),
            "months_mirror_raw_above_official":sum(
                r["source_cvp_rows"]>r["official_sspds_cvp_occurrences"]
                for r in rows if r["period"][:4]==str(year)),
            "city_event_bairro_mapped_fraction":round(float(
                 x.loc[x.year.eq(year),"known_bairro"].mean()),5),
            "mirror_other_crimes_raw":int(((x.year.eq(year))&
                      x.tipo.eq("CRIME")).sum()),
        }

    # Provenance by nature: 55 labels can have stark recording breaks.
    nonlethal=x[x.tipo.isin(["CVP","CRIME"])].copy()
    crosstab=pd.crosstab(nonlethal.natureza,nonlethal.month)
    for mon in map(str,PERIODS):
        if mon not in crosstab.columns:crosstab[mon]=0
    crosstab=crosstab.reindex(columns=list(map(str,PERIODS)),fill_value=0)
    types=[]
    for nature,series in crosstab.iterrows():
        if not nature:continue
        annual={str(y):int(series[[str(m) for m in PERIODS
                    if m.year==y]].sum()) for y in YEARS}
        positives={str(y):int((series[[str(m) for m in PERIODS
                    if m.year==y]]>0).sum()) for y in YEARS}
        count=int(series.sum())
        if count==0:continue
        types.append({
          "nature":nature,
          "source_rows_2023_2025":count,
          "source_rows_by_year":annual,
          "months_with_some_source_row_by_year":positives,
          "temporal_presence_all_36_months":all(v==12 for v in positives.values()),
          "independent_official_category_totals_verified":False,
          "bairro_month_no_record_is_valid_zero":False,
          "feature_status":"NOT_ADMITTED_UNVERIFIED_CATEGORY_COMPLETENESS",
        })
    types.sort(key=lambda a:(-a["source_rows_2023_2025"],a["nature"]))
    assert not any(gate_eligibility(
           spatial_verified=t["bairro_month_no_record_is_valid_zero"],
           category_official_verified=t["independent_official_category_totals_verified"],
           monthly_denominator_verified=False,  # mere presence is NOT validation
           documented_same_definition=False) for t in types)
    output={
      "schema":"CRTF_R616_BELEM_NATURE_CATEGORY_COMPLETENESS_v1",
      "status":"FAIL_CLOSED_NO_NEIGHBORHOOD_NONLETHAL_CATEGORY_CERTIFIED",
      "source_hashes":{
        "mirror_sha256":hashlib.sha256(SRC.read_bytes()).hexdigest(),
        "verified_sha256":hashlib.sha256(VERIFIED.read_bytes()).hexdigest(),
        "official_monthly_cvp_sha256":hashlib.sha256(SSPDS_CVP.read_bytes()).hexdigest(),
      },
      "fortaleza_mirror_rows_2023_2025":int(len(x)),
      "source_ids":{
        "rows_with_nonempty_id":int(x.has_source_id.sum()),
        "duplicate_id_rows_among_present_ids":int(repeated.sum()),
        "distinct_ids_reused_across_tipo":cross_type_reuse,
        "source_ids_are_victim_vs_occurrence_ambiguous":True,
        "never_deduplicate_victim_events_based_only_on_id":True,
      },
      "geography":{
        "official_reference_bairros":121,  # enforced in parse()
        "matched_source_bairro_fraction":round(float(x.known_bairro.mean()),6),
        "missing_or_unrecognized_source_bairro_rows":int((~x.known_bairro).sum()),
        "no_bairro_specific_official_denominator":True,
      },
      "cvp_year_audit":city_whole_ratios,
      "cvp_month_audit":rows,
      "nonlethal_type_rows":types,
      "nonlethal_types_detected":len(types),
      "nonlethal_types_with_all_36_months_of_some_source_rows":sum(
         t["temporal_presence_all_36_months"] for t in types),
      "nonlethal_types_with_official_proven_complete_month_bairro_count":0,
      "city_official_cvp_eligible_as_citywide_external_signal":True,
      "cvp_citywide_does_not_identify_bairro_differences":True,
      "cvli_victims_2023_25":{"2023":738,"2024":834,"2025":743},
      "target_source_verified":True,
      "forbid_missing_as_zero_for_mirror_types":True,
      "B1_neighborhood_nonlethal_model_authorized":False,
      "no_model_fitted":True,
      "2027_unread":True,
      "limitations":[
       "Monthly source count >0 is merely presence of at least one source row, not evidence of a complete month.",
       "CVP official tally is by municipality/AIS, not by bairro; ratios by city alone cannot validate bairro×month cells.",
       "CVLI is victim count; nonlethal record count can include duplicate or mixed units; unique source ID is a diagnostic, not certified occurrence count.",
       "Mirror categories have no independent SSPDS monthly-by-bairro complete catalog and changing category definitions may shift series.",
       "No missing nonlethal source row can be safely treated as zero crime on this evidence.",
      ],
    }
    if save:
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(output,ensure_ascii=False,indent=2),encoding="utf8")
    return output

if __name__=="__main__":
    r=main()
    print(json.dumps({
      "mirror_rows":r["fortaleza_mirror_rows_2023_2025"],
      "source_ids":r["source_ids"],
      "geo":r["geography"],
      "official_year_comparison":r["cvp_year_audit"],
      "nonlethal_type_count":r["nonlethal_types_detected"],
      "observed_all36_months":r["nonlethal_types_with_all_36_months_of_some_source_rows"],
      "approved_for_B1":r["nonlethal_types_with_official_proven_complete_month_bairro_count"],
      "top10":[{k:t[k] for k in ("nature","source_rows_by_year","months_with_some_source_row_by_year")}
               for t in r["nonlethal_type_rows"][:10]],
    },ensure_ascii=False))
