"""Minimal request parsing helpers for CRTF API v1."""

from typing import Any, Mapping


def require_mapping(payload: Any, field_name: str) -> Mapping[str, float]:
    """Validate and normalize a JSON object whose values must be numeric."""

    if not isinstance(payload, dict):
        raise ValueError(f"{field_name} must be a JSON object keyed by territory_id.")

    normalized: dict[str, float] = {}
    for key, value in payload.items():
        try:
            normalized[str(key)] = float(value)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"{field_name}[{key!r}] must be numeric.") from exc
    return normalized


def parse_single_state_payload(payload: Any) -> dict:
    if not isinstance(payload, dict):
        raise ValueError("Request body must be a JSON object.")

    required = ("territory_id", "previous_rank", "current_rank")
    missing = [field for field in required if field not in payload]
    if missing:
        raise ValueError(f"Missing required fields: {', '.join(missing)}")

    return {
        "territory_id": str(payload["territory_id"]),
        "previous_rank": float(payload["previous_rank"]),
        "current_rank": float(payload["current_rank"]),
    }


def parse_batch_counts_payload(payload: Any) -> tuple[Mapping[str, float], Mapping[str, float]]:
    if not isinstance(payload, dict):
        raise ValueError("Request body must be a JSON object.")

    if "previous_counts" not in payload or "current_counts" not in payload:
        raise ValueError("Fields previous_counts and current_counts are required.")

    return (
        require_mapping(payload["previous_counts"], "previous_counts"),
        require_mapping(payload["current_counts"], "current_counts"),
    )
