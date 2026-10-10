"""True geometry overlap and observed-event migration, no crime records."""
from __future__ import annotations
import numpy as np
import pytest
from shapely.geometry import box,mapping

from src.crtf.arte.geometry import ARTEGeometry
from src.crtf.arte.config import ARTEConfig
from src.crtf.arte.crosswalk import build_crosswalk

BOUNDARY=mapping(box(-38.75,-3.95,-38.35,-3.55))
BASE=np.array([[-38.65,-3.85],[-38.45,-3.85],[-38.65,-3.65],[-38.45,-3.65]])
CONFIG=ARTEConfig(k=4)


def geometry(x,version="v1",boundary=BOUNDARY):
    return ARTEGeometry.from_centroids(
        x,geometry_version=version,config=CONFIG,
        study_boundary_geojson=boundary)


def test_same_geometry_no_migration():
    a=geometry(BASE)
    b=geometry(BASE,"v2")
    pts=BASE.copy()
    c=build_crosswalk(a,b,event_points=pts)
    assert c.old_version=="v1" and c.new_version=="v2"
    assert c.area_changed_fraction==pytest.approx(0.,abs=1e-10)
    assert c.diagonal_old_retention==pytest.approx(1.,abs=1e-10)
    assert c.event_changed_fraction==0.
    np.testing.assert_allclose(c.old_to_new_area_fraction,np.eye(4),atol=1e-8)
    assert c.event_transfer_matrix.sum()==len(pts)
    assert c.to_dict()["schema"]=="crtf-spatial-crosswalk-v1"


def test_real_boundary_movement_yields_nonzero_overlap():
    b=BASE.copy()
    b[0,0]+=.035
    c=build_crosswalk(geometry(BASE),geometry(b,"moved"),
                      event_points=np.array([[-38.65,-3.85],[-38.55,-3.85]]))
    assert .0<c.area_changed_fraction<1.
    np.testing.assert_allclose(c.old_to_new_area_fraction.sum(axis=1),1.,atol=1e-7)
    np.testing.assert_allclose(c.new_from_old_area_fraction.sum(axis=0),1.,atol=1e-7)
    assert c.area_old_km2.sum()>1000.
    assert len(c.to_dict()["overlap_edges"])>4


def test_swapped_ids_change_identity_without_any_new_crime():
    flipped=BASE.copy()
    flipped[[0,1]]=flipped[[1,0]]
    c=build_crosswalk(geometry(BASE),geometry(flipped,"swapped"),
                      event_points=BASE)
    assert c.area_changed_fraction>.1
    assert c.event_changed_fraction==.5
    assert c.event_transfer_matrix.sum()==4
    assert c.area_old_km2.sum()==pytest.approx(c.area_new_km2.sum(),rel=1e-8)


def test_other_municipal_boundary_fails_closed():
    altered=mapping(box(-38.75,-3.95,-38.33,-3.55))
    with pytest.raises(ValueError,match="different study boundaries"):
        build_crosswalk(geometry(BASE),geometry(BASE,"alien",boundary=altered))


def test_noncanonical_id_order_rejected():
    a=geometry(BASE)
    b=geometry(BASE,"v2")
    b.geojson["features"][0]["properties"]["territory_id"]="A04"
    with pytest.raises(ValueError,match="Noncanonical region ID"):
        build_crosswalk(a,b)


def test_bad_event_coordinates_rejected():
    a=geometry(BASE)
    with pytest.raises(ValueError,match="finite"):
        build_crosswalk(a,geometry(BASE,"v2"),event_points=np.array([[np.nan,-3.7]]))
