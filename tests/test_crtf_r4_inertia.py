"""Audit safety: ARTE study only computes 2025 diagnostics; no mutations."""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path
import pytest

from scripts.r4_inercia_multiseed import run
from scripts.comparar_sa_alvo_comum import compare
from scripts.avaliar_ga_walkforward import SOURCE


@pytest.mark.skipif(not SOURCE.is_file(),reason="SSPDS scientific source not mounted")
def test_sa_r4_precursor_uses_fixed_development_and_does_not_save(tmp_path):
    original=sha256(SOURCE.read_bytes()).hexdigest()
    output=tmp_path/"should-not-write.json"
    result=run(seeds=(42,),iterations=3,save=False,output=output)
    assert result["train_year_pairs"]==[2023,2024]
    assert result["test_year"]==2025
    assert len(result["observed_pairs"])==1
    assert result["scientific_status"]=="EXPLORATORY_NOT_CANONICAL_R4"
    assert result["descriptive_summary"]["train_to_future_inertia_spearman_sa"] is None
    assert not output.exists()
    assert sha256(SOURCE.read_bytes()).hexdigest()==original


@pytest.mark.skipif(not SOURCE.is_file(),reason="SSPDS scientific source not mounted")
def test_sa_future_external_target_is_identical_and_no_file_written(tmp_path):
    original=sha256(SOURCE.read_bytes()).hexdigest()
    path=tmp_path/"should-not-write.json"
    result=compare(seeds=(42,),iterations=3,save=False,out=path)
    assert len(result["rows"])==12
    assert result["status"].startswith("RESEARCH_ONLY")
    assert not path.exists()
    assert result["summary_by_seed"]["42"]["mean_capture_at20_past90"]>0
    assert sha256(SOURCE.read_bytes()).hexdigest()==original
