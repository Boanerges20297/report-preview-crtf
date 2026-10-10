"""Tests of the lean CRTF product, without data acquisition or training."""
from __future__ import annotations
import unittest
from pathlib import Path
from unittest.mock import patch

import app as product
from src.crtf.boundary import load_fortaleza_boundary
from src.crtf.paths import DEFAULT_CONSOLIDATED


class CleanProductTests(unittest.TestCase):
    def test_start_defaults_never_trigger_ingestion_or_training(self):
        a=product.parse_args([])
        self.assertFalse(a.sync_arte)
        self.assertFalse(a.train)
        self.assertEqual(a.host,"127.0.0.1")
        self.assertEqual(a.port,5001)
        with patch.object(product,"ARTESynchronizer") as synchronizer:
            product.main([],run_server=False)
            synchronizer.assert_not_called()

    def test_missing_source_prevents_explicit_sync(self):
        with patch.object(product,"DEFAULT_CONSOLIDATED",Path("C:/NO_SUCH_DIR/SOURCE.csv")):
            with self.assertRaises(FileNotFoundError):
                product.synchronize(force=False,enabled=True,iterations=1,seed=42)

    def test_source_is_canonical_legacy_contract(self):
        self.assertEqual(DEFAULT_CONSOLIDATED.name,"dados_status_ocorrencias_gerais_ENRIQUECIDO.csv")
        self.assertEqual(DEFAULT_CONSOLIDATED.parent.name,"raw")

    def test_crtf_map_and_health(self):
        client=product.app.test_client()
        page=client.get("/")
        self.assertEqual(page.status_code,200)
        html=page.get_data(as_text=True)
        self.assertIn("Report Preview",html)
        self.assertIn("geometryBtn",html)
        self.assertIn("cloudBtn",html)
        self.assertEqual(client.get("/crtf").status_code,200)
        self.assertEqual(client.get("/api/crtf/health").status_code,200)
        self.assertEqual(client.get("/api/crtf/arte/status").status_code,200)

    def test_no_competing_legacy_routes(self):
        routes={r.rule for r in product.app.url_map.iter_rules()}
        for forbidden in ("/radar-tendencias","/api/export_static_snapshot",
                          "/api/agent/calibrate-report","/api/simulate","/connections"):
            self.assertNotIn(forbidden,routes)

    def test_ibge_fortaleza_boundary(self):
        geo=load_fortaleza_boundary()
        self.assertIn(geo["type"],("Polygon","MultiPolygon"))

if __name__=="__main__":
    unittest.main()
