"""Fail-closed scientific readiness checks and forbidden Git remote publication."""
from __future__ import annotations
import pandas as pd
import pytest
from pathlib import Path
from unittest.mock import patch
from src.crtf.model_readiness import assess_coverage
from scripts.copiar_crtf_screenshot import publish_or_fallback


def sample_frame(years=(2022,2023,2024,2025)):
    rows=[]
    for year in years:
        for month in range(1,13):
            rows.append({"id_evento":len(rows)+1,"cidade":"FORTALEZA",
                         "tipo":"CVLI","data":f"{year}-{month:02d}-15"})
    return pd.DataFrame(rows)


def test_incomplete_development_blocks_any_prediction_readiness():
    frame=sample_frame(years=(2023,2024,2025))
    state=assess_coverage(frame,official_months={"2024-01":1,"2025-01":1},
                          observed_through="2025-12")
    assert not state["development_coverage_ok"]
    assert state["period_totals"]["2022"]["events"]==0
    assert not state["source_ready_for_scientific_refit"]
    assert not state["ready_for_screenshot_risk_payload"]
    assert not state["remote_publication_authorized"]


def test_data_complete_still_does_not_certify_model_or_risk():
    frame=sample_frame()
    official={f"{year}-{month:02d}":1 for year in (2024,2025)
              for month in range(1,13)}
    state=assess_coverage(frame,official_months=official,observed_through="2025-12")
    assert state["development_coverage_ok"]
    assert state["evaluation_coverage_ok"]
    assert state["source_ready_for_scientific_refit"]
    assert state["prediction_out_of_sample_evaluated"] is False
    assert state["forecast_probabilities_calibrated"] is False
    assert state["ready_for_screenshot_risk_payload"] is False


def test_partial_official_reference_never_approves_source():
    frame=sample_frame()
    state=assess_coverage(frame,official_months={"2024-01":1},
                          observed_through="2025-12")
    assert state["source_ready_for_scientific_refit"] is False


def test_duplicate_source_id_is_a_hard_failure():
    frame=sample_frame()
    frame.loc[1,"id_evento"]=frame.loc[0,"id_evento"]
    with pytest.raises(ValueError,match="duplicated"):
        assess_coverage(frame)


def test_reference_monthly_gap_prevents_refit():
    frame=sample_frame()
    report=assess_coverage(frame,official_months={"2025-01":3},
                           observed_through="2025-12")
    assert report["official_monthly_discrepancies"][0]["missing"]==2
    assert not report["source_ready_for_scientific_refit"]


def test_remote_fallback_rejected_before_any_git_network(tmp_path):
    source=tmp_path/"snapshot.json"
    source.write_text('{"invalid":"not relevant because remote gate blocks"}',encoding="utf8")
    missing=tmp_path/"NOT_EXISTS"
    with patch("scripts.copiar_crtf_screenshot._remote_once") as external:
        with pytest.raises(RuntimeError,match="BLOCKED"):
            publish_or_fallback(source,missing,apply=True,
                                remote_url="https://github.com/example.invalid/project.git")
        external.assert_not_called()



def test_absent_local_dry_run_can_inspect_isolated_bare_remote(tmp_path):
    """Offline, temporary bare Git repo; NEVER connects to user GitHub."""
    import subprocess
    from test_crtf_publication import scientific_contract_fixture
    from src.crtf.publication import serialize,build_publication
    def git(*args):
        return subprocess.run(["git",*[str(x) for x in args]],
           check=True,capture_output=True,text=True).stdout
    bare=tmp_path/"scratch.git"
    git("init","--bare","--initial-branch=main",bare)
    checkout=tmp_path/"init"
    git("init","-b","main",checkout)
    git("-C",checkout,"config","user.name","Lab only")
    git("-C",checkout,"config","user.email","test@example.invalid")
    (checkout/"package.json").write_text('{"name":"screenshot-test"}',encoding="utf8")
    (checkout/"crtf.html").write_text("<html>CRTF</html>",encoding="utf8")
    ui=checkout/"src/components/CRTFOperationalApp.tsx"
    ui.parent.mkdir(parents=True)
    ui.write_text("fetch('crtf_operational_v1.json')",encoding="utf8")
    git("-C",checkout,"add",".")
    git("-C",checkout,"commit","-m","offline test")
    git("-C",checkout,"remote","add","origin",bare)
    git("-C",checkout,"push","origin","main")
    source=tmp_path/"approved.json"
    source.write_bytes(serialize(build_publication(scientific_contract_fixture())))
    before=git("--git-dir",bare,"rev-parse","refs/heads/main")
    result=publish_or_fallback(source,tmp_path/"absent",apply=False,
                                  remote_url=str(bare),remote_branch="main")
    after=git("--git-dir",bare,"rev-parse","refs/heads/main")
    assert result["status"]=="DRY_RUN_REMOTE"
    assert result["pushed"] is False
    assert before==after
