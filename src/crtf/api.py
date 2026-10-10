"""Flask API for CRTF product services."""

from flask import Blueprint, jsonify, request

from .flow_field import CriticalityFlowEngine
from .schemas import parse_batch_counts_payload, parse_single_state_payload
from .state_engine import StateEngine


def create_crtf_blueprint(
    engine: StateEngine | None = None,
    flow_engine: CriticalityFlowEngine | None = None,
) -> Blueprint:
    """Create an isolated CRTF blueprint.

    The blueprint is intentionally independent from the legacy ST-GAT
    orchestrator. Integration with the main Report Preview app can therefore
    happen without coupling the scientific domain to a specific predictor.
    """

    state_engine = engine or StateEngine()
    criticality_flow_engine = flow_engine or CriticalityFlowEngine()
    blueprint = Blueprint("crtf", __name__, url_prefix="/api/crtf")

    @blueprint.get("/about")
    def about():
        return jsonify(
            {
                "framework": "CRTF",
                "name": "Crime Regime Transition Framework",
                "product_contract": "territory -> relative criticality -> regime state -> transition",
                "critical_threshold": state_engine.critical_threshold,
                "states": ["baseline", "heating", "consolidated", "cooling"],
                "visual_layers": ["criticality-flow-field"],
                "version": "product-v1",
            }
        )

    @blueprint.get("/health")
    def health():
        return jsonify({"status": "ok", "component": "crtf", "version": "product-v1"})

    @blueprint.post("/state")
    def derive_state():
        try:
            data = parse_single_state_payload(request.get_json(silent=True))
            result = state_engine.state_from_ranks(**data)
            return jsonify(result.to_dict())
        except (TypeError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400

    @blueprint.post("/states")
    def derive_states():
        try:
            previous_counts, current_counts = parse_batch_counts_payload(request.get_json(silent=True))
            states = state_engine.states_from_counts(previous_counts, current_counts)
            return jsonify(
                {
                    "critical_threshold": state_engine.critical_threshold,
                    "territories": [state.to_dict() for state in states],
                }
            )
        except (TypeError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400

    @blueprint.post("/flow-field")
    def derive_flow_field():
        """Return a derived vector field for a moving-cloud visual overlay.

        This endpoint deliberately keeps visual semantics separate from the CRTF
        state contract. It expresses directional change in relative criticality;
        it must not be interpreted as causal movement of crime events.
        """
        try:
            payload = request.get_json(silent=True)
            if not isinstance(payload, dict):
                raise ValueError("Request body must be a JSON object.")

            previous_counts, current_counts = parse_batch_counts_payload(payload)
            states = state_engine.states_from_counts(previous_counts, current_counts)

            centroids = payload.get("centroids")
            neighbors = payload.get("neighbors")
            if not isinstance(centroids, dict):
                raise ValueError("Field centroids must be a JSON object keyed by territory_id.")
            if not isinstance(neighbors, dict):
                raise ValueError("Field neighbors must be a JSON object keyed by territory_id.")

            field = criticality_flow_engine.derive(
                states,
                centroids,
                neighbors,
                geometry_version=str(payload.get("geometry_version", "unversioned")),
                period_id=str(payload.get("period_id", "unspecified")),
            )
            return jsonify(field.to_dict())
        except (TypeError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400

    return blueprint
