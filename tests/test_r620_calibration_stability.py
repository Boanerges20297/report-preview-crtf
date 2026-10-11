"""R6.20: calibration/time-drift diagnostics, no 2026 outcome refit.

All fixtures use the existing R6.19 source-verified 2025/26 panel;
test outputs are aggregate only. No 2027 access.
"""
from __future__ import annotations
import numpy as np
import pytest
from scripts import r620_calibration_stability as v
from scripts import r619_belem_status_2025_2026_experiment as ex

@pytest.fixture(scope="module")
def report():
    return v.run(save=False)

def test_calendar_and_training_cutoff_independent(report):
    assert report["train_outcomes"]=="2025-04 to 2025-12"
    assert report["evaluate_outcomes"]=="2026-01 to 2026-09"
    assert report["no_recalibration_fitted_on_2026"]
    assert report["no_new_hyperparameters_or_models_tuned"]
    assert report["2026_was_previously_explored_not_blind"]

def test_2025_only_training_baseline_is_323_per_1089(report):
    scores=report["scores"]
    constant=scores["naive_2025_training_positive_frequency"]
    assert abs(constant["mean_predicted_probability"]-323/1089)<1e-6
    assert abs(report["Brier_skill_and_prevalence"]["train_positive_rate"]-323/1089)<1e-6
    assert constant["observed_positive"]==156
    assert constant["n"]==1089
    assert abs(constant["predicted_positive_sum_expected"]-323)<1e-5

def test_temporal_shift_and_every_quarter_excess_prediction(report):
    primary=report["scores"]["B0_cvli_only"]
    assert primary["observed_positive"]==156
    assert primary["predicted_positive_sum_expected"]>200
    assert primary["observed_to_expected"]<.70
    assert len(report["quarterly_metrics"])==3
    assert [p["quarter"] for p in report["quarterly_metrics"]]==[
        "2026Q1","2026Q2","2026Q3"]
    for q in report["quarterly_metrics"]:
        assert q["B0"]["mean_predicted_probability"]>q["B0"]["observed_positive_fraction"]
        assert q["B0"]["n"]==363
    assert sum(q["B0"]["observed_positive"] for q in report["quarterly_metrics"])==156

def test_reliability_bins_conserve_observed_and_predicted(report):
    for name in ("B0_cvli_only","B1_cvli_plus_OBSERVED_cvp"):
        model=report["scores"][name]
        calc=model["calibration"]
        rows=calc["fixed_bins"]
        assert len(rows)==len(v.BIN_EDGES)-1
        assert sum(r["n"] for r in rows)==1089
        assert sum(r["n_positive"] for r in rows)==156
        assert 0<=calc["ECE_fixed_bin_absolute_difference"]<=1
        assert not any(r["n"] and r["observed_rate"] is None for r in rows)
    assert report["scores"]["B0_cvli_only"]["calibration"]["ECE_fixed_bin_absolute_difference"]>.08

def test_b0_has_positive_training_constant_brier_skill(report):
    vals=report["Brier_skill_and_prevalence"]
    assert vals["B0_Brier_skill_vs_pre_2026_constant"]>0
    assert vals["B0_Brier_skill_vs_pre_2026_constant"] > vals[
       "B1_Brier_skill_vs_pre_2026_constant"]
    naive=report["scores"]["naive_2025_training_positive_frequency"]["brier"]
    base=report["scores"]["B0_cvli_only"]["brier"]
    assert abs((1-base/naive)-vals["B0_Brier_skill_vs_pre_2026_constant"])<1e-5

def test_quarterly_stability_b0_better_in_primary_pr_auc(report):
    qr=report["quarterly_metrics"]
    assert all(q["B0"]["AP_PR_AUC"]>q["B1"]["AP_PR_AUC"]
               for q in (qr[0],qr[2]))
    assert qr[2]["B1"]["brier"] < qr[2]["B0"]["brier"]
    assert len(report["monthly_diagnostics"])==9
    assert all(s["B0_Brier_skill_vs_train_constant"]>0
               for s in report["monthly_diagnostics"])

def test_block_uncertainty_reports_descriptive_not_new_holdout(report):
    samp=report["descriptive_uncertainty"]
    assert samp["resamples"]==2000
    assert samp["small_n_calendar_blocks"]
    assert samp["does_not_certify_future_generalization"]
    assert samp["B0_Brier_skill_over_training_constant_95pct"][0]>0
    assert samp["B1_minus_B0_Brier_loss_95pct"][0]>0
    assert len(samp["B1_minus_B0_PR_AUC_95pct"])==2

def test_official_2026_public_count_corrob_not_model_source(report):
    chk=report["external_CVLI_count_only_integrity_checks"]
    assert chk["Fortaleza_2026_Q1_CVLI_Status"]==chk["Fortaleza_2026_Q1_official_SSPDS_press"]==87
    assert chk["Fortaleza_July_2025_Status"]==53
    assert chk["Fortaleza_July_2026_Status"]==20
    assert chk["aggregated_external_reference_never_used_as_model_feature_or_target"]
    assert report["no_MYSQL_or_SSPDS_occurrence_rows_used"]

def test_no_individual_scores_exported_and_no_2027(report):
    assert report["no_spatial_risk_rankings_or_individual_predictions_exported"]
    assert report["2027B1_not_opened"]
    assert report["NO_DEPLOY"]
    assert report["CVP_Status_partial_coverage"]
    assert report["CVP_missing_event_not_true_zero"]
    assert report["CVLI_2026_remaining_months_not_independently_reconciled"]

def test_no_fit_of_2026_labels_for_any_random_forest(monkeypatch):
    X,y,meta,_=ex.panel()
    train=(meta.year==2025).to_numpy()
    test=(meta.year==2026).to_numpy()
    assert train.sum()==test.sum()==1089
    original=v.rf_predict
    calls=[]
    def wrapped(inp,target,train_mask,test_mask):
        assert np.array_equal(train_mask,train)
        assert np.array_equal(test_mask,test)
        assert meta.loc[train_mask,"month"].max()<meta.loc[test_mask,"month"].min()
        calls.append(True)
        return original(inp,target,train_mask,test_mask)
    monkeypatch.setattr(v,"rf_predict",wrapped)
    r=v.run(save=False)
    assert len(calls)==2
    assert r["scores"]["B0_cvli_only"]["n"]==1089
