"""Verify optional, locally migrated sensitive inputs by hashes only.

No individual records or criminal intelligence contents are opened/exposed.
"""
from __future__ import annotations
import hashlib,json
from pathlib import Path

import pytest
from src.crtf.paths import DEFAULT_CONSOLIDATED

ROOT=Path(__file__).resolve().parents[1]
MANIFEST=ROOT/"data/migration/migration_sources_20261009.json"


@pytest.mark.skipif(not MANIFEST.exists(),reason="Sensitive local source migration not mounted")
def test_9_migrated_sources_exact_sha256_and_local_contract():
    document=json.loads(MANIFEST.read_text(encoding="utf-8-sig"))
    assert document["file_count"]==9
    assert DEFAULT_CONSOLIDATED==ROOT/"data/raw/dados_status_ocorrencias_gerais_ENRIQUECIDO.csv"
    assert DEFAULT_CONSOLIDATED.is_file()
    for entry in document["files"]:
        relative=Path(entry["destination"])
        assert not relative.is_absolute()
        f=ROOT/relative
        assert f.is_file(),f.name
        assert f.stat().st_size==entry["size"],f.name
        h=hashlib.sha256()
        with f.open("rb") as inp:
            for block in iter(lambda:inp.read(8*1024*1024),b""):
                h.update(block)
        assert h.hexdigest().upper()==entry["sha256"].upper(),f.name
