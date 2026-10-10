from pathlib import Path

import pandas as pd
import pytest
from shapely.geometry import Point, shape
from shapely.ops import unary_union

from src.crtf.app_factory import create_crtf_app
from src.crtf.arte import ARTEConfig, ARTERegistry, ARTESynchronizer
from src.crtf.arte.operational import ARTEOperationalTrainer
from src.crtf.boundary import load_fortaleza_boundary
from src.crtf.paths import DEFAULT_CONSOLIDATED, SOURCE_CONTRACT

ROOT = Path(__file__).resolve().parents[1]
CSV = DEFAULT_CONSOLIDATED


def test_official_ibge_boundary_is_fortaleza_not_metro_area():
    boundary = shape(load_fortaleza_boundary())
    assert boundary.covers(Point(-38.52, -3.75))
    assert not boundary.covers(Point(-38.73, -4.22))


def test_operational_arte_refuses_missing_boundary():
    trainer = ARTEOperationalTrainer(ARTEConfig(k=4, annealing_iterations=1))
    with pytest.raises(ValueError, match="explicit study boundary"):
        trainer.fit_operational(pd.DataFrame())


@pytest.mark.skipif(not CSV.is_file(), reason="CSV consolidado externo não configurado")
def test_real_feed_arte_geometry_never_leaves_fortaleza(tmp_path):
    boundary = shape(load_fortaleza_boundary())
    sync = ARTESynchronizer(
        csv_path=CSV,
        registry_path=tmp_path / "arte",
        config=ARTEConfig(annealing_iterations=2, kmeans_n_init=2),
    )
    report = sync.sync(force=True)
    geometry = ARTERegistry(tmp_path / "arte").load_latest()

    assert report.source_signature.event_count >= 35
    assert geometry.provenance["source_contract"] == SOURCE_CONTRACT
    assert all(boundary.covers(Point(lon, lat)) for lon, lat in geometry.centroids)
    polygons = [shape(feature["geometry"]) for feature in geometry.geojson["features"]]
    rendered = unary_union(polygons)
    assert boundary.buffer(1e-10).covers(rendered)

    events = sync.load_events()
    assert all(
        boundary.covers(Point(lon, lat))
        for lon, lat in events[["lon", "lat"]].itertuples(index=False, name=None)
    )


def test_app_root_is_crtf_map_without_permanent_sidebar_and_with_layer_toggles():
    app = create_crtf_app()
    response = app.test_client().get("/")
    assert response.status_code == 200
    html = response.get_data(as_text=True)

    assert 'id="side"' not in html
    assert 'rp-sidebar' not in html
    assert 'id="drawer"' in html
    assert 'id="geometryBtn"' in html
    assert 'id="cloudBtn"' in html
    assert "setGeometryVisible" in html
    assert "setCloudsVisible" in html
    assert "Report Preview" in html


def test_default_datasource_is_the_legacy_consolidated_contract():
    assert DEFAULT_CONSOLIDATED.name == "dados_status_ocorrencias_gerais_ENRIQUECIDO.csv"
    assert DEFAULT_CONSOLIDATED.parent.name == "raw"
    assert SOURCE_CONTRACT == "legacy_consolidated_enriched_csv"
