"""Versioned ARTE geometry snapshots.

ARTEGeometry is the product representation of the academic object G. It keeps
centroids, Voronoi territories, neighborhood topology and training provenance
in one immutable, serializable snapshot.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any, Iterable, Mapping

import numpy as np
from scipy.spatial import Voronoi
from shapely.geometry import MultiPoint, Point, Polygon, mapping, shape
from shapely.ops import unary_union

from .config import ARTEConfig


def _finite_voronoi_polygons_2d(vor: Voronoi, radius: float | None = None):
    """Reconstruct infinite scipy Voronoi regions as finite polygons.

    Adapted from the standard scipy Voronoi finite-polygons recipe. Returns
    regions in input-point order and a vertex array.
    """
    if vor.points.shape[1] != 2:
        raise ValueError("ARTE Voronoi requires 2D coordinates")

    new_regions: list[list[int]] = []
    new_vertices = vor.vertices.tolist()
    center = vor.points.mean(axis=0)
    if radius is None:
        radius = float(np.ptp(vor.points, axis=0).max() * 4.0)

    all_ridges: dict[int, list[tuple[int, int, int]]] = {}
    for (p1, p2), (v1, v2) in zip(vor.ridge_points, vor.ridge_vertices):
        all_ridges.setdefault(int(p1), []).append((int(p2), int(v1), int(v2)))
        all_ridges.setdefault(int(p2), []).append((int(p1), int(v1), int(v2)))

    for p1, region_index in enumerate(vor.point_region):
        vertices = vor.regions[region_index]
        if vertices and all(v >= 0 for v in vertices):
            new_regions.append(list(vertices))
            continue

        ridges = all_ridges.get(p1, [])
        new_region = [v for v in vertices if v >= 0]
        for p2, v1, v2 in ridges:
            if v2 < 0:
                v1, v2 = v2, v1
            if v1 >= 0:
                continue

            tangent = vor.points[p2] - vor.points[p1]
            norm = np.linalg.norm(tangent)
            if norm == 0:
                continue
            tangent /= norm
            normal = np.array([-tangent[1], tangent[0]])
            midpoint = vor.points[[p1, p2]].mean(axis=0)
            direction = np.sign(np.dot(midpoint - center, normal)) * normal
            far_point = vor.vertices[v2] + direction * radius
            new_vertices.append(far_point.tolist())
            new_region.append(len(new_vertices) - 1)

        polygon_points = np.asarray([new_vertices[v] for v in new_region])
        polygon_center = polygon_points.mean(axis=0)
        angles = np.arctan2(
            polygon_points[:, 1] - polygon_center[1],
            polygon_points[:, 0] - polygon_center[0],
        )
        new_region = [new_region[i] for i in np.argsort(angles)]
        new_regions.append(new_region)

    return new_regions, np.asarray(new_vertices)


def _default_boundary(centroids: np.ndarray, event_points: np.ndarray | None = None):
    source = event_points if event_points is not None and len(event_points) >= 3 else centroids
    hull = MultiPoint([Point(float(x), float(y)) for x, y in source]).convex_hull
    # ~0.01 degree is roughly 1 km around Fortaleza. This is only a product
    # fallback; canonical snapshots should supply the actual study boundary.
    return hull.buffer(0.01)


def _build_voronoi_geojson(
    centroids: np.ndarray,
    *,
    boundary=None,
    event_points: np.ndarray | None = None,
) -> tuple[dict[str, Any], dict[str, list[str]]]:
    if centroids.ndim != 2 or centroids.shape[1] != 2:
        raise ValueError("centroids must have shape (K, 2) as [lon, lat]")
    if len(centroids) < 3:
        raise ValueError("at least 3 centroids are required to construct ARTE polygons")

    boundary_geom = boundary if boundary is not None else _default_boundary(centroids, event_points)
    vor = Voronoi(centroids)
    regions, vertices = _finite_voronoi_polygons_2d(vor)

    polygons: list[Polygon] = []
    features: list[dict[str, Any]] = []
    for idx, region in enumerate(regions):
        polygon = Polygon(vertices[region]).intersection(boundary_geom)
        if polygon.is_empty:
            polygon = Point(centroids[idx]).buffer(1e-5).intersection(boundary_geom)
        if polygon.geom_type == "GeometryCollection":
            polygon = unary_union([g for g in polygon.geoms if g.geom_type in {"Polygon", "MultiPolygon"}])
        polygons.append(polygon)
        features.append(
            {
                "type": "Feature",
                "id": f"A{idx + 1:02d}",
                "properties": {
                    "territory_id": f"A{idx + 1:02d}",
                    "centroid_lon": float(centroids[idx, 0]),
                    "centroid_lat": float(centroids[idx, 1]),
                },
                "geometry": mapping(polygon),
            }
        )

    neighbors: dict[str, list[str]] = {f"A{i + 1:02d}": [] for i in range(len(polygons))}
    for i, polygon_i in enumerate(polygons):
        id_i = f"A{i + 1:02d}"
        for j in range(i + 1, len(polygons)):
            polygon_j = polygons[j]
            # Voronoi neighbors share a boundary segment. A tiny tolerance
            # handles floating precision after clipping.
            if polygon_i.boundary.distance(polygon_j.boundary) <= 1e-9:
                id_j = f"A{j + 1:02d}"
                neighbors[id_i].append(id_j)
                neighbors[id_j].append(id_i)

    return {"type": "FeatureCollection", "features": features}, neighbors


@dataclass(frozen=True)
class ARTEGeometry:
    geometry_version: str
    centroids: tuple[tuple[float, float], ...]
    geojson: dict[str, Any]
    neighbors: dict[str, list[str]]
    config: dict[str, Any]
    provenance: dict[str, Any]
    created_at: str

    @classmethod
    def from_centroids(
        cls,
        centroids: Iterable[Iterable[float]],
        *,
        geometry_version: str,
        config: ARTEConfig,
        provenance: Mapping[str, Any] | None = None,
        study_boundary_geojson: Mapping[str, Any] | None = None,
        event_points: np.ndarray | None = None,
    ) -> "ARTEGeometry":
        array = np.asarray(list(centroids), dtype=float)
        if len(array) != config.k:
            raise ValueError(f"Expected {config.k} centroids, received {len(array)}")
        boundary = shape(study_boundary_geojson) if study_boundary_geojson else None
        geojson, neighbors = _build_voronoi_geojson(
            array,
            boundary=boundary,
            event_points=event_points,
        )
        return cls(
            geometry_version=str(geometry_version),
            centroids=tuple((float(x), float(y)) for x, y in array),
            geojson=geojson,
            neighbors=neighbors,
            config=config.to_dict(),
            provenance=dict(provenance or {}),
            created_at=datetime.now(timezone.utc).isoformat(),
        )

    @property
    def k(self) -> int:
        return len(self.centroids)

    @property
    def centroid_map(self) -> dict[str, dict[str, float]]:
        return {
            f"A{i + 1:02d}": {"lon": lon, "lat": lat}
            for i, (lon, lat) in enumerate(self.centroids)
        }

    def assign_points(self, points: np.ndarray) -> np.ndarray:
        """Assign [lon, lat] points to nearest ARTE centroid."""
        data = np.asarray(points, dtype=float)
        centers = np.asarray(self.centroids, dtype=float)
        distances = ((data[:, None, :] - centers[None, :, :]) ** 2).sum(axis=2)
        return distances.argmin(axis=1)

    def to_dict(self) -> dict[str, Any]:
        return {
            "geometry_version": self.geometry_version,
            "k": self.k,
            "centroids": [list(value) for value in self.centroids],
            "centroid_map": self.centroid_map,
            "geojson": self.geojson,
            "neighbors": self.neighbors,
            "config": self.config,
            "provenance": self.provenance,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, payload: Mapping[str, Any]) -> "ARTEGeometry":
        return cls(
            geometry_version=str(payload["geometry_version"]),
            centroids=tuple(tuple(map(float, value)) for value in payload["centroids"]),
            geojson=dict(payload["geojson"]),
            neighbors={str(k): [str(v) for v in values] for k, values in payload["neighbors"].items()},
            config=dict(payload["config"]),
            provenance=dict(payload.get("provenance") or {}),
            created_at=str(payload["created_at"]),
        )

    def save(self, path: str | Path) -> Path:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(self.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
        return target

    @classmethod
    def load(cls, path: str | Path) -> "ARTEGeometry":
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls.from_dict(payload)
