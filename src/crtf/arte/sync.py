"""Synchronize operational ARTE geometry with the consolidated operational feed."""

from __future__ import annotations

from dataclasses import dataclass, replace
from hashlib import sha256
from pathlib import Path
from typing import Any, Mapping

import pandas as pd

from ..boundary import filter_events_to_boundary, load_fortaleza_boundary
from ..paths import SOURCE_CONTRACT
from .config import ARTEConfig
from .operational import ARTEOperationalTrainer
from .registry import ARTERegistry
from .trainer import ARTEFitResult


@dataclass(frozen=True)
class ARTEDataSignature:
    event_count: int
    min_event_time: str
    max_event_time: str
    fingerprint: str
    city: str
    crime_type: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "event_count": self.event_count,
            "min_event_time": self.min_event_time,
            "max_event_time": self.max_event_time,
            "fingerprint": self.fingerprint,
            "city": self.city,
            "crime_type": self.crime_type,
        }

    @classmethod
    def from_events(cls, events: pd.DataFrame, *, city: str, crime_type: str) -> "ARTEDataSignature":
        if events.empty:
            raise ValueError("Cannot build ARTE data signature from an empty event set.")
        canonical = events[["event_time", "lon", "lat"]].copy()
        canonical["event_time"] = pd.to_datetime(canonical["event_time"], errors="raise")
        canonical["lon"] = pd.to_numeric(canonical["lon"], errors="raise").round(7)
        canonical["lat"] = pd.to_numeric(canonical["lat"], errors="raise").round(7)
        canonical = canonical.sort_values(["event_time", "lon", "lat"], kind="mergesort").reset_index(drop=True)

        digest = sha256()
        for row in canonical.itertuples(index=False):
            timestamp = pd.Timestamp(row.event_time)
            if timestamp.tzinfo is not None:
                timestamp = timestamp.tz_convert(None)
            digest.update(f"{timestamp.isoformat()}|{float(row.lon):.7f}|{float(row.lat):.7f}\n".encode("utf-8"))

        min_time = pd.Timestamp(canonical["event_time"].min())
        max_time = pd.Timestamp(canonical["event_time"].max())
        if min_time.tzinfo is not None:
            min_time = min_time.tz_convert(None)
        if max_time.tzinfo is not None:
            max_time = max_time.tz_convert(None)

        return cls(
            event_count=int(len(canonical)),
            min_event_time=min_time.isoformat(),
            max_event_time=max_time.isoformat(),
            fingerprint=digest.hexdigest(),
            city=str(city).upper(),
            crime_type=str(crime_type).upper(),
        )


@dataclass(frozen=True)
class ARTESyncReport:
    changed: bool
    reason: str
    source_signature: ARTEDataSignature
    previous_geometry_version: str | None
    geometry_version: str | None
    snapshot_path: str | None
    initial_objective: float | None = None
    best_objective: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "changed": self.changed,
            "reason": self.reason,
            "source_signature": self.source_signature.to_dict(),
            "previous_geometry_version": self.previous_geometry_version,
            "geometry_version": self.geometry_version,
            "snapshot_path": self.snapshot_path,
            "initial_objective": self.initial_objective,
            "best_objective": self.best_objective,
        }


class ARTESynchronizer:
    """Synchronize versioned G_t from the current consolidated data contract."""

    def __init__(
        self,
        *,
        csv_path: str | Path,
        registry_path: str | Path,
        city: str = "FORTALEZA",
        crime_type: str = "CVLI",
        config: ARTEConfig | None = None,
        study_boundary_geojson: Mapping[str, Any] | None = None,
    ):
        self.csv_path = Path(csv_path)
        self.registry = ARTERegistry(registry_path)
        self.city = city
        self.crime_type = crime_type
        self.config = config or ARTEConfig()
        self.trainer = ARTEOperationalTrainer(self.config)
        self.study_boundary_geojson = dict(study_boundary_geojson or load_fortaleza_boundary())

    def load_events(self) -> pd.DataFrame:
        if not self.csv_path.exists():
            raise FileNotFoundError(f"Operational consolidated CSV not found: {self.csv_path}")
        events = self.trainer.load_events_csv(self.csv_path, city=self.city, crime_type=self.crime_type)
        events = filter_events_to_boundary(events, self.study_boundary_geojson)
        if events.empty:
            raise ValueError(f"No valid in-boundary {self.crime_type} events for {self.city} were found in {self.csv_path}.")
        return events

    def _latest_or_none(self):
        try:
            return self.registry.load_latest()
        except FileNotFoundError:
            return None

    @staticmethod
    def _snapshot_fingerprint(geometry) -> str | None:
        value = ((geometry.provenance or {}).get("source_signature") or {}).get("fingerprint")
        return str(value) if value else None

    def inspect(self) -> dict[str, Any]:
        events = self.load_events()
        signature = ARTEDataSignature.from_events(events, city=self.city, crime_type=self.crime_type)
        latest = self._latest_or_none()
        if latest is None:
            return {
                "synchronized": False,
                "reason": "no ARTE snapshot registered",
                "source_signature": signature.to_dict(),
                "geometry_version": None,
                "snapshot_source_signature": None,
            }

        snapshot_fingerprint = self._snapshot_fingerprint(latest)
        synchronized = snapshot_fingerprint == signature.fingerprint
        if synchronized:
            reason = "ARTE snapshot matches the current consolidated feed"
        elif snapshot_fingerprint is None:
            reason = "active snapshot predates source fingerprinting"
        else:
            reason = "ARTE-relevant events changed in the consolidated feed"
        return {
            "synchronized": synchronized,
            "reason": reason,
            "source_signature": signature.to_dict(),
            "geometry_version": latest.geometry_version,
            "snapshot_source_signature": (latest.provenance or {}).get("source_signature"),
        }

    def sync(self, *, force: bool = False) -> ARTESyncReport:
        events = self.load_events()
        signature = ARTEDataSignature.from_events(events, city=self.city, crime_type=self.crime_type)
        latest = self._latest_or_none()
        previous_version = latest.geometry_version if latest is not None else None
        previous_fingerprint = self._snapshot_fingerprint(latest) if latest is not None else None

        if not force and previous_fingerprint == signature.fingerprint:
            return ARTESyncReport(
                changed=False,
                reason="ARTE already synchronized with the current consolidated feed",
                source_signature=signature,
                previous_geometry_version=previous_version,
                geometry_version=previous_version,
                snapshot_path=None,
            )

        if latest is None:
            reason = "first operational ARTE snapshot"
        elif previous_fingerprint is None:
            reason = "snapshot provenance upgraded with source fingerprint"
        elif force:
            reason = "forced ARTE synchronization"
        else:
            reason = "consolidated feed changed"

        cutoff = pd.Timestamp(events["event_time"].max())
        if cutoff.tzinfo is not None:
            cutoff = cutoff.tz_convert(None)
        geometry_version = (
            f"arte{self.config.k}-operational-{cutoff.strftime('%Y%m%dT%H%M%S')}-"
            f"seed{self.config.seed}-{signature.fingerprint[:10]}"
        )

        result = self.trainer.fit_operational(
            events,
            as_of=cutoff,
            geometry_version=geometry_version,
            study_boundary_geojson=self.study_boundary_geojson,
        )
        provenance = {
            **(result.geometry.provenance or {}),
            "source_contract": SOURCE_CONTRACT,
            "source_file": str(self.csv_path.as_posix()),
            "source_signature": signature.to_dict(),
            "study_boundary": "fortaleza_neighborhood_union",
            "sync_reason": reason,
        }
        geometry = replace(result.geometry, provenance=provenance)
        result = ARTEFitResult(
            geometry=geometry,
            initial_objective=result.initial_objective,
            best_objective=result.best_objective,
            accepted_moves=result.accepted_moves,
            improving_moves=result.improving_moves,
        )
        snapshot_path = self.registry.save(result.geometry, mark_latest=True)

        return ARTESyncReport(
            changed=True,
            reason=reason,
            source_signature=signature,
            previous_geometry_version=previous_version,
            geometry_version=result.geometry.geometry_version,
            snapshot_path=str(snapshot_path.as_posix()),
            initial_objective=float(result.initial_objective.score),
            best_objective=float(result.best_objective.score),
        )
