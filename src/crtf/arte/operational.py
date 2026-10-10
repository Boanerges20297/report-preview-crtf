"""Operational ARTE training over all information available at runtime.

At runtime t, every valid event observed up to t may inform G_t. Fortaleza
operations are always constrained by the official IBGE municipal boundary.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import exp, pi
from pathlib import Path
from typing import Any, Mapping

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from shapely.geometry import Point, shape

from ..boundary import filter_events_to_boundary, load_fortaleza_boundary
from .geometry import ARTEGeometry
from .source_admission import assert_eligible_geo_source
from .trainer import (
    ARTEFitResult,
    ARTEObjective,
    ARTETrainer,
    COLUMN_ALIASES,
    _find_column,
    _km_to_lonlat_delta,
    _normalize_text,
    _quadrimester_end,
    _quadrimester_start,
    _safe_auc,
    _scheduled_geometric,
)


@dataclass(frozen=True)
class OperationalPeriodMetric:
    year: int
    quadrimester: int
    discrimination_auc: float
    inertia: float
    stability: float
    F: float

    def to_dict(self) -> dict:
        return {
            "year": self.year,
            "quadrimester": self.quadrimester,
            "discrimination_auc": self.discrimination_auc,
            "inertia": self.inertia,
            "stability": self.stability,
            "F": self.F,
        }


class ARTEOperationalTrainer(ARTETrainer):
    """Learn versioned G_t from observations available up to a runtime cutoff."""

    def load_events_csv(
        self,
        path: str | Path,
        *,
        city: str = "FORTALEZA",
        crime_type: str = "CVLI",
    ) -> pd.DataFrame:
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

        selected = frame.loc[
            (normalized_city == city_target) & (normalized_type == type_target)
        ].copy()
        selected["event_time"] = pd.to_datetime(selected[date_col], errors="coerce")
        selected["lat"] = pd.to_numeric(selected[lat_col], errors="coerce")
        selected["lon"] = pd.to_numeric(selected[lon_col], errors="coerce")
        selected = selected.dropna(subset=["event_time", "lat", "lon"])
        selected["year"] = selected["event_time"].dt.year.astype(int)
        selected["quadrimester"] = ((selected["event_time"].dt.month - 1) // 4 + 1).astype(int)
        selected = selected[["event_time", "year", "quadrimester", "lon", "lat"]]

        if city_target == "FORTALEZA":
            selected = filter_events_to_boundary(selected, load_fortaleza_boundary())

        return selected.sort_values(["event_time","lon","lat"],kind="mergesort").reset_index(drop=True)

    def _working_frame(self, events: pd.DataFrame, as_of=None) -> tuple[pd.DataFrame, pd.Timestamp]:
        if events.empty:
            raise ValueError("No events available for ARTE operational training.")
        cutoff = pd.Timestamp(as_of) if as_of is not None else pd.Timestamp(events["event_time"].max())
        if cutoff.tzinfo is not None:
            cutoff = cutoff.tz_convert(None)
        working = events.loc[events["event_time"] <= cutoff].copy()
        if len(working) < self.config.k:
            raise ValueError(
                f"ARTE needs at least K={self.config.k} observed events before cutoff; found {len(working)}."
            )
        return working.sort_values("event_time").reset_index(drop=True), cutoff

    @staticmethod
    def _completed_periods(frame: pd.DataFrame, cutoff: pd.Timestamp) -> list[tuple[int, int]]:
        periods: list[tuple[int, int]] = []
        min_year = int(frame["year"].min())
        max_year = int(frame["year"].max())
        for year in range(min_year, max_year + 1):
            for q in (1, 2, 3):
                if _quadrimester_end(year, q) <= cutoff:
                    periods.append((year, q))
        return periods

    def _counts_for_period(
        self,
        frame: pd.DataFrame,
        assignments: np.ndarray,
        year: int,
        q: int,
        *,
        d60: bool,
    ) -> dict[str, float]:
        start = _quadrimester_start(year, q)
        end = (
            start + pd.Timedelta(days=59, hours=23, minutes=59, seconds=59)
            if d60
            else _quadrimester_end(year, q)
        )
        mask = (frame["event_time"] >= start) & (frame["event_time"] <= end)
        labels = assignments[mask.to_numpy()]
        counts = np.bincount(labels, minlength=self.config.k).astype(float)
        return {f"A{i + 1:02d}": float(value) for i, value in enumerate(counts)}

    def _evaluate_operational(
        self,
        frame: pd.DataFrame,
        centroids: np.ndarray,
        cutoff: pd.Timestamp,
    ) -> ARTEObjective:
        points = frame[["lon", "lat"]].to_numpy(dtype=float)
        assignments = self._assign(points, centroids)
        completed = set(self._completed_periods(frame, cutoff))

        ranks_final: dict[tuple[int, int], dict[str, float]] = {}
        period_metrics: dict[int, dict[str, float]] = {}
        metric_index = 0

        for year, q in sorted(completed):
            final_counts = self._counts_for_period(frame, assignments, year, q, d60=False)
            partial_counts = self._counts_for_period(frame, assignments, year, q, d60=True)
            final_ranks = self.state_engine.percentile_ranks(final_counts)
            d60_ranks = self.state_engine.percentile_ranks(partial_counts)
            ranks_final[(year, q)] = final_ranks

            homologous = (year - 1, q)
            if homologous not in completed or homologous not in ranks_final:
                continue

            ids = sorted(final_ranks)
            final_flags = np.array(
                [final_ranks[i] >= self.config.critical_threshold for i in ids], dtype=bool
            )
            partial_flags = np.array(
                [d60_ranks[i] >= self.config.critical_threshold for i in ids], dtype=bool
            )
            scores = np.array([d60_ranks[i] for i in ids], dtype=float)
            previous_flags = np.array(
                [ranks_final[homologous][i] >= self.config.critical_threshold for i in ids],
                dtype=bool,
            )

            auc = _safe_auc(final_flags.astype(int), scores)
            stability = float((partial_flags == final_flags).mean())
            p_curr_given_prev = float(final_flags[previous_flags].mean()) if previous_flags.any() else 0.0
            p_curr_given_not_prev = (
                float(final_flags[~previous_flags].mean()) if (~previous_flags).any() else 0.0
            )
            inertia = p_curr_given_prev - p_curr_given_not_prev
            f_period = (
                self.config.weight_discrimination * auc
                + self.config.weight_inertia * inertia
                + self.config.weight_stability * stability
            )
            metric_index += 1
            period_metrics[metric_index] = {
                "year": float(year),
                "quadrimester": float(q),
                "discrimination_auc": float(auc),
                "inertia": float(inertia),
                "stability": float(stability),
                "F": float(f_period),
            }

        f_values = [metrics["F"] for metrics in period_metrics.values()]
        if not f_values:
            raise ValueError(
                "Operational ARTE needs at least one completed quadrimester with a completed homologous period in the previous year."
            )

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
            yearly=period_metrics,
        )

    def initialize_operational_kmeans(self, frame: pd.DataFrame) -> np.ndarray:
        points = frame[["lon", "lat"]].to_numpy(dtype=float)
        model = KMeans(
            n_clusters=self.config.k,
            random_state=self.config.seed,
            n_init=self.config.kmeans_n_init,
        )
        model.fit(points)
        return np.asarray(model.cluster_centers_, dtype=float)

    @staticmethod
    def _centroids_inside_boundary(
        centroids: np.ndarray,
        event_points: np.ndarray,
        boundary,
    ) -> np.ndarray:
        """Replace any centroid outside a concave boundary by its nearest observed event."""
        adjusted = np.asarray(centroids, dtype=float).copy()
        for idx, (lon, lat) in enumerate(adjusted):
            if boundary.covers(Point(float(lon), float(lat))):
                continue
            distances = ((event_points - adjusted[idx]) ** 2).sum(axis=1)
            adjusted[idx] = event_points[int(np.argmin(distances))]
        return adjusted

    def fit_operational(
        self,
        events: pd.DataFrame,
        *,
        as_of=None,
        geometry_version: str | None = None,
        study_boundary_geojson: Mapping[str, Any] | None = None,
    ) -> ARTEFitResult:
        """Learn G_t strictly inside an explicit official study boundary."""
        if not study_boundary_geojson:
            raise ValueError(
                "Operational ARTE requires an explicit study boundary; "
                "convex-hull fallback is forbidden."
            )

        frame, cutoff = self._working_frame(events, as_of=as_of)
        boundary = shape(study_boundary_geojson)
        points = frame[["lon", "lat"]].to_numpy(dtype=float)

        outside = [
            (float(lon), float(lat))
            for lon, lat in points
            if not boundary.covers(Point(float(lon), float(lat)))
        ]
        if outside:
            raise ValueError(
                f"Operational ARTE received {len(outside)} event(s) outside the official study boundary."
            )

        current = self.initialize_operational_kmeans(frame)
        current = self._centroids_inside_boundary(current, points, boundary)
        current_objective = self._evaluate_operational(frame, current, cutoff)
        initial_objective = current_objective
        best = current.copy()
        best_objective = current_objective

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

            candidate_objective = self._evaluate_operational(frame, candidate, cutoff)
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

        cutoff_label = cutoff.strftime("%Y%m%dT%H%M%S")
        version = geometry_version or f"arte{self.config.k}-operational-{cutoff_label}-seed{self.config.seed}"
        completed_periods = self._completed_periods(frame, cutoff)
        geometry = ARTEGeometry.from_centroids(
            best,
            geometry_version=version,
            config=self.config,
            provenance={
                "trainer": "ARTEOperationalTrainer",
                "fit_scope": "all_observed_events_up_to_cutoff",
                "study_boundary": "required_explicit_boundary",
                "cutoff": cutoff.isoformat(),
                "observed_event_count": int(len(frame)),
                "min_event_time": frame["event_time"].min().isoformat(),
                "max_event_time": frame["event_time"].max().isoformat(),
                "completed_periods_used_for_temporal_objective": [
                    f"{year}Q{q}" for year, q in completed_periods
                ],
                "open_period_policy": (
                    "open-period events may influence spatial representation/support; "
                    "open periods are excluded from metrics requiring final state"
                ),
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
