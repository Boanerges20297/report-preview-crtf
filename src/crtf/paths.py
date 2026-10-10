"""Shared runtime paths for the CRTF product.

The local source of truth is data/raw/ENRIQUECIDO.csv inside THIS product,
initially migrated from the original legacy acquisition pipeline. No additional
runtime datasource or MySQL access is required. Future ingestion must publish
to this single local path; environment overrides are optional for tests.
"""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

LEGACY_CONSOLIDATED_RELATIVE = Path(
    "data/raw/dados_status_ocorrencias_gerais_ENRIQUECIDO.csv"
)
DEFAULT_CONSOLIDATED = Path(
    os.environ.get("CRTF_CONSOLIDATED_CSV", str(ROOT / LEGACY_CONSOLIDATED_RELATIVE))
)
DEFAULT_ARTE_REGISTRY = Path(
    os.environ.get("CRTF_ARTE_REGISTRY", str(ROOT / "data" / "runtime" / "arte"))
)

SOURCE_CONTRACT = "legacy_consolidated_enriched_csv"
