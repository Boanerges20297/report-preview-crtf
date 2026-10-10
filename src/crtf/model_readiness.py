"""Data-coverage gate for CRTF scientific model validation.

Counts only, no event-level data is returned or written to Git.
A healthy dataset DOES NOT imply prediction validation.
"""
from __future__ import annotations

from collections import Counter
from datetime import date
import numpy as np
import pandas as pd

DEV_YEARS = (2022, 2023, 2024)
TEST_YEAR = 2025


def monthly_counts(frame: pd.DataFrame, *, city="FORTALEZA", category="CVLI"):
    needed={"cidade", "tipo", "data", "id_evento"}
    if not needed.issubset(frame):
        raise ValueError("SSPDS provenance CSV lacks required column(s)")
    ids=frame["id_evento"].astype("string")
    if ids.isna().any() or ids.duplicated().any():
        raise ValueError("SSPDS event source identities missing or duplicated")
    selector=frame["cidade"].astype(str).str.strip().str.upper().eq(city) & (
       frame["tipo"].astype(str).str.strip().str.upper().eq(category))
    rows=frame.loc[selector,["data"]].copy()
    parsed=pd.to_datetime(rows["data"],errors="coerce")
    if parsed.isna().any():
        raise ValueError("Invalid event date; refuse scientific readiness assessment")
    return Counter(parsed.dt.to_period("M").astype(str))


def assess_coverage(frame, *, official_months=None, observed_through="2026-09"):
    """Do not certify incomplete source or non-validated forecasting model."""
    actual=monthly_counts(frame)
    if not isinstance(observed_through,str) or len(observed_through)!=7:
        raise ValueError("Expected month must be YYYY-MM")
    calendar=pd.period_range("2022-01",observed_through,freq="M").astype(str).tolist()
    by_year={}
    for year in range(2022,2027):
        monthly=[m for m in calendar if m.startswith(str(year)+"-")]
        if not monthly:
            continue
        by_year[str(year)]={
           "events":int(sum(actual.get(m,0) for m in monthly)),
           "observed_months":sum(actual.get(m,0)>0 for m in monthly),
           "total_months_assessed":len(monthly),
           "months_without_events":[m for m in monthly if actual.get(m,0)==0],
        }
    development_covered=all(
       by_year.get(str(year),{}).get("observed_months")==12 for year in DEV_YEARS)
    test_covered=by_year.get(str(TEST_YEAR),{}).get("observed_months")==12

    discrepancies=[]
    if official_months is not None:
        for month,wanted in sorted(official_months.items()):
            found=actual.get(month,0)
            if int(wanted)!=found:
                discrepancies.append({"month":month,"sspds":int(wanted),
                                      "provenanced_mysql":int(found),
                                      "missing":int(wanted)-int(found)})
    expected_reference_months = pd.period_range(
        "2024-01", observed_through, freq="M"
    ).astype(str).tolist()
    reference_complete = official_months is not None and all(
        month in official_months for month in expected_reference_months
    )
    source_reconciled = bool(reference_complete and not discrepancies)
    return {
       "category":"CVLI","city":"FORTALEZA",
       "development":list(DEV_YEARS),"evaluation":TEST_YEAR,
       "source": "rows with documented SSPDS origin only",
       "period_totals":by_year,"official_monthly_discrepancies":discrepancies,
       "development_coverage_ok":development_covered,
       "evaluation_coverage_ok":test_covered,
       "official_source_reconciled":source_reconciled,
       "source_ready_for_scientific_refit":bool(
           development_covered and test_covered and source_reconciled
       ),
       "geometry_trained_with_frozen_development":False,
       "prediction_out_of_sample_evaluated":False,
       "forecast_probabilities_calibrated":False,
       "compatible_with_legacy_risk_score":False,
       "ready_for_screenshot_risk_payload":False,
       "remote_publication_authorized":False,
       "reason":"Data quality is distinct from scientific validation. No model promoted."
    }


def official_npz_monthly(path):
    with np.load(path,allow_pickle=False) as data:
        dates=pd.DatetimeIndex(data["dates"])
        series=data["counts"].sum(axis=0)
    if len(dates)!=len(series):
        raise ValueError("Reference SSPDS tensor dates/counts mismatch")
    return {k.strftime("%Y-%m"):int(v)
            for k,v in pd.Series(series,index=dates).resample("MS").sum().items()}
