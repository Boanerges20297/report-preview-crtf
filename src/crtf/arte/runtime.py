"""Operational runtime over a frozen ARTE geometry.

This runtime applies a versioned G_t to the observed event stream. It emits:
1) an official CRTF state snapshot using a homologous, progress-matched
   reference period; and
2) a rolling visual timeline for the moving criticality-cloud overlay.

The visual timeline is explicitly separate from the official state semantics.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from ..flow_field import CriticalityFlowEngine
from ..state_engine import StateEngine
from .config import ARTEConfig
from .geometry import ARTEGeometry
from .operational import ARTEOperationalTrainer
from .registry import ARTERegistry
from .sync import ARTEDataSignature
from .trainer import _quadrimester_end, _quadrimester_start


@dataclass(frozen=True)
class OfficialStateSnapshot:
    geometry_version: str
    as_of: str
    period_id: str
    reference_period_id: str
    elapsed_days: int
    territories: tuple[dict[str, Any], ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "geometry_version": self.geometry_version,
            "as_of": self.as_of,
            "period_id": self.period_id,
            "reference_period_id": self.reference_period_id,
            "elapsed_days": self.elapsed_days,
            "state_semantics": "CRTF official homologous progress-matched state",
            "territories": list(self.territories),
        }


class ARTELiveRuntime:
    def __init__(
        self,
        *,
        csv_path: str | Path,
        registry_path: str | Path,
        city: str = "FORTALEZA",
        crime_type: str = "CVLI",
    ):
        self.csv_path = Path(csv_path)
        self.registry = ARTERegistry(registry_path)
        self.city = city
        self.crime_type = crime_type
        self._cache_key: tuple | None = None
        self._cache: tuple[ARTEGeometry, pd.DataFrame, np.ndarray] | None = None

    def _load(self) -> tuple[ARTEGeometry, pd.DataFrame, np.ndarray]:
        geometry = self.registry.load_latest()
        config = ARTEConfig(**geometry.config)
        trainer = ARTEOperationalTrainer(config)

        csv_mtime = self.csv_path.stat().st_mtime_ns if self.csv_path.exists() else None
        csv_size = self.csv_path.stat().st_size if self.csv_path.exists() else None
        key = (geometry.geometry_version, csv_mtime, csv_size, self.city, self.crime_type)
        if self._cache is not None and self._cache_key == key:
            return self._cache

        events = trainer.load_events_csv(
            self.csv_path,
            city=self.city,
            crime_type=self.crime_type,
        )
        points = events[["lon", "lat"]].to_numpy(dtype=float)
        assignments = geometry.assign_points(points)
        self._cache_key = key
        self._cache = (geometry, events, assignments)
        return self._cache

    @staticmethod
    def _territory_counts(
        events: pd.DataFrame,
        assignments: np.ndarray,
        k: int,
        start: pd.Timestamp,
        end: pd.Timestamp,
    ) -> dict[str, float]:
        mask = (events["event_time"] >= start) & (events["event_time"] <= end)
        labels = assignments[mask.to_numpy()]
        counts = np.bincount(labels, minlength=k).astype(float)
        return {f"A{i + 1:02d}": float(value) for i, value in enumerate(counts)}

    @staticmethod
    def _period_for(timestamp: pd.Timestamp) -> tuple[int, int]:
        return int(timestamp.year), int((timestamp.month - 1) // 4 + 1)

    def official_state_snapshot(self, as_of=None) -> OfficialStateSnapshot:
        geometry, events, assignments = self._load()
        config = ARTEConfig(**geometry.config)
        engine = StateEngine(config.critical_threshold)

        observed_max = pd.Timestamp(events["event_time"].max())
        cutoff = pd.Timestamp(as_of) if as_of is not None else observed_max
        cutoff = min(cutoff, observed_max)
        year, q = self._period_for(cutoff)
        current_start = _quadrimester_start(year, q)
        elapsed = cutoff - current_start
        elapsed_days = int(elapsed.total_seconds() // 86400) + 1

        reference_start = _quadrimester_start(year - 1, q)
        reference_end = min(reference_start + elapsed, _quadrimester_end(year - 1, q))

        current_counts = self._territory_counts(
            events, assignments, geometry.k, current_start, cutoff
        )
        reference_counts = self._territory_counts(
            events, assignments, geometry.k, reference_start, reference_end
        )
        current_ranks = engine.percentile_ranks(current_counts)
        reference_ranks = engine.percentile_ranks(reference_counts)

        territories = []
        for territory_id in sorted(current_ranks):
            state = engine.state_from_ranks(
                territory_id,
                previous_rank=reference_ranks[territory_id],
                current_rank=current_ranks[territory_id],
            )
            payload = state.to_dict()
            payload.update(
                {
                    "reference_count": reference_counts[territory_id],
                    "current_count": current_counts[territory_id],
                    "centroid": geometry.centroid_map[territory_id],
                }
            )
            territories.append(payload)

        return OfficialStateSnapshot(
            geometry_version=geometry.geometry_version,
            as_of=cutoff.isoformat(),
            period_id=f"{year}Q{q}",
            reference_period_id=f"{year - 1}Q{q}",
            elapsed_days=elapsed_days,
            territories=tuple(territories),
        )

    def cloud_timeline(
        self,
        *,
        as_of=None,
        window_days: int = 14,
        step_days: int = 7,
        frames: int = 12,
    ) -> list[dict[str, Any]]:
        """Build rolling visual frames over the frozen ARTE geometry.

        Each frame uses a rolling rank field. Its displayed transition state is
        a VISUAL transition between consecutive rolling windows, not the
        official CRTF state. The official state is provided separately by
        official_state_snapshot().
        """
        if window_days < 1 or step_days < 1 or frames < 2:
            raise ValueError("window_days and step_days must be >=1; frames must be >=2")

        geometry, events, assignments = self._load()
        config = ARTEConfig(**geometry.config)
        engine = StateEngine(config.critical_threshold)
        flow_engine = CriticalityFlowEngine()

        observed_max = pd.Timestamp(events["event_time"].max())
        cutoff = pd.Timestamp(as_of) if as_of is not None else observed_max
        cutoff = min(cutoff, observed_max)

        frame_ends = [
            cutoff - pd.Timedelta(days=step_days * offset)
            for offset in reversed(range(frames))
        ]

        rank_frames: list[tuple[pd.Timestamp, dict[str, float], dict[str, float]]] = []
        for end in frame_ends:
            start = end - pd.Timedelta(days=window_days - 1)
            counts = self._territory_counts(events, assignments, geometry.k, start, end)
            ranks = engine.percentile_ranks(counts)
            rank_frames.append((end, counts, ranks))

        result: list[dict[str, Any]] = []
        for index in range(1, len(rank_frames)):
            previous_end, previous_counts, previous_ranks = rank_frames[index - 1]
            current_end, current_counts, current_ranks = rank_frames[index]

            visual_states = [
                engine.state_from_ranks(
                    territory_id,
                    previous_rank=previous_ranks[territory_id],
                    current_rank=current_ranks[territory_id],
                )
                for territory_id in sorted(current_ranks)
            ]
            delta_ranks = {
                territory_id: current_ranks[territory_id] - previous_ranks[territory_id]
                for territory_id in current_ranks
            }
            field = flow_engine.derive(
                visual_states,
                geometry.centroid_map,
                geometry.neighbors,
                geometry_version=geometry.geometry_version,
                period_id=current_end.date().isoformat(),
                flow_delta_ranks=delta_ranks,
                flow_reference=f"rolling-{window_days}d-step-{step_days}d",
            ).to_dict()

            territory_payload = {item["territory_id"]: item for item in field["territories"]}
            for territory_id in territory_payload:
                territory_payload[territory_id]["window_count"] = current_counts[territory_id]
                territory_payload[territory_id]["window_rank"] = current_ranks[territory_id]

            result.append(
                {
                    "frame_index": index - 1,
                    "window_days": window_days,
                    "step_days": step_days,
                    "previous_end": previous_end.isoformat(),
                    "current_end": current_end.isoformat(),
                    "state_semantics": "visual rolling-window transition; not official CRTF state",
                    "field": {
                        **field,
                        "territories": list(territory_payload.values()),
                    },
                }
            )
        return result

    def bundle(
        self,
        *,
        as_of=None,
        window_days: int = 14,
        step_days: int = 7,
        frames: int = 12,
    ) -> dict[str, Any]:
        geometry, events, _ = self._load()
        official = self.official_state_snapshot(as_of=as_of)
        timeline = self.cloud_timeline(
            as_of=as_of,
            window_days=window_days,
            step_days=step_days,
            frames=frames,
        )

        source_signature = ARTEDataSignature.from_events(
            events,
            city=self.city,
            crime_type=self.crime_type,
        )
        snapshot_signature = (geometry.provenance or {}).get("source_signature") or {}
        snapshot_fingerprint = snapshot_signature.get("fingerprint")
        source_synchronized = snapshot_fingerprint == source_signature.fingerprint

        return {
            "framework": "CRTF",
            "territorial_layer": "ARTE",
            "geometry_version": geometry.geometry_version,
            "geometry": geometry.geojson,
            "neighbors": geometry.neighbors,
            "source_sync": {
                "synchronized": source_synchronized,
                "current_fingerprint": source_signature.fingerprint,
                "geometry_fingerprint": snapshot_fingerprint,
                "source_contract": (geometry.provenance or {}).get("source_contract"),
            },
            "data": {
                "csv": str(self.csv_path.as_posix()),
                "city": self.city,
                "crime_type": self.crime_type,
                "event_count": int(len(events)),
                "min_event_time": events["event_time"].min().isoformat(),
                "max_event_time": events["event_time"].max().isoformat(),
            },
            "official_state": official.to_dict(),
            "cloud_timeline": timeline,
            "visual_contract": (
                "Cloud motion is a derived rolling criticality-gradient overlay. "
                "It does not replace the official CRTF state and is not a causal crime-flow claim."
            ),
        }
