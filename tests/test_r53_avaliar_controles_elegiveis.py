"""R5.3 gates: abstention, R5.2 provenance lock, model-score isolation."""
from copy import deepcopy
import pytest
from scripts.r53_avaliar_controles_elegiveis import (
    eligibility_gate,compare_one_metric,check_training_audit_against_r52)


def _scores(brier,auc):
    return {"two_lags":{"2025":{"critical":{"brier":brier,"auc":auc}}}}


def test_pairing_gate_refuses_single_control_and_unset_threshold():
    assert not eligibility_gate(0)["comparison_permitted"]
    assert not eligibility_gate(1)["comparison_permitted"]
    assert eligibility_gate(2)["comparison_permitted"]
    with pytest.raises(ValueError,match="at least two"):
        eligibility_gate(1,minimum=1)


def test_never_evaluate_one_null_as_valid_paired_result():
    candidate=_scores(.12,.75)
    one=[{"scores":_scores(.13,.70)}]
    with pytest.raises(ValueError,match="too few"):
        compare_one_metric(candidate,one,period="2025",mode="two_lags")
    two=one+[{"scores":_scores(.11,.80)}]
    b=compare_one_metric(candidate,two,period="2025",mode="two_lags")
    assert b["candidate_better_than_n"]==1
    assert b["null_mean"]==pytest.approx(.12)
    a=compare_one_metric(candidate,two,period="2025",mode="two_lags",metric="auc")
    assert a["candidate_better_than_n"]==1
    assert a["lower_is_better"] is False


def test_r52_training_audit_must_match_without_future_metrics():
    audit={
        "seed":7,"raw_attempted":2,"raw_valid":2,"raw_feasible":1,
        "conditioned_feasible":2,"conditioned_attempted":10,
        "raw_controls":[{"a":1}],"conditioned_controls":[{"b":2}]}
    original={"results":[deepcopy(audit)]}
    assert check_training_audit_against_r52(original,7,audit)
    changed=deepcopy(audit)
    changed["raw_controls"][0]["a"]=42
    with pytest.raises(ValueError,match="selection differs"):
        check_training_audit_against_r52(original,7,changed)
    changed=deepcopy(audit)
    changed["conditioned_feasible"]=3
    with pytest.raises(ValueError,match="selection changed"):
        check_training_audit_against_r52(original,7,changed)
    with pytest.raises(ValueError,match="did not audit seed"):
        check_training_audit_against_r52(original,19,audit)


def test_frozen_audit_allows_roundoff_but_rejects_real_metric_change():
    audit={
        "seed":7,"raw_attempted":1,"raw_valid":1,"raw_feasible":0,
        "conditioned_feasible":0,"conditioned_attempted":1,
        "raw_controls":[{"score":1.0123456789,"matching_feasible":False}],
        "conditioned_controls":[]}
    previous={"results":[deepcopy(audit)]}
    tiny=deepcopy(audit)
    tiny["raw_controls"][0]["score"]+=1e-10
    assert check_training_audit_against_r52(previous,7,tiny)
    material=deepcopy(audit)
    material["raw_controls"][0]["score"]+=1e-5
    with pytest.raises(ValueError,match="selection differs"):
        check_training_audit_against_r52(previous,7,material)
