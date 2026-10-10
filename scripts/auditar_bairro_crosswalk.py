"""Read-only official 121-bairro to ARTE-35 spatial overlay with frozen dev events.

No official incident row is exported. All per-territory research detail
remains in ignored local data/runtime, never committed or published.
"""
from __future__ import annotations

import json
from pathlib import Path
from hashlib import sha256
import sys
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

from sklearn.cluster import KMeans
from shapely.geometry import shape
from scripts.sspds.neighborhoods import official_bairros
from src.crtf.arte.bairro_crosswalk import build_bairro_crosswalk
from src.crtf.arte.geometry import ARTEGeometry
from src.crtf.arte.config import ARTEConfig
from src.crtf.arte.operational import ARTEOperationalTrainer
from src.crtf.boundary import load_fortaleza_boundary

SRC=ROOT/"data/raw/sspds_cvli_cvp_verificados.csv"
OUT=ROOT/"data/runtime/research/arte35_to_121_bairros_crosswalk.json"
LIMIT=pd.Timestamp("2024-12-31 23:59:59")


def main(*,source=SRC,output=OUT,save=False):
    source=Path(source)
    raw_hash=sha256(source.read_bytes()).hexdigest()
    config=ARTEConfig(k=35,seed=42,kmeans_n_init=10,
                      development_start_year=2023,development_end_year=2024,
                      evaluation_year=2025)
    train=ARTEOperationalTrainer(config)
    events=train.load_events_csv(source)
    observed=events.loc[(events.event_time>=pd.Timestamp("2023-01-01"))&
                        (events.event_time<=LIMIT)].copy()
    if len(observed)<1000:
        raise ValueError("Not enough observed development events")
    c=KMeans(n_clusters=35,random_state=42,n_init=10).fit(
        observed[["lon","lat"]].to_numpy()).cluster_centers_
    city=load_fortaleza_boundary()
    c=train._centroids_inside_boundary(c,observed[["lon","lat"]].to_numpy(),
                                        shape(city))
    version="research_kmeans35_2023-2024"
    geom=ARTEGeometry.from_centroids(
        c,geometry_version=version,config=config,study_boundary_geojson=city)
    names,codes,polys,_=official_bairros()
    result=build_bairro_crosswalk(
        geom,list(zip(codes,names,polys)),
        event_points=observed[["lon","lat"]].to_numpy(),
        event_times=observed["event_time"],
        cutoff=LIMIT,
    )
    report=result.to_dict(include_edges=False)
    report.update({
      "source_cvli_sha256":raw_hash,
      "geography_training_period":"2023-2024 (2022 official geocoded series not reconciled)",
      "geography_method":"KMeans 35 fixed; experimental not canonical ARTE/SA",
      "source_geo":"Official IBGE CE municipalities 2022; IPLANFOR 121 bairros 2019",
      "mean_territory_coverage_pct":round(float(result.territory_coverage_fraction.mean())*100,4),
      "min_bairro_coverage_pct":round(float(result.bairro_coverage_fraction.min())*100,4),
      "bairros_below_98pct":int((result.bairro_coverage_fraction<.98).sum()),
      "shared_area_bairros_and_territories_km2":round(float(result.area_km2.sum()),4),
      "assigned_events":int(result.historical_event_crosswalk.sum()),
      "excluded_event_counts":result.excluded_events,
      "rank_projection_not_probability":True,
      "status":"RESEARCH_SPATIAL_CONTRACT_ONLY"
    })
    if save:
        output=Path(output)
        output.parent.mkdir(parents=True,exist_ok=True)
        report["edges"]=result.to_dict(include_edges=True)["edges"]
        output.write_text(json.dumps(report,indent=2,ensure_ascii=False),
                          encoding="utf8")
    return report


if __name__=="__main__":
    print(json.dumps(main(save=True),ensure_ascii=False,indent=2))
