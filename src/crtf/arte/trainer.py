"""ARTE trainer for the CRTF product layer.

This implementation turns the qualification contract into executable product
code. It learns an explicit territorial representation from development years
only and emits an immutable ARTEGeometry snapshot.

Important: evaluation_year is never consulted during fit(). This is enforced
by filtering before KMeans initialization and objective computation.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from math import cos, exp, pi, sin
from pathlib import Path
from typing import Any, Mapping

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import roc_auc_score
from shapely.geometry import MultiPoint, Point, shape

from ..state_engine import StateEngine
from .config import ARTEConfig
from .geometry import ARTEGeometry
from .source_admission import assert_eligible_geo_source


COLUMN_ALIASES = {
    "city": ("cidade", "city", "municipio", "município"),
    "crime_type": ("tipo", "type", "crime_type", "natureza_grupo"),
    "date": ("data", "date", "event_date", "data_hora", "datetime"),
    "lat": ("latitude", "lat", "y"),
    "lon": ("longitude", "lon", "long", "lng", "x"),
}


def _find_column(columns, aliases: tuple[str, ...], logical_name: str) -> str:
    lookup = {str(column).strip().lower(): str(column) for column in columns}
    for alias in aliases:
        if alias.lower() in lookup:
            return lookup[alias.lower()]
    raise ValueError(
        f"Could not resolve {logical_name!r}. Expected one of {aliases}; "
        f"available columns={list(columns)}"
    )


def _normalize_text(series: pd.Series) -> pd.Series:
    return series.astype(str).str.normalize("NFKD").str.encode("ascii", errors="ignore").str.decode("ascii").str.upper().str.strip()


def _quadrimester_start(year: int, q: int) -> pd.Timestamp:
    month = 1 + (q - 1) * 4
    return pd.Timestamp(year=year, month=month, day=1)


def _quadrimester_end(year: int, q: int) -> pd.Timestamp:
    start = _quadrimester_start(year, q)
    return start + pd.DateOffset(months=4) - pd.Timedelta(seconds=1)


def _safe_auc(y_true: np.ndarray, scores: np.ndarray) -> float:
    if len(np.unique(y_true)) < 2:
        return 0.5
    return float(roc_auc_score(y_true, scores))


def _scheduled_geometric(start: float, end: float, step: int, total_steps: int) -> float:
    if total_steps <= 1:
        return float(end)
    fraction = step / (total_steps - 1)
    return float(start * ((end / start) ** fraction))


def _km_to_lonlat_delta(distance_km: float, angle_rad: float, latitude: float) -> tuple[float, float]:
    dy_km = distance_km * sin(angle_rad)
    dx_km = distance_km * cos(angle_rad)
    lat_delta = dy_km / 110.574
    lon_scale = max(111.320 * cos(latitude * pi / 180.0), 1e-6)
    lon_delta = dx_km / lon_scale
    return lon_delta, lat_delta


@dataclass(frozen=True)
class ARTEObjective:
    score: float
    temporal_score: float
    support: float
    largest_region_share: float
    yearly: dict[int, dict[str, float]]

    def to_dict(self) -> dict:
        return {
            "score": self.score,
            "temporal_score": self.temporal_score,
            "support": self.support,
            "largest_region_share": self.largest_region_share,
            "yearly": {str(year): metrics for year, metrics in self.yearly.items()},
        }


@dataclass(frozen=True)
class ARTEFitResult:
    geometry: ARTEGeometry
    initial_objective: ARTEObjective
    best_objective: ARTEObjective
    accepted_moves: int
    improving_moves: int

    def to_dict(self) -> dict:
        return {
            "geometry_version": self.geometry.geometry_version,
            "initial_objective": self.initial_objective.to_dict(),
            "best_objective": self.best_objective.to_dict(),
            "accepted_moves": self.accepted_moves,
            "improving_moves": self.improving_moves,
        }


class ARTETrainer:
    def __init__(self, config: ARTEConfig | None = None):
        self.config = config or ARTEConfig()
        self.state_engine = StateEngine(self.config.critical_threshold)

    def load_events_csv(
        self,
        path: str | Path,
        *,
        city: str = "FORTALEZA",
        crime_type: str = "CVLI",
    ) -> pd.DataFrame:
        """Load and normalize event points from the Report Preview CSV."""
        frame = pd.read_csv(path, low_memory=False)
        assert_eligible_geo_source(frame)
        city_col = _find_column(frame.columns, COLUMN_ALIASES["city"], "city")
        type_col = _find_column(frame.columns, COLUMN_ALIASES["crime_type"], "crime_type")
        date_col = _find_column(frame.columns, COLUMN_ALIASES["date"], "date")
        lat_col = _find_column(frame.columns, COLUMN_ALIASES["lat"], "latitude")
        lon_col = _find_column(frame.columns, COLUMN_ALIASES["lon"], "longitude")

        normalized_city = _normalize_text(frame[city_col])
        normalized_type = _normalize_text(frame[type_col])
        city_target = _normalize_text(pd.Series([city])).iloc[0]
        type_target = _normalize_text(pd.Series([crime_type])).iloc[0]

        selected = frame.loc[(normalized_city == city_target) & (normalized_type == type_target)].copy()
        selected["event_time"] = pd.to_datetime(selected[date_col], errors="coerce")
        selected["lat"] = pd.to_numeric(selected[lat_col], errors="coerce")
        selected["lon"] = pd.to_numeric(selected[lon_col], errors="coerce")
        selected = selected.dropna(subset=["event_time", "lat", "lon"])
        selected["year"] = selected["event_time"].dt.year.astype(int)
        selected["quadrimester"] = ((selected["event_time"].dt.month - 1) // 4 + 1).astype(int)
        selected = selected.loc[
            selected["year"].between(
                self.config.development_start_year,
                self.config.evaluation_year,
            )
        ].copy()
        selected = selected.sort_values(["event_time","lon","lat"],kind="mergesort").reset_index(drop=True)
        return selected[["event_time", "year", "quadrimester", "lon", "lat"]]

    def _development_frame(self, events: pd.DataFrame) -> pd.DataFrame:
        development = events.loc[
            events["year"].between(
                self.config.development_start_year,
                self.config.development_end_year,
            )
        ].copy()
        if development.empty:
            raise ValueError("No development events found for configured years.")
        if len(development) < self.config.k:
            raise ValueError(
                f"ARTE needs at least K={self.config.k} development events; found {len(development)}."
            )
        return development

    @staticmethod
    def _assign(points: np.ndarray, centroids: np.ndarray) -> np.ndarray:
        distances = ((points[:, None, :] - centroids[None, :, :]) ** 2).sum(axis=2)
        return distances.argmin(axis=1)

    def _period_counts(
        self,
        development: pd.DataFrame,
        assignments: np.ndarray,
        year: int,
        q: int,
        *,
        d60: bool,
    ) -> dict[str, float]:
        start = _quadrimester_start(year, q)
        end = start + pd.Timedelta(days=59, hours=23, minutes=59, seconds=59) if d60 else _quadrimester_end(year, q)
        mask = (development["event_time"] >= start) & (development["event_time"] <= end)
        labels = assignments[mask.to_numpy()]
        counts = np.bincount(labels, minlength=self.config.k).astype(float)
        return {f"A{i + 1:02d}": float(value) for i, value in enumerate(counts)}

    def _evaluate_centroids(self, development: pd.DataFrame, centroids: np.ndarray) -> ARTEObjective:
        points = development[["lon", "lat"]].to_numpy(dtype=float)
        assignments = self._assign(points, centroids)

        final_critical: dict[tuple[int, int], dict[str, bool]] = {}
        d60_rank: dict[tuple[int, int], dict[str, float]] = {}
        stability_by_period: dict[tuple[int, int], float] = {}
        auc_by_period: dict[tuple[int, int], float] = {}

        for year in range(self.config.development_start_year, self.config.development_end_year + 1):
            for q in (1, 2, 3):
                final_counts = self._period_counts(development, assignments, year, q, d60=False)
                partial_counts = self._period_counts(development, assignments, year, q, d60=True)
                final_ranks = self.state_engine.percentile_ranks(final_counts)
                partial_ranks = self.state_engine.percentile_ranks(partial_counts)
                final_flags = {
                    territory_id: rank >= self.config.critical_threshold
                    for territory_id, rank in final_ranks.items()
                }
                partial_flags = {
                    territory_id: rank >= self.config.critical_threshold
                    for territory_id, rank in partial_ranks.items()
                }
                ids = sorted(final_flags)
                y = np.array([1 if final_flags[i] else 0 for i in ids], dtype=int)
                scores = np.array([partial_ranks[i] for i in ids], dtype=float)
                pred = np.array([1 if partial_flags[i] else 0 for i in ids], dtype=int)

                key = (year, q)
                final_critical[key] = final_flags
                d60_rank[key] = partial_ranks
                auc_by_period[key] = _safe_auc(y, scores)
                stability_by_period[key] = float((pred == y).mean())

        yearly: dict[int, dict[str, float]] = {}
        for year in range(self.config.development_start_year + 1, self.config.development_end_year + 1):
            auc = float(np.mean([auc_by_period[(year, q)] for q in (1, 2, 3)]))
            stability = float(np.mean([stability_by_period[(year, q)] for q in (1, 2, 3)]))

            previous_flags: list[bool] = []
            current_flags: list[bool] = []
            for q in (1, 2, 3):
                previous = final_critical[(year - 1, q)]
                current = final_critical[(year, q)]
                for territory_id in sorted(current):
                    previous_flags.append(bool(previous[territory_id]))
                    current_flags.append(bool(current[territory_id]))

            prev = np.array(previous_flags, dtype=bool)
            curr = np.array(current_flags, dtype=bool)
            p_curr_given_prev = float(curr[prev].mean()) if prev.any() else 0.0
            p_curr_given_not_prev = float(curr[~prev].mean()) if (~prev).any() else 0.0
            inertia = p_curr_given_prev - p_curr_given_not_prev

            f_y = (
                self.config.weight_discrimination * auc
                + self.config.weight_inertia * inertia
                + self.config.weight_stability * stability
            )
            yearly[year] = {
                "discrimination_auc": auc,
                "inertia": float(inertia),
                "stability": stability,
                "F": float(f_y),
            }

        f_values = [metrics["F"] for metrics in yearly.values()]
        if not f_values:
            raise ValueError("ARTE objective requires at least two development years.")
        temporal_score = (
            self.config.weight_temporal_mean * float(np.mean(f_values))
            + self.config.weight_temporal_floor * float(np.min(f_values))
        )

        total_counts = np.bincount(assignments, minlength=self.config.k).astype(float)
        total_events = max(float(total_counts.sum()), 1.0)
        support = float((total_counts >= self.config.minimum_region_events).mean())
        largest_region_share = float(total_counts.max() / total_events)
        score = (
            self.config.weight_temporal_objective * temporal_score
            + self.config.weight_support * support
            - self.config.largest_region_penalty
            * max(0.0, largest_region_share - self.config.largest_region_soft_limit)
        )
        return ARTEObjective(
            score=float(score),
            temporal_score=float(temporal_score),
            support=support,
            largest_region_share=largest_region_share,
            yearly=yearly,
        )

    def initialize_kmeans(self, events: pd.DataFrame) -> np.ndarray:
        development = self._development_frame(events)
        points = development[["lon", "lat"]].to_numpy(dtype=float)
        model = KMeans(
            n_clusters=self.config.k,
            random_state=self.config.seed,
            n_init=self.config.kmeans_n_init,
        )
        model.fit(points)
        return np.asarray(model.cluster_centers_, dtype=float)

    def fit(
        self,
        events: pd.DataFrame,
        *,
        geometry_version: str | None = None,
        study_boundary_geojson: Mapping[str, Any] | None = None,
    ) -> ARTEFitResult:
        """Learn ARTE geometry using development data only."""
        development = self._development_frame(events)
        points = development[["lon", "lat"]].to_numpy(dtype=float)
        current = self.initialize_kmeans(events)
        current_objective = self._evaluate_centroids(development, current)
        initial_objective = current_objective
        best = current.copy()
        best_objective = current_objective

        if study_boundary_geojson:
            boundary = shape(study_boundary_geojson)
        else:
            boundary = MultiPoint([Point(float(x), float(y)) for x, y in points]).convex_hull.buffer(0.005)

        rng = np.random.default_rng(self.config.seed)
        accepted_moves = 0
        improving_moves = 0

        for step in range(self.config.annealing_iterations):
            temperature = _scheduled_geometric(
                self.config.temperature_initial,
                self.config.temperature_final,
                step,
                self.config.annealing_iterations,
            )
            displacement_km = _scheduled_geometric(
                self.config.displacement_initial_km,
                self.config.displacement_final_km,
                step,
                self.config.annealing_iterations,
            )
            candidate = current.copy()
            index = int(rng.integers(0, self.config.k))
            angle = float(rng.uniform(0.0, 2.0 * pi))
            lon_delta, lat_delta = _km_to_lonlat_delta(
                displacement_km,
                angle,
                latitude=float(current[index, 1]),
            )
            candidate[index, 0] += lon_delta
            candidate[index, 1] += lat_delta

            if not boundary.covers(Point(float(candidate[index, 0]), float(candidate[index, 1]))):
                continue

            candidate_objective = self._evaluate_centroids(development, candidate)
            delta = candidate_objective.score - current_objective.score
            accept = delta >= 0.0 or rng.random() < exp(delta / max(temperature, 1e-12))
            if not accept:
                continue

            accepted_moves += 1
            current = candidate
            current_objective = candidate_objective
            if candidate_objective.score > best_objective.score:
                improving_moves += 1
                best = candidate.copy()
                best_objective = candidate_objective

        version = geometry_version or (
            f"arte{self.config.k}-dev{self.config.development_start_year}-{self.config.development_end_year}"
            f"-seed{self.config.seed}-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}"
        )
        geometry = ARTEGeometry.from_centroids(
            best,
            geometry_version=version,
            config=self.config,
            provenance={
                "trainer": "ARTETrainer/product-v1",
                "fit_scope": "development_only",
                "development_start_year": self.config.development_start_year,
                "development_end_year": self.config.development_end_year,
                "evaluation_year_excluded_from_fit": self.config.evaluation_year,
                "development_event_count": int(len(development)),
                "initial_objective": initial_objective.to_dict(),
                "best_objective": best_objective.to_dict(),
                "accepted_moves": accepted_moves,
                "improving_moves": improving_moves,
            },
            study_boundary_geojson=study_boundary_geojson,
            event_points=points,
        )
        return ARTEFitResult(
            geometry=geometry,
            initial_objective=initial_objective,
            best_objective=best_objective,
            accepted_moves=accepted_moves,
            improving_moves=improving_moves,
        )

    def evaluate_year(self, events: pd.DataFrame, geometry: ARTEGeometry, year: int) -> dict[str, float]:
        """Evaluate a frozen geometry on one year without changing it."""
        if year < self.config.development_start_year:
            raise ValueError("year precedes configured dataset horizon")
        frame = events.loc[events["year"].between(year - 1, year)].copy()
        if frame.empty:
            raise ValueError(f"No events available for evaluation year {year}")
        points = frame[["lon", "lat"]].to_numpy(dtype=float)
        assignments = self._assign(points, np.asarray(geometry.centroids, dtype=float))

        aucs: list[float] = []
        stability_values: list[float] = []
        previous_flags: list[bool] = []
        current_flags: list[bool] = []

        for q in (1, 2, 3):
            def counts_for(target_year: int, d60: bool) -> dict[str, float]:
                start = _quadrimester_start(target_year, q)
                end = start + pd.Timedelta(days=59, hours=23, minutes=59, seconds=59) if d60 else _quadrimester_end(target_year, q)
                mask = (frame["event_time"] >= start) & (frame["event_time"] <= end)
                labels = assignments[mask.to_numpy()]
                counts = np.bincount(labels, minlength=self.config.k).astype(float)
                return {f"A{i + 1:02d}": float(value) for i, value in enumerate(counts)}

            prev_ranks = self.state_engine.percentile_ranks(counts_for(year - 1, False))
            final_ranks = self.state_engine.percentile_ranks(counts_for(year, False))
            d60_ranks = self.state_engine.percentile_ranks(counts_for(year, True))
            ids = sorted(final_ranks)
            y_true = np.array([final_ranks[i] >= self.config.critical_threshold for i in ids], dtype=int)
            scores = np.array([d60_ranks[i] for i in ids], dtype=float)
            y_d60 = np.array([d60_ranks[i] >= self.config.critical_threshold for i in ids], dtype=int)
            aucs.append(_safe_auc(y_true, scores))
            stability_values.append(float((y_true == y_d60).mean()))
            previous_flags.extend(prev_ranks[i] >= self.config.critical_threshold for i in ids)
            current_flags.extend(final_ranks[i] >= self.config.critical_threshold for i in ids)

        prev = np.asarray(previous_flags, dtype=bool)
        curr = np.asarray(current_flags, dtype=bool)
        inertia = (float(curr[prev].mean()) if prev.any() else 0.0) - (
            float(curr[~prev].mean()) if (~prev).any() else 0.0
        )
        return {
            "year": int(year),
            "discrimination_auc": float(np.mean(aucs)),
            "inertia": float(inertia),
            "stability": float(np.mean(stability_values)),
            "geometry_version": geometry.geometry_version,
        }
