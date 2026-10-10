"""Spatial continuity contract between two versioned ARTE representations.

For each old region i and new region j, compute:
  H_ij = area(G_old_i INTERSECT G_new_j) [km², SIRGAS 2000 UTM 24S]
  T_ij = observed event count assigned OLD=i, NEW=j (optional)

No rank/transition is reclassified as an actual change in crime by this
module. A stable index (A01) is NOT assumed to denote stable polygon area.
All polygons must partition the same nonempty official municipal boundary.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping
import numpy as np
from pyproj import Transformer
from shapely.geometry import shape
from shapely.ops import transform, unary_union

from .geometry import ARTEGeometry


@dataclass(frozen=True)
class SpatialContinuity:
    old_version: str
    new_version: str
    area_overlap_km2: np.ndarray
    area_old_km2: np.ndarray
    area_new_km2: np.ndarray
    old_to_new_area_fraction: np.ndarray
    new_from_old_area_fraction: np.ndarray
    diagonal_old_retention: float
    area_changed_fraction: float
    event_transfer_matrix: np.ndarray | None
    event_changed_fraction: float | None

    def to_dict(self) -> dict:
        m=self.area_overlap_km2
        rows=[]
        for i in range(len(m)):
            for j in range(len(m)):
                if m[i,j]>1e-8:
                    rows.append({
                        "from":f"A{i+1:02d}","to":f"A{j+1:02d}",
                        "area_km2":round(float(m[i,j]),7),
                        "share_of_old":round(float(self.old_to_new_area_fraction[i,j]),7),
                        "share_of_new":round(float(self.new_from_old_area_fraction[i,j]),7),
                        **({"events":int(self.event_transfer_matrix[i,j])}
                           if self.event_transfer_matrix is not None else {}),
                    })
        return {
            "schema":"crtf-spatial-crosswalk-v1",
            "old_version":self.old_version,
            "new_version":self.new_version,
            "old_area_km2":[round(float(v),7) for v in self.area_old_km2],
            "new_area_km2":[round(float(v),7) for v in self.area_new_km2],
            "same_id_area_retained_fraction":round(self.diagonal_old_retention,7),
            "area_changed_fraction":round(self.area_changed_fraction,7),
            "event_changed_fraction":self.event_changed_fraction,
            "overlap_edges":rows,
            "disclaimer":"This is geography reallocation, not observed change in CVLI."
        }


def _shapes(geometry: ARTEGeometry):
    features=geometry.geojson.get("features")
    if not isinstance(features,list) or len(features)!=geometry.k:
        raise ValueError("Geometry/feature count mismatch")
    polys=[]
    for i,feat in enumerate(features):
        expect=f"A{i+1:02d}"
        if feat.get("properties",{}).get("territory_id")!=expect:
            raise ValueError("Noncanonical region ID ordering; explicit reindex required")
        p=shape(feat["geometry"])
        if p.is_empty or not p.is_valid or p.area<=0:
            raise ValueError(f"Invalid polygon in {geometry.geometry_version}: {expect}")
        polys.append(p)
    return polys


def build_crosswalk(before: ARTEGeometry, after: ARTEGeometry, *,
                    event_points:np.ndarray|None=None,
                    same_boundary_tolerance:float=1e-5) -> SpatialContinuity:
    """Area and optional observed-event migration between two genuine geometries.

    Fail closed if domains/areas differ; do not claim increased/decreased
    criminality when a territory merely changed its boundaries.
    """
    if before.k!=after.k or before.k<3:
        raise ValueError("Geometry K mismatch")
    p1=_shapes(before);p2=_shapes(after)
    old_union=unary_union(p1)
    new_union=unary_union(p2)
    if not old_union.is_valid or not new_union.is_valid:
        raise ValueError("Geometry coverage union invalid")
    # Check and intersect topology in the native common EPSG:4326 domain.
    # Project EACH intersection to UTM 24S only after the overlay, avoiding
    # tiny spurious gaps where separately projected shared boundaries curve.
    if old_union.is_empty or new_union.is_empty:
        raise ValueError("Area union is empty")
    denominator=max(old_union.area,new_union.area)
    mismatch=old_union.symmetric_difference(new_union).area/denominator
    if mismatch>same_boundary_tolerance:
        raise ValueError(f"Geometries use different study boundaries: mismatch={mismatch:.8f}")
    if abs(sum(g.area for g in p1)-old_union.area)/old_union.area>same_boundary_tolerance:
        raise ValueError("Old polygons overlap or do not fully cover the study boundary")
    if abs(sum(g.area for g in p2)-new_union.area)/new_union.area>same_boundary_tolerance:
        raise ValueError("New polygons overlap or do not fully cover the study boundary")
    projector=Transformer.from_crs("EPSG:4326","EPSG:31984",always_xy=True).transform
    matrix=np.zeros((before.k,before.k),dtype=float)
    for i,old in enumerate(p1):
        for j,new in enumerate(p2):
            if not old.intersects(new):
                continue
            section=old.intersection(new)
            if section.is_empty or section.area<=0:
                continue
            matrix[i,j]=transform(projector,section).area/1e6
    old_areas=matrix.sum(axis=1)
    new_areas=matrix.sum(axis=0)
    if (old_areas<=0).any() or (new_areas<=0).any():
        raise ValueError("One or more regions have zero territory intersection")
    # Geographic overlay also validates that no region was lost.
    if abs(sum(g.area for g in p1)-sum(g.area for g in p2))/old_union.area>same_boundary_tolerance:
        raise ValueError("Changed study domain coverage")
    to_next=matrix/old_areas[:,None]
    from_prev=matrix/new_areas[None,:]
    diagonal=float(np.trace(matrix)/sum(old_areas))
    transfer=None
    moved=None
    if event_points is not None:
        pts=np.asarray(event_points,dtype=float)
        if pts.ndim!=2 or pts.shape[1]!=2 or not np.isfinite(pts).all():
            raise ValueError("Observed event coordinates must be finite [lon,lat]")
        original=before.assign_points(pts)
        updated=after.assign_points(pts)
        transfer=np.zeros((before.k,before.k),dtype=int)
        np.add.at(transfer,(original,updated),1)
        moved=float(np.mean(original!=updated)) if len(pts) else 0.
    return SpatialContinuity(
        old_version=before.geometry_version,
        new_version=after.geometry_version,
        area_overlap_km2=matrix,
        area_old_km2=old_areas,
        area_new_km2=new_areas,
        old_to_new_area_fraction=to_next,
        new_from_old_area_fraction=from_prev,
        diagonal_old_retention=diagonal,
        area_changed_fraction=1.-diagonal,
        event_transfer_matrix=transfer,
        event_changed_fraction=moved,
    )
