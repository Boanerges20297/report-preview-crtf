"""Standalone Flask application factory for CRTF/ARTE."""

from pathlib import Path

from flask import Flask, Response
from flask_cors import CORS

from .api import create_crtf_blueprint
from .arte.api import create_arte_blueprint
from .paths import DEFAULT_ARTE_REGISTRY, DEFAULT_CONSOLIDATED
from .state_engine import StateEngine

MAP_HTML = Path(__file__).resolve().parent / "templates" / "crtf.html"


def create_crtf_app(critical_threshold: float = 0.75) -> Flask:
    app = Flask("crtf_product")
    CORS(app, resources={r"/api/crtf/*": {"origins": "*"}})
    app.register_blueprint(create_crtf_blueprint(StateEngine(critical_threshold)))
    app.register_blueprint(
        create_arte_blueprint(
            csv_path=DEFAULT_CONSOLIDATED,
            registry_path=DEFAULT_ARTE_REGISTRY,
            city="FORTALEZA",
            crime_type="CVLI",
        )
    )

    @app.get("/")
    @app.get("/crtf")
    def crtf_map():
        return Response(MAP_HTML.read_text(encoding="utf-8"), mimetype="text/html")

    return app
