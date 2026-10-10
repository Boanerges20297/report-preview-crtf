"""Official IPLANFOR Fortaleza neighborhood attribution from coordinates.

Uses one pinned GeoJSON of 121 official bairros (2019 delineation),
read from this product's data/geography. Never calls Nominatim/Google.
Not a substitute for SSPDS's AIS identification.
"""
from __future__ import annotations

from functools import lru_cache
import json
from pathlib import Path
import math

from shapely.geometry import Point, shape
from shapely.strtree import STRtree

ROOT = Path(__file__).resolve().parents[2]
POLYGONS = ROOT / "data" / "geography" / "fortaleza_bairros_oficiais.geojson"


@lru_cache(maxsize=1)
def official_bairros():
    """Return indexed, validated polygons; fail instead of guessing neighborhoods."""
    if not POLYGONS.is_file():
        raise FileNotFoundError(f"Mapa oficial de bairros ausente: {POLYGONS}")
    data = json.loads(POLYGONS.read_text(encoding="utf-8"))
    features = data.get("features", [])
    if data.get("type") != "FeatureCollection" or len(features) != 121:
        raise RuntimeError("Malha oficial deve conter exatamente 121 bairros.")
    names = []
    shapes = []
    codes = []
    for feature in features:
        prop = feature.get("properties") or {}
        name = prop.get("Nome")
        number = prop.get("id")
        geometry = shape(feature["geometry"])
        if not isinstance(name, str) or not name.strip() or not isinstance(number, int):
            raise RuntimeError("Nome/ID de bairro oficial inválido.")
        if not geometry.is_valid or geometry.is_empty or geometry.area <= 0:
            raise RuntimeError(f"Geometria oficial inválida: {number}")
        names.append(name.strip())
        codes.append(number)
        shapes.append(geometry)
    if len(set(codes)) != 121 or len(set(names)) != 121:
        raise RuntimeError("Bairros duplicados na fonte oficial.")
    return tuple(names), tuple(codes), tuple(shapes), STRtree(shapes)


def bairro_fortaleza(latitude, longitude) -> str | None:
    """Resolve with exact point-in-polygon; never nearest neighbor."""
    if latitude in (None, "") or longitude in (None, ""):
        return None
    try:
        lat = float(latitude)
        lon = float(longitude)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(lat) or not math.isfinite(lon):
        return None
    if not (-4.1 <= lat <= -3.5 and -38.9 <= lon <= -38.2):
        return None
    names, _, shapes, spatial_index = official_bairros()
    point = Point(lon, lat)
    matching = [int(i) for i in spatial_index.query(point) if shapes[int(i)].covers(point)]
    if len(matching) == 1:
        return names[matching[0]]
    if len(matching) > 1:
        # An edge shared by polygons must not be arbitrarily assigned.
        raise RuntimeError("Coordenada na divisa de mais de um bairro; auditar.")
    return None
