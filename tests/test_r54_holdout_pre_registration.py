"""R5.4 prospective boundary cannot be opened by 2025/2026 observations."""
import json
from pathlib import Path
import pytest

from scripts.r54_holdout_pre_registration import (
    TERMS,canonical_digest,freeze,gate,payload)


def test_frozen_protocol_has_future_target_and_no_2022_candidate_auto_admission():
    t=TERMS
    assert t["target"]["start_inclusive"]=="2027-01-01"
    assert t["target"]["not_before_evaluation"]=="2027-05-01"
    assert t["train"]["period_end_inclusive"]=="2026-12-31"
    assert "REJECT" in t["train"]["2022_policy"]
    assert t["geometry"]["minimum_independent_spatial_controls_per_seed"]==2
    assert payload()["protocol_sha256"]==canonical_digest(t)


def test_manifest_is_idempotent_and_tamper_protected(tmp_path):
    path=tmp_path/"protocol.json"
    x,created=freeze(path)
    assert created is True
    y,created=freeze(path)
    assert not created and x==y
    material=json.loads(path.read_text(encoding="utf8"))
    material["protocol"]["target"]["start_inclusive"]="2026-01-01"
    path.write_text(json.dumps(material),encoding="utf8")
    with pytest.raises(RuntimeError,match="REFUSE overwrite"):
        freeze(path)


def test_gate_blocks_present_and_future_missing_verification():
    ok={seed:2 for seed in TERMS["geometry"]["seeds"]}
    before=gate("2026-10-10",development_complete=True,
                official_provenance=True,future_complete=True,
                geometric_controls_per_seed=ok)
    assert "FUTURE_HOLDOUT_PERIOD_NOT_CLOSED" in before["blocking_reasons"]
    after=gate("2027-05-01",development_complete=False,
               official_provenance=False,future_complete=False,
               geometric_controls_per_seed={7:2})
    assert not after["data_readiness"]
    assert any("SEED_101" in p for p in after["blocking_reasons"])


def test_even_with_all_readiness_proof_gate_never_permits_scoring_or_deploy():
    ok={seed:2 for seed in TERMS["geometry"]["seeds"]}
    result=gate("2027-05-01",development_complete=True,
                official_provenance=True,future_complete=True,
                geometric_controls_per_seed=ok)
    assert result["data_readiness"] is True
    assert result["state"]=="READY_FOR_INDEPENDENT_REVIEW_ONLY"
    assert result["prediction_scoring_permitted"] is False
