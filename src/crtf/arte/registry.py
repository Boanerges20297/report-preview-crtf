"""Local registry for versioned ARTE geometry snapshots.

Operational G_t snapshots are intentionally bounded. Research/canonical snapshots
are never pruned automatically because they belong to the scientific audit trail.
"""

from __future__ import annotations

import json
from pathlib import Path

from .geometry import ARTEGeometry


_OPERATIONAL_FIT_SCOPE = "all_observed_events_up_to_cutoff"


class ARTERegistry:
    def __init__(
        self,
        root: str | Path = "data/crtf/arte",
        *,
        operational_retention: int = 20,
    ):
        self.root = Path(root)
        self.snapshots_dir = self.root / "snapshots"
        self.latest_file = self.root / "latest.json"
        self.operational_retention = max(2, int(operational_retention))

    @staticmethod
    def _is_operational(geometry: ARTEGeometry) -> bool:
        return (geometry.provenance or {}).get("fit_scope") == _OPERATIONAL_FIT_SCOPE

    def _snapshot_paths(self) -> list[Path]:
        if not self.snapshots_dir.exists():
            return []
        return list(self.snapshots_dir.glob("*.json"))

    def _operational_snapshot_paths(self) -> list[Path]:
        candidates: list[tuple[Path, str]] = []
        for path in self._snapshot_paths():
            try:
                geometry = ARTEGeometry.load(path)
            except Exception:
                # Corrupt/foreign files are not silently deleted by retention.
                continue
            if not self._is_operational(geometry):
                continue
            candidates.append((path, geometry.created_at or ""))
        candidates.sort(key=lambda item: (item[1], item[0].stat().st_mtime), reverse=True)
        return [path for path, _ in candidates]

    def prune_operational(self, *, protect_version: str | None = None) -> list[str]:
        """Keep a bounded rollback trail for operational G_t snapshots.

        Scientific/research snapshots are never touched. The active/protected
        geometry is also never removed even if metadata ordering is unusual.
        """
        paths = self._operational_snapshot_paths()
        keep: set[Path] = set(paths[: self.operational_retention])
        if protect_version:
            protected = self.snapshots_dir / f"{protect_version}.json"
            if protected.exists():
                keep.add(protected)

        removed: list[str] = []
        for path in paths:
            if path in keep:
                continue
            try:
                path.unlink()
                removed.append(path.stem)
            except FileNotFoundError:
                continue
        return removed

    def save(
        self,
        geometry: ARTEGeometry,
        *,
        mark_latest: bool = True,
        apply_retention: bool = True,
    ) -> Path:
        self.snapshots_dir.mkdir(parents=True, exist_ok=True)
        path = self.snapshots_dir / f"{geometry.geometry_version}.json"
        geometry.save(path)
        if mark_latest:
            self.root.mkdir(parents=True, exist_ok=True)
            self.latest_file.write_text(
                json.dumps(
                    {
                        "geometry_version": geometry.geometry_version,
                        "snapshot": str(path.as_posix()),
                        "created_at": geometry.created_at,
                    },
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )

        # Only product-operational snapshots participate in automatic retention.
        # Research/canonical snapshots stay indefinitely unless explicitly removed.
        if apply_retention and self._is_operational(geometry):
            self.prune_operational(protect_version=geometry.geometry_version)
        return path

    def list_versions(self) -> list[str]:
        return sorted(path.stem for path in self._snapshot_paths())

    def load(self, version: str) -> ARTEGeometry:
        path = self.snapshots_dir / f"{version}.json"
        if not path.exists():
            raise FileNotFoundError(f"ARTE geometry version not found: {version}")
        return ARTEGeometry.load(path)

    def _fallback_latest_version(self) -> str:
        candidates = self._snapshot_paths()
        if not candidates:
            raise FileNotFoundError("No ARTE geometry snapshots registered yet.")
        newest = max(candidates, key=lambda path: path.stat().st_mtime)
        return newest.stem

    def load_latest(self) -> ARTEGeometry:
        if self.latest_file.exists():
            try:
                pointer = json.loads(self.latest_file.read_text(encoding="utf-8"))
                version = str(pointer["geometry_version"])
                return self.load(version)
            except (KeyError, json.JSONDecodeError, FileNotFoundError):
                pass
        return self.load(self._fallback_latest_version())

    def status(self) -> dict:
        versions = self.list_versions()
        latest = None
        operational_count = len(self._operational_snapshot_paths())
        if versions:
            try:
                geometry = self.load_latest()
                latest = {
                    "geometry_version": geometry.geometry_version,
                    "created_at": geometry.created_at,
                    "pointer_recovered": not self.latest_file.exists(),
                }
            except FileNotFoundError:
                latest = None
        return {
            "root": str(self.root.as_posix()),
            "count": len(versions),
            "operational_count": operational_count,
            "operational_retention": self.operational_retention,
            "versions": versions,
            "latest": latest,
        }
