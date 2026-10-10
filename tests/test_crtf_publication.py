"""Offline contracts for both screenshot and Telegram CRTF publications."""
from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path
import subprocess
from scripts.copiar_crtf_screenshot import stage_file
from unittest.mock import Mock
import pytest

from src.crtf.publication import build_publication,format_telegram,serialize
from scripts.enviar_crtf_telegram import send,load_approved_message


def scientific_contract_fixture():
    # Synthetic structure exclusively inside tests; no scientific or public data.
    state_names=("baseline","heating","consolidated","cooling")
    states=[]
    feats=[]
    for i in range(35):
        tid="A"+str(i+1).zfill(2)
        s=state_names[i%4]
        states.append({"territory_id":tid,"state":s,"previous_rank":0.3,
                       "current_rank":0.8 if s in ("heating","consolidated") else 0.3,
                       "current_count":i+1,"reference_count":i})
        # Only aggregate regions, never any single incident point.
        feats.append({"type":"Feature","properties":{"territory_id":tid,
              "private_raw_event":"SHOULD_NOT_LEAK",
              "victim_name":"NEVER_EXPORT"},
              "geometry":{"type":"Polygon",
                    "coordinates":[[[-38.5,-3.7],[-38.4,-3.7],[-38.4,-3.8],[-38.5,-3.7]]]}})
    return {
        "framework":"CRTF","source_sync":{"synchronized":True},
        "geometry_version":"version-verified-01",
        "geometry":{"type":"FeatureCollection","features":feats},
        "official_state":{"geometry_version":"version-verified-01",
             "as_of":"2026-09-27T00:00:00",
             "period_id":"2026Q3","reference_period_id":"2025Q3",
             "elapsed_days":27,"territories":states},
        "data":{"private":"DO_NOT_EXPORT"}}


def test_strict_screenshot_35_territory_contract():
    doc=build_publication(scientific_contract_fixture())
    assert doc["contract"]=="crtf-operational-v1"
    assert len(doc["territories"])==len(doc["geometry"]["features"])==35
    assert sum(doc["summary"].values())==35
    b=serialize(doc).decode("utf8")
    assert "victim_name" not in b
    assert "SHOULD_NOT_LEAK" not in b
    assert "DO_NOT_EXPORT" not in b
    assert "private_raw_event" not in b
    assert "individual" not in [k for k in doc.keys()]
    assert doc["category"]=="CVLI"


def test_absent_or_outdated_geometry_abstains():
    b=scientific_contract_fixture()
    b["source_sync"]["synchronized"]=False
    with pytest.raises(ValueError,match="not synchronized"):
        build_publication(b)
    b["source_sync"]["synchronized"]=True
    b["geometry_version"]="changed-version"
    with pytest.raises(ValueError,match="mismatch"):
        build_publication(b)
    b=scientific_contract_fixture()
    b["geometry"]["features"]=b["geometry"]["features"][:-1]
    with pytest.raises(ValueError,match="35"):
        build_publication(b)


def test_telegram_is_aggregate_without_factions_or_names():
    snapshot=build_publication(scientific_contract_fixture())
    txt=format_telegram(snapshot)
    assert "Aquecimento:" in txt and "CVLI" in txt
    assert "deslocamento de facções" in txt
    assert "NEVER_EXPORT" not in txt and "SHOULD_NOT_LEAK" not in txt


def test_telegram_rejects_unapproved_chat_without_network():
    text=format_telegram(build_publication(scientific_contract_fixture()))
    transport=Mock()
    with pytest.raises(RuntimeError,match="allowlist"):
        send(text=text,chat_id="2222",token="FAKE_TEST_TOKEN",allowlist="1111",transport=transport)
    transport.assert_not_called()


def test_screenshot_stage_respects_feature_branch_and_dry_run(tmp_path):
    repo=tmp_path/"screenshot"
    repo.mkdir()
    subprocess.run(["git","init","-b","feat/crtf-test",str(repo)],
                   capture_output=True,check=True)
    (repo/"crtf.html").write_text("<html></html>",encoding="utf8")
    (repo/"package.json").write_text('{"name":"screenshot-test"}',encoding="utf8")
    component=repo/"src/components/CRTFOperationalApp.tsx"
    component.parent.mkdir(parents=True)
    component.write_text("fetch('crtf_operational_v1.json')",encoding="utf8")
    input_file=tmp_path/"crtf.json"
    input_file.write_bytes(serialize(build_publication(scientific_contract_fixture())))
    preview=stage_file(input_file,repo,apply=False)
    out=repo/"public/data/crtf_operational_v1.json"
    assert preview["status"]=="DRY_RUN" and not out.exists()
    applied=stage_file(input_file,repo,apply=True)
    assert applied["published_to_vercel"] is False
    assert out.read_bytes()==input_file.read_bytes()
    assert stage_file(input_file,repo,apply=True)["status"]=="UNCHANGED"
    # A local main checkout can receive the snapshot (Git reconciliation is separate).
    subprocess.run(["git","-C",str(repo),"checkout","-b","main"],
                   capture_output=True,check=True)
    assert stage_file(input_file,repo,apply=True)["status"]=="UNCHANGED"
    assert stage_file(input_file,repo,apply=True)["pushed"] is False


def test_telegram_requires_valid_snapshot(tmp_path):
    p=tmp_path/"invalid.json"
    p.write_text(json.dumps({"contract":"old-stgat"}),encoding="utf8")
    with pytest.raises(RuntimeError,match="Unknown"):
        load_approved_message(p)
