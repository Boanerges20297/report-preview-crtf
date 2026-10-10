"""Derived directional field for CRTF visual overlays.

This module does NOT infer causal movement of crime events. It converts
observable changes in territorial criticality into an auditable vector field
that a frontend may render as a moving cloud/radar-like overlay.

Contract:
- CRTF state remains the operational/scientific output.
- The flow field is a derived visualization layer.
- Geometry is explicitly versioned so a field is always tied to the G_t that
  generated it.
- The temporal reference used to animate the cloud is explicit and may differ
  from the temporal reference used to define the official CRTF state.
"""

from dataclasses import dataclass
from math import cos, hypot, radians
from typing import Iterable, Mapping

from .domain import TerritoryState

EARTH_RADIUS_M = 6_371_000.0


@dataclass(frozen=True)
class FlowVector:
    territory_id: str
    lon: float
    lat: float
    previous_rank: float
    current_rank: float
    delta_rank: float
    state: str
    vx: float
    vy: float
    magnitude: float
    flow_strength: float
    coherence: float

    def to_dict(self) -> dict:
        return {
            "territory_id": self.territory_id,
            "centroid": {"lon": self.lon, "lat": self.lat},
            # previous_rank below is the official CRTF state reference.
            "previous_rank": self.previous_rank,
            "current_rank": self.current_rank,
            # delta_rank is the explicitly selected visual-flow reference.
            "delta_rank": self.delta_rank,
            "state": self.state,
            "vector": {"x": self.vx, "y": self.vy},
            "magnitude": self.magnitude,
            "flow_strength": self.flow_strength,
            "coherence": self.coherence,
            "cloud_intensity": self.current_rank,
        }


@dataclass(frozen=True)
class CriticalityFlowField:
    geometry_version: str
    period_id: str
    flow_reference: str
    vectors: tuple[FlowVector, ...]

    def to_dict(self) -> dict:
        return {
            "geometry_version": self.geometry_version,
            "period_id": self.period_id,
            "flow_reference": self.flow_reference,
            "semantic_contract": (
                "directional gradient of relative criticality change; "
                "not causal migration of crime events"
            ),
            "territories": [vector.to_dict() for vector in self.vectors],
        }


class CriticalityFlowEngine:
    """Build a spatial gradient field from CRTF territorial observations."""

    def __init__(self, min_distance_m: float = 1.0):
        self.min_distance_m = max(float(min_distance_m), 1e-6)

    def _unit_vector(
        self,
        origin: tuple[float, float],
        target: tuple[float, float],
    ) -> tuple[float, float, float]:
        """Approximate local lon/lat displacement in metres and normalize it."""

        lon1, lat1 = origin
        lon2, lat2 = target
        mean_lat = radians((lat1 + lat2) / 2.0)
        dx = EARTH_RADIUS_M * radians(lon2 - lon1) * cos(mean_lat)
        dy = EARTH_RADIUS_M * radians(lat2 - lat1)
        distance = hypot(dx, dy)
        if distance < self.min_distance_m:
            raise ValueError("Distinct neighboring territories cannot share the same centroid.")
        return dx / distance, dy / distance, distance

    @staticmethod
    def _normalize_centroids(
        centroids: Mapping[str, Mapping[str, float]],
    ) -> dict[str, tuple[float, float]]:
        normalized: dict[str, tuple[float, float]] = {}
        for territory_id, point in centroids.items():
            if not isinstance(point, Mapping) or "lon" not in point or "lat" not in point:
                raise ValueError(
                    f"centroids[{territory_id!r}] must contain numeric lon and lat fields."
                )
            normalized[str(territory_id)] = (float(point["lon"]), float(point["lat"]))
        return normalized

    def derive(
        self,
        states: Iterable[TerritoryState],
        centroids: Mapping[str, Mapping[str, float]],
        neighbors: Mapping[str, Iterable[str]],
        *,
        geometry_version: str = "unversioned",
        period_id: str = "unspecified",
        flow_delta_ranks: Mapping[str, float] | None = None,
        flow_reference: str = "state-reference",
    ) -> CriticalityFlowField:
        """Derive the visual flow field for one geometry snapshot and period.

        The official state may use one temporal reference (for example the
        homologous period in the previous year), while the moving-cloud layer
        may use another (for example the immediately previous quadrimester).
        When flow_delta_ranks is supplied, those explicit deltas drive the
        vector field without changing the official CRTF state.

        For territory i, the local contribution of neighbor j is proportional
        to (delta_j - delta_i) and points from i toward j. Contributions are
        inverse-distance weighted. The resulting vector points toward the
        neighboring direction where relative criticality is increasing more
        strongly.

        Coherence approaches 1 when neighboring evidence agrees on one
        direction and 0 when contributions cancel each other.
        """

        state_by_id = {state.territory_id: state for state in states}
        if not state_by_id:
            return CriticalityFlowField(
                str(geometry_version), str(period_id), str(flow_reference), tuple()
            )

        centroid_by_id = self._normalize_centroids(centroids)
        missing_centroids = sorted(set(state_by_id) - set(centroid_by_id))
        if missing_centroids:
            raise ValueError(f"Missing centroids for territories: {missing_centroids}")

        if flow_delta_ranks is None:
            delta = {
                territory_id: state.current_rank - state.previous_rank
                for territory_id, state in state_by_id.items()
            }
        else:
            normalized_delta = {str(k): float(v) for k, v in flow_delta_ranks.items()}
            missing_delta = sorted(set(state_by_id) - set(normalized_delta))
            if missing_delta:
                raise ValueError(f"Missing flow deltas for territories: {missing_delta}")
            delta = {territory_id: normalized_delta[territory_id] for territory_id in state_by_id}

        raw: list[dict] = []
        for territory_id in sorted(state_by_id):
            state = state_by_id[territory_id]
            neighbor_ids = [str(value) for value in neighbors.get(territory_id, [])]

            sum_x = 0.0
            sum_y = 0.0
            sum_weight = 0.0
            sum_contribution_norm = 0.0

            for neighbor_id in neighbor_ids:
                if neighbor_id == territory_id:
                    continue
                if neighbor_id not in state_by_id:
                    raise ValueError(
                        f"Neighbor {neighbor_id!r} of {territory_id!r} has no CRTF state."
                    )
                if neighbor_id not in centroid_by_id:
                    raise ValueError(
                        f"Neighbor {neighbor_id!r} of {territory_id!r} has no centroid."
                    )

                ux, uy, distance_m = self._unit_vector(
                    centroid_by_id[territory_id], centroid_by_id[neighbor_id]
                )
                weight = 1.0 / max(distance_m, self.min_distance_m)
                gradient = delta[neighbor_id] - delta[territory_id]
                contribution_x = weight * gradient * ux
                contribution_y = weight * gradient * uy

                sum_x += contribution_x
                sum_y += contribution_y
                sum_weight += weight
                sum_contribution_norm += hypot(contribution_x, contribution_y)

            if sum_weight > 0.0:
                vx = sum_x / sum_weight
                vy = sum_y / sum_weight
            else:
                vx = 0.0
                vy = 0.0

            magnitude = hypot(vx, vy)
            coherence = (
                min(1.0, hypot(sum_x, sum_y) / sum_contribution_norm)
                if sum_contribution_norm > 0.0
                else 0.0
            )

            lon, lat = centroid_by_id[territory_id]
            raw.append(
                {
                    "territory_id": territory_id,
                    "lon": lon,
                    "lat": lat,
                    "previous_rank": state.previous_rank,
                    "current_rank": state.current_rank,
                    "delta_rank": delta[territory_id],
                    "state": state.state.value,
                    "vx": vx,
                    "vy": vy,
                    "magnitude": magnitude,
                    "coherence": coherence,
                }
            )

        max_magnitude = max((item["magnitude"] for item in raw), default=0.0)
        vectors = tuple(
            FlowVector(
                territory_id=item["territory_id"],
                lon=item["lon"],
                lat=item["lat"],
                previous_rank=item["previous_rank"],
                current_rank=item["current_rank"],
                delta_rank=item["delta_rank"],
                state=item["state"],
                vx=item["vx"],
                vy=item["vy"],
                magnitude=item["magnitude"],
                flow_strength=(item["magnitude"] / max_magnitude if max_magnitude > 0.0 else 0.0),
                coherence=item["coherence"],
            )
            for item in raw
        )
        return CriticalityFlowField(
            str(geometry_version), str(period_id), str(flow_reference), vectors
        )
