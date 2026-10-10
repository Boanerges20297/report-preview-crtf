"""Versioned ARTE-to-official-bairro spatial crosswalk (research only).

Every output bairro score uses REAL polygon overlap, not its point
representative. The region-to-bairro weights are descriptive geography,
not calibrated crime probabilities. Explicitly audit slivers/mismatched
IBGE municipality (2022) vs IPLANFOR bairro (2019) boundaries.

No changes to the active geometry or operational publication.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import math
from typing import Iterable
import numpy as np
import pandas as pd
from pyproj import Transformer
from shapely.geometry import Point, shape
from shapely.ops import transform, unary_union
from shapely.strtree import STRtree

from .geometry import ARTEGeometry

_PROJECT = Transformer.from_crs("EPSG:4326", "EPSG:31984", always_xy=True).transform


@dataclass(frozen=True)
class BairroCrosswalk:
    geometry_version: str
    territory_ids: tuple[str, ...]
    bairro_ids: tuple[int, ...]
    bairro_names: tuple[str, ...]
    area_km2: np.ndarray  # [K regions, B bairros] joint territory area, km²
    territory_area_km2: np.ndarray
    bairro_area_km2: np.ndarray
    territory_coverage_fraction: np.ndarray  # area covered by neighborhoods / region area
    bairro_coverage_fraction: np.ndarray  # area covered by ARTE / neighborhood area
    municipal_area_km2: float
    bairro_union_area_km2: float
    municipal_without_bairro_km2: float
    bairro_outside_municipal_km2: float
    bairro_overlap_excess_km2: float
    historical_event_crosswalk: np.ndarray | None  # [K,B] counts observed <= cutoff
    excluded_events: dict[str, int] | None
    cutoff: str | None

    def project_region_ranks(self, ranks: np.ndarray,
                             min_bairro_coverage: float = .98) -> np.ndarray:
        """Area-weighted observed region ranks in the same 121 bairros.

        Missing cover returns NaN rather than invent a bairro value.
        This is a geographic diagnostic, NOT a probabilistic forecast.
        """
        values=np.asarray(ranks,dtype=float)
        if values.shape!=(len(self.territory_ids),) or not np.isfinite(values).all():
            raise ValueError("Expected finite regional ranks, one per territory")
        if (values<0).any() or (values>1).any():
            raise ValueError("Territorial ranks must be in [0,1]")
        if not 0<min_bairro_coverage<=1:
            raise ValueError("Coverage threshold must be (0,1]")
        covered=self.area_km2.sum(axis=0)
        result=np.full(len(self.bairro_ids),np.nan,dtype=float)
        eligible=(self.bairro_coverage_fraction>=min_bairro_coverage)&(covered>0)
        result[eligible]=(self.area_km2[:,eligible].T@values)/covered[eligible]
        return result

    def to_dict(self, *, include_edges=True):
        data={
            "schema":"crtf-arte-bairro-overlap-v1",
            "geometry_version":self.geometry_version,
            "region_count":len(self.territory_ids),
            "bairro_count":len(self.bairro_ids),
            "municipal_area_km2":round(self.municipal_area_km2,6),
            "bairro_union_area_km2":round(self.bairro_union_area_km2,6),
            "municipal_without_bairro_km2":round(self.municipal_without_bairro_km2,6),
            "bairro_outside_municipal_km2":round(self.bairro_outside_municipal_km2,6),
            "bairro_overlap_excess_km2":round(self.bairro_overlap_excess_km2,6),
            "bairros_below_98pct_coverage":sum(float(x)<.98 for x in self.bairro_coverage_fraction),
            "cutoff":self.cutoff,
            "observed_event_counts":(
                { "crosswalk_events":int(self.historical_event_crosswalk.sum()),
                  **(self.excluded_events or {})}
                if self.historical_event_crosswalk is not None else None),
            "caution":"Area weighting is not risk calibration; IBGE/IPLANFOR boundaries differ."
        }
        if include_edges:
            data["edges"]=[
                {"territory":self.territory_ids[i],
                 "bairro_id":self.bairro_ids[j],
                 "bairro":self.bairro_names[j],
                 "area_km2":round(float(self.area_km2[i,j]),7),
                 "share_of_bairro":round(float(self.area_km2[i,j]/self.bairro_area_km2[j]),7),
                 "share_of_territory":round(float(self.area_km2[i,j]/self.territory_area_km2[i]),7),
                 **({"past_events":int(self.historical_event_crosswalk[i,j])}
                    if self.historical_event_crosswalk is not None else {})}
                for i,j in zip(*np.nonzero(self.area_km2>1e-9))
            ]
        return data


def _valid_shapes(arte: ARTEGeometry, bairros):
    if arte.k<3:
        raise ValueError("At least three ARTE regions required")
    features=arte.geojson.get("features",[])
    if len(features)!=arte.k:
        raise ValueError("ARTE feature/centroid mismatch")
    territory_ids=tuple(f"A{i+1:02d}" for i in range(arte.k))
    regions=[]
    for idx,entry in enumerate(features):
        if (entry.get("properties") or {}).get("territory_id")!=territory_ids[idx]:
            raise ValueError("ARTE region ID ordering invalid")
        poly=shape(entry["geometry"])
        if poly.is_empty or not poly.is_valid or poly.area<=0:
            raise ValueError("Invalid ARTE territory polygon")
        regions.append(poly)
    bairro_list=tuple(bairros)
    if not bairro_list:
        raise ValueError("Official bairro geometry not supplied")
    ids=[]; names=[]; polygons=[]
    for row in bairro_list:
        code,name,poly=row
        if type(code) is not int or not isinstance(name,str) or not name.strip():
            raise ValueError("Invalid official bairro code/name")
        if poly.is_empty or not poly.is_valid or poly.area<=0:
            raise ValueError("Invalid official bairro polygon")
        if poly.geom_type not in ("Polygon","MultiPolygon"):
            raise ValueError("Official bairro geometry must be polygonal")
        ids.append(code);names.append(name);polygons.append(poly)
    if len(set(ids))!=len(ids) or len(set(names))!=len(names):
        raise ValueError("Duplicate official bairro code/name")
    return territory_ids,tuple(ids),tuple(names),regions,polygons


def build_bairro_crosswalk(arte: ARTEGeometry, bairros, *,
                           event_points=None,event_times=None,cutoff=None,
                           max_bairro_overlap_fraction=.002):
    """Compute K-by-B matrix, with past events only when a cutoff is supplied.

    bairro input is a sequence of (official integer ID, name, shapely polygon).
    This is generic so the scientific core does NOT depend on the SSPDS
    import script or an external reverse geocoder.
    """
    tids,bids,names,regions,polygons=_valid_shapes(arte,bairros)
    city=unary_union(regions)
    district_union=unary_union(polygons)
    if city.is_empty or not city.is_valid or district_union.is_empty or not district_union.is_valid:
        raise ValueError("Invalid union of territorial partitions")

    def km(poly):
        return transform(_PROJECT,poly).area/1e6

    city_area=km(city)
    bairro_union_area=km(district_union)
    reg_areas=np.array([km(p) for p in regions],dtype=float)
    bairro_areas=np.array([km(p) for p in polygons],dtype=float)
    if city_area<=0 or (reg_areas<=0).any() or (bairro_areas<=0).any():
        raise ValueError("Area of a geographic polygon is zero")
    region_overlap_excess=(reg_areas.sum()-city_area)/city_area
    if region_overlap_excess>1e-5 or region_overlap_excess< -1e-5:
        raise ValueError("ARTE region polygons do not partition their city boundary")
    bairro_excess_km2=max(0.,float(bairro_areas.sum()-bairro_union_area))
    if bairro_excess_km2/bairro_union_area>max_bairro_overlap_fraction:
        raise ValueError("Official bairros overlap too much; source invalid")
    matrix=np.zeros((arte.k,len(bids)),dtype=float)
    tree=STRtree(polygons)
    for i,g in enumerate(regions):
        for idx in tree.query(g):
            j=int(idx)
            section=g.intersection(polygons[j])
            if not section.is_empty and section.area>0:
                matrix[i,j]=km(section)

    reg_fraction=matrix.sum(axis=1)/reg_areas
    bairro_fraction=matrix.sum(axis=0)/bairro_areas
    if (reg_fraction>1.0001).any() or (bairro_fraction>1.0001).any():
        raise ValueError("Area weights exceed one; overlapping polygons?")
    uncovered=km(city.difference(district_union))
    outside=km(district_union.difference(city))

    transfers=None;excluded=None;formatted_cutoff=None
    if event_points is not None or event_times is not None or cutoff is not None:
        if event_points is None or event_times is None or cutoff is None:
            raise ValueError("Observed events require points, event_times, AND cutoff")
        pts=np.asarray(event_points,dtype=float)
        if pts.ndim!=2 or pts.shape[1]!=2 or not np.isfinite(pts).all():
            raise ValueError("Observed points must be finite [lon,lat]")
        dates=pd.to_datetime(event_times,errors="coerce")
        if len(dates)!=len(pts) or pd.isna(dates).any():
            raise ValueError("Event time count mismatch or invalid date")
        time_cutoff=pd.Timestamp(cutoff)
        if time_cutoff.tzinfo is not None:
            raise ValueError("Use local timezone-naive cutoff")
        if (dates>time_cutoff).any():
            raise ValueError("Future event provided beyond cutoff; possible leakage")
        formatted_cutoff=time_cutoff.isoformat()
        transfers=np.zeros((arte.k,len(bids)),dtype=np.int64)
        excluded={"outside_arte":0,"outside_bairro":0,
                  "ambiguous_bairro":0,"ambiguous_arte":0}
        region_tree=STRtree(regions)
        for lon,lat in pts:
            point=Point(float(lon),float(lat))
            rmatch=[int(idx) for idx in region_tree.query(point)
                    if regions[int(idx)].covers(point)]
            if len(rmatch)==0:
                excluded["outside_arte"]+=1
                continue
            if len(rmatch)>1:
                excluded["ambiguous_arte"]+=1
                continue
            bmatch=[int(idx) for idx in tree.query(point)
                    if polygons[int(idx)].covers(point)]
            if len(bmatch)==0:
                excluded["outside_bairro"]+=1
                continue
            if len(bmatch)>1:
                excluded["ambiguous_bairro"]+=1
                continue
            transfers[rmatch[0],bmatch[0]]+=1
        if transfers.sum()+sum(excluded.values())!=len(pts):
            raise RuntimeError("Some historical source events lost in crosswalk")
    return BairroCrosswalk(
        geometry_version=arte.geometry_version,territory_ids=tids,
        bairro_ids=bids,bairro_names=names,area_km2=matrix,
        territory_area_km2=reg_areas,bairro_area_km2=bairro_areas,
        territory_coverage_fraction=reg_fraction,
        bairro_coverage_fraction=bairro_fraction,
        municipal_area_km2=city_area,bairro_union_area_km2=bairro_union_area,
        municipal_without_bairro_km2=uncovered,
        bairro_outside_municipal_km2=outside,
        bairro_overlap_excess_km2=bairro_excess_km2,
        historical_event_crosswalk=transfers,excluded_events=excluded,
        cutoff=formatted_cutoff)
