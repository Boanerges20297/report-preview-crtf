"""ARTE35->official bairro crosswalk scientific contract, offline."""
from __future__ import annotations
from copy import deepcopy
import numpy as np
import pandas as pd
import pytest
from shapely.geometry import box
from shapely.geometry import mapping

from src.crtf.arte.geometry import ARTEGeometry
from src.crtf.arte.config import ARTEConfig
from src.crtf.arte.bairro_crosswalk import build_bairro_crosswalk


def toy():
    rectangle=mapping(box(-38.7,-3.9,-38.3,-3.5))
    c=[(-38.6,-3.8),(-38.4,-3.8),(-38.6,-3.6),(-38.4,-3.6)]
    arte=ARTEGeometry.from_centroids(c,geometry_version="toy-v1",
                                     config=ARTEConfig(k=4),
                                     study_boundary_geojson=rectangle)
    # Districts have a partition different from Voronoi territories:
    # 2 horizontal strips + 2 vertical strips.
    districts=[(11,"Baixo",box(-38.7,-3.9,-38.3,-3.7)),
               (12,"Alto",box(-38.7,-3.7,-38.3,-3.5))]
    return arte,districts


def test_real_area_weights_not_representative_centroid():
    arte,bairros=toy()
    cross=build_bairro_crosswalk(arte,bairros)
    assert cross.area_km2.shape==(4,2)
    np.testing.assert_allclose(cross.territory_coverage_fraction,1.,atol=1e-9)
    np.testing.assert_allclose(cross.bairro_coverage_fraction,1.,atol=1e-5)
    # Both coastal and southern quadrants contribute to the lower district.
    assert (cross.area_km2[:,0]>0).sum()==2
    assert (cross.area_km2[:,1]>0).sum()==2
    scores=cross.project_region_ranks(np.array([0.,.2,.8,1.]))
    assert scores.shape==(2,)
    assert scores[0]==pytest.approx(.1,abs=.005)
    assert scores[1]==pytest.approx(.9,abs=.005)
    assert cross.to_dict()["region_count"]==4
    assert cross.to_dict()["bairro_count"]==2


def test_mismatched_city_and_bairro_boundaries_audited_not_hidden():
    arte,bairros=toy()
    bairros[0]=(11,"Baixo",box(-38.7,-3.9,-38.3,-3.71))
    result=build_bairro_crosswalk(arte,bairros)
    assert result.municipal_without_bairro_km2>0
    assert result.bairro_outside_municipal_km2==pytest.approx(0)
    assert (result.territory_coverage_fraction<.999).any()
    # Current bairros cannot be accidentally projected with impossible values.
    assert np.isfinite(result.project_region_ranks(np.array([0.,.2,.8,1.]))).all()


def test_partially_outside_bairro_and_coverage_fail_closed():
    arte,bairros=toy()
    bairros[0]=(11,"Baixo",box(-38.7,-3.9,-38.3,-3.7))
    bairros[1]=(12,"Alto",box(-38.7,-3.7,-38.25,-3.5))
    x=build_bairro_crosswalk(arte,bairros)
    assert x.bairro_outside_municipal_km2>0
    assert np.isnan(x.project_region_ranks(np.array([0.,.2,.8,1.]))[1])
    assert x.to_dict()["bairros_below_98pct_coverage"]==1


def test_observed_event_matrix_only_before_cutoff():
    arte,bairros=toy()
    coords=np.array([[-38.6,-3.8],[-38.4,-3.8],[-38.4,-3.6]])
    dates=pd.to_datetime(["2024-03-02","2024-03-03","2024-05-15"])
    x=build_bairro_crosswalk(arte,bairros,event_points=coords,
                             event_times=dates,cutoff="2024-08-31")
    assert x.historical_event_crosswalk.sum()==3
    assert sum(x.excluded_events.values())==0
    assert x.cutoff.startswith("2024-08-31")
    assert x.to_dict()["observed_event_counts"]["crosswalk_events"]==3
    with pytest.raises(ValueError,match="Future event"):
        build_bairro_crosswalk(arte,bairros,event_points=coords,
                               event_times=dates,cutoff="2024-04-30")


def test_observed_points_outside_map_or_on_shared_boundary_not_guessed():
    arte,bairros=toy()
    coords=np.array([[-38.2,-3.7],[-38.6,-3.9],[-38.4,-3.6]])
    dates=["2024-01-01"]*3
    x=build_bairro_crosswalk(arte,bairros,event_points=coords,
                             event_times=dates,cutoff="2024-02-01")
    assert x.historical_event_crosswalk.sum()+sum(x.excluded_events.values())==3
    assert x.excluded_events["outside_arte"]>=1


def test_refuse_wrong_dates_and_ambiguous_bairro():
    arte,bairros=toy()
    with pytest.raises(ValueError,match="require points"):
        build_bairro_crosswalk(arte,bairros,event_points=np.array([[-38.6,-3.8]]))
    bad=bairros+[(13,"Duplicado",bairros[0][2])]
    with pytest.raises(ValueError,match="overlap too much"):
        build_bairro_crosswalk(arte,bad)


def test_invalid_territorial_ranks_are_not_probability():
    arte,bairros=toy()
    cross=build_bairro_crosswalk(arte,bairros)
    with pytest.raises(ValueError,match="finite"):
        cross.project_region_ranks(np.array([.2,float("nan"),.4,.2]))
    with pytest.raises(ValueError,match="in \\[0,1\\]"):
        cross.project_region_ranks(np.array([.2,7,.4,.2]))
