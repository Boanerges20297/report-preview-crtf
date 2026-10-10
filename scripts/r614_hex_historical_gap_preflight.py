"""R6.14 initial GA hex-colmeia historical-gap feasibility / source audit.

Uses ORIGINAL regular hexagonal cell generator from crime-predict_mosaico.
This is NOT ARTE35 Voronoi and NOT a predictive win/loss test.
Fixed as-of = 2025-01-01; read only verified SSPDS CVLI 2023-2024.
Compare 90/180/365/730 calendar-day lookbacks, same municipal IBGE
boundary, K35 approximate radius; no 2025/2026/2027 target accessed.
Outputs aggregate counts only, no individual or territory-level alerts.
"""
from __future__ import annotations
import json,sys
from pathlib import Path
from hashlib import sha256
import numpy as np
import pandas as pd
from shapely.geometry import shape
from shapely.ops import transform
from pyproj import Transformer

ROOT=Path(__file__).resolve().parents[1]
LEGACY=ROOT.parent/"crime-predict_mosaico"/"src"
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(LEGACY))
from grid_generator import HexagonalGrid
from src.crtf.arte.config import ARTEConfig
from src.crtf.arte.operational import ARTEOperationalTrainer
from src.crtf.boundary import load_fortaleza_boundary

SOURCE=ROOT/"data/raw/sspds_cvli_cvp_verificados.csv"
OUT=ROOT/"data/runtime/research/r614_hex_colmeia_gap_preflight.json"
ASOF=pd.Timestamp("2025-01-01")
GAPS=(90,180,365,730)
K=35

def data():
    events=ARTEOperationalTrainer(ARTEConfig()).load_events_csv(SOURCE)
    # Guard against concealed 2025 data even in model preprocessing.
    events=events.loc[(events.event_time>=pd.Timestamp("2023-01-01"))&
                      (events.event_time<ASOF)].copy()
    if len(events)<1000:raise ValueError("Historical source insufficient")
    return events

def geometries(events):
    boundary=shape(load_fortaleza_boundary())
    if not boundary.is_valid or boundary.is_empty:
        raise ValueError("Bad official municipal study boundary")
    bbox=boundary.bounds
    lonlat_area=float(boundary.area)
    # Original class R is an angular measurement, not a metre.
    radius=np.sqrt(lonlat_area/(2.598076211353316*K))
    # Use fixed center offsets & angles, not data-selected values.
    configs={
        "regular35_unrotated":(0.0,0.0,0.0,float(radius)),
        "regular35_rotated":(.45,.5,.30,float(radius)),
        "original_saved_180":(.6118528947223795,.13949386065204183,
                               .3059331605412711,.007750118880572855)
    }
    models={}
    for name,(dx,dy,theta,R) in configs.items():
        grid=HexagonalGrid(bbox,dx=dx,dy=dy,theta=theta,R=R,
                           study_area=boundary)
        models[name]=(grid,{"dx":dx,"dy":dy,"theta":theta,"R":R,
                            "hex_count":len(grid.display_hexagons)})
    return models

def run(*,save=True):
    events=data()
    models=geometries(events)
    info=[]
    all_point_count=len(events)
    for gap in GAPS:
        start=ASOF-pd.Timedelta(days=gap)
        subset=events.loc[(events.event_time>=start)&
                          (events.event_time<ASOF)]
        actual=len(subset)
        if actual<K:
            raise ValueError(f"Only {actual} events for K35 {gap}d")
        weekly=subset.event_time.dt.to_period("W").nunique()
        evals=[]
        for name,(grid,config) in models.items():
            assay=subset.rename(columns={"lat":"latitude","lon":"longitude"})
            assigned=grid.assign_points(assay)
            placed=assigned[assigned>=0]
            distinct=len(set(int(v) for v in placed))
            counts=np.bincount(placed,minlength=len(grid.display_hexagons))
            p=counts/counts.sum() if counts.sum() else counts.astype(float)
            entropy=-float(np.sum(p[p>0]*np.log(p[p>0])))
            evals.append({
                "geometry_control":name,
                "hex_count":config["hex_count"],
                "R_angular":round(config["R"],7),
                "train_visible_events":actual,
                "events_per_35_cells_mean":round(actual/K,2),
                "assigned_count":len(placed),
                "unassigned_count":actual-len(placed),
                "assignment_fraction":round(len(placed)/actual,6),
                "active_cells":distinct,
                "empty_cells":config["hex_count"]-distinct,
                "distribution_entropy":round(entropy,5),
            })
        info.append({"historical_gap_days":gap,"train_start":str(start.date()),
                     "cutoff_exclusive":"2025-01-01",
                     "number_verified_cvli":actual,
                     "weeks_observed":int(weekly),
                     "control_geometry_diagnostics":evals})
    res={
        "schema":"crtf-r614-regular-hex-gap-preflight-v1",
        "status":"PAST_ONLY_GEOMETRY_COVERAGE_NOT_PREDICTION_VALIDATION",
        "source":"SSPDS individually verified CVLI, Fortaleza 2023-24",
        "source_sha256":sha256(SOURCE.read_bytes()).hexdigest(),
        "legacy_regular_hex_source":"crime-predict_mosaico/src/grid_generator.py",
        "method":"HexagonalGrid(bbox+official IBGE boundary), g=(dx,dy,theta,R)",
        "k35_radius_derivation":"sqrt(unprojected_Fortaleza_IBGE_boundary_degree_squared/(2.598076211*35))",
        "cannot_claim_35_cells_exactly":True,
        "asof_exclusive":"2025-01-01",
        "all_source_data_after_cutoff_fenced":True,
        "train_period_event_count":all_point_count,
        "experiment_arms":info,
        "legacy_ga_fitness_guard":"Legacy predictor.evaluate_model defaults split_date 2025-12-31; training only pre-2025 yields empty evaluation and NaN. Not run as-is.",
        "no_test_fitted_models":True,
        "no_future_accuracy_claims":True,
        "zero_cvli_regime_confirmed":True,
        "2027_holdout_unread":True
    }
    if save:
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(res,indent=2,ensure_ascii=False),encoding="utf8")
    return res

if __name__=="__main__":
    r=run()
    print(json.dumps([{"gap":a["historical_gap_days"],
                       "events":a["number_verified_cvli"],
                       "weeks":a["weeks_observed"],
                       "configs":[
                          {k:c[k] for k in ("geometry_control","hex_count",
                                           "active_cells","assignment_fraction")}
                          for c in a["control_geometry_diagnostics"]]}
                     for a in r["experiment_arms"]],ensure_ascii=False))
