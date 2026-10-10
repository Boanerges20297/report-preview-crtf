"""Official Fortaleza boundary for CRTF/ARTE.

Source: IBGE Malha Municipal Digital 2022, municipality code 2304400.
Operational training must never infer a study boundary from event coordinates.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Mapping

import pandas as pd
import shapefile
from shapely.geometry import Point, mapping, shape


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_IBGE_SHP = ROOT / "data" / "geography" / "CE_Municipios_2022.shp"
FORTALEZA_IBGE_CODE = "2304400"


def load_fortaleza_boundary(path: str | Path | None = None) -> dict[str, Any]:
    """Load Fortaleza's official municipal polygon from the IBGE shapefile."""
    shp_path = Path(path) if path is not None else DEFAULT_IBGE_SHP
    if not shp_path.exists():
        raise FileNotFoundError(
            f"IBGE municipal boundary not found: {shp_path}. "
            "CRTF refuses to train without the official Fortaleza boundary."
        )

    reader = shapefile.Reader(str(shp_path), encoding="utf-8")
    field_names = [field[0] for field in reader.fields[1:]]
    code_candidates = [name for name in field_names if name.upper() in {"CD_MUN", "CD_GEOCMU", "GEOCODIGO"}]
    name_candidates = [name for name in field_names if name.upper() in {"NM_MUN", "NM_MUNICIP", "NOME"}]

    if not code_candidates and not name_candidates:
        raise ValueError(f"IBGE shapefile lacks municipality code/name fields: {field_names}")

    code_field = code_candidates[0] if code_candidates else None
    name_field = name_candidates[0] if name_candidates else None

    for shape_record in reader.iterShapeRecords():
        record = shape_record.record.as_dict()
        code = str(record.get(code_field, "")).strip() if code_field else ""
        name = str(record.get(name_field, "")).strip().upper() if name_field else ""
        if code == FORTALEZA_IBGE_CODE or name == "FORTALEZA":
            geometry = shape(shape_record.shape.__geo_interface__)
            if not geometry.is_valid:
                geometry = geometry.buffer(0)
            if geometry.is_empty or geometry.geom_type not in {"Polygon", "MultiPolygon"}:
                raise ValueError("IBGE Fortaleza geometry is empty or invalid.")
            return mapping(geometry)

    raise ValueError(f"Fortaleza ({FORTALEZA_IBGE_CODE}) not found in IBGE municipal shapefile.")


def filter_events_to_boundary(events: pd.DataFrame, boundary_geojson: Mapping[str, Any]) -> pd.DataFrame:
    """Keep only events whose [lon, lat] point is covered by Fortaleza."""
    if events.empty:
        return events.copy()
    boundary = shape(boundary_geojson)
    mask = [
        boundary.covers(Point(float(lon), float(lat)))
        for lon, lat in events[["lon", "lat"]].itertuples(index=False, name=None)
    ]
    return events.loc[mask].copy().reset_index(drop=True)
