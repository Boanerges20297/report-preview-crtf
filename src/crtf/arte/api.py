"""HTTP API for the ARTE territorial layer."""

from __future__ import annotations

from pathlib import Path

from flask import Blueprint, jsonify, request

from ..paths import DEFAULT_ARTE_REGISTRY, DEFAULT_CONSOLIDATED, SOURCE_CONTRACT
from .config import ARTEConfig
from .registry import ARTERegistry
from .runtime import ARTELiveRuntime
from .sync import ARTESynchronizer


def create_arte_blueprint(
    *,
    csv_path: str | Path = DEFAULT_CONSOLIDATED,
    registry_path: str | Path = DEFAULT_ARTE_REGISTRY,
    city: str = "FORTALEZA",
    crime_type: str = "CVLI",
) -> Blueprint:
    blueprint = Blueprint("crtf_arte", __name__, url_prefix="/api/crtf/arte")
    registry = ARTERegistry(registry_path)

    def runtime() -> ARTELiveRuntime:
        return ARTELiveRuntime(
            csv_path=csv_path,
            registry_path=registry_path,
            city=city,
            crime_type=crime_type,
        )

    def synchronizer() -> ARTESynchronizer:
        return ARTESynchronizer(
            csv_path=csv_path,
            registry_path=registry_path,
            city=city,
            crime_type=crime_type,
            config=ARTEConfig(),
        )

    @blueprint.get("/status")
    def status():
        payload = registry.status()
        payload.update(
            {
                "component": "ARTE",
                "role": "CRTF territorial representation layer",
                "source_contract": SOURCE_CONTRACT,
                "city": city,
                "crime_type": crime_type,
                "csv": str(Path(csv_path).as_posix()),
            }
        )
        return jsonify(payload)

    @blueprint.get("/sync-status")
    def sync_status():
        try:
            payload = synchronizer().inspect()
            payload.update(
                {
                    "component": "ARTE",
                    "source_contract": SOURCE_CONTRACT,
                    "csv": str(Path(csv_path).as_posix()),
                }
            )
            return jsonify(payload)
        except (FileNotFoundError, TypeError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400

    @blueprint.get("/geometry")
    def geometry():
        try:
            return jsonify(registry.load_latest().to_dict())
        except FileNotFoundError as exc:
            return jsonify({"error": str(exc), "hint": "Run python scripts/sync_arte.py"}), 404

    @blueprint.get("/official-state")
    def official_state():
        try:
            as_of = request.args.get("as_of") or None
            return jsonify(runtime().official_state_snapshot(as_of=as_of).to_dict())
        except (FileNotFoundError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400

    @blueprint.get("/cloud-timeline")
    def cloud_timeline():
        try:
            as_of = request.args.get("as_of") or None
            window_days = int(request.args.get("window_days", 14))
            step_days = int(request.args.get("step_days", 7))
            frames = int(request.args.get("frames", 12))
            return jsonify(
                {
                    "geometry_version": registry.load_latest().geometry_version,
                    "frames": runtime().cloud_timeline(
                        as_of=as_of,
                        window_days=window_days,
                        step_days=step_days,
                        frames=frames,
                    ),
                }
            )
        except (FileNotFoundError, TypeError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400

    @blueprint.get("/bundle")
    def bundle():
        try:
            as_of = request.args.get("as_of") or None
            window_days = int(request.args.get("window_days", 14))
            step_days = int(request.args.get("step_days", 7))
            frames = int(request.args.get("frames", 12))
            return jsonify(
                runtime().bundle(
                    as_of=as_of,
                    window_days=window_days,
                    step_days=step_days,
                    frames=frames,
                )
            )
        except (FileNotFoundError, TypeError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400

    return blueprint
