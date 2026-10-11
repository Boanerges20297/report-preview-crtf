"""R6.19 STATUS-only 2025-2026 Belém ablation and no-time-leak safeguards."""
from pathlib import Path
import numpy as np
import pytest
from scripts import r619_belem_status_2025_2026_experiment as ex
from scripts import r619_status_geocoding_audit as geo

@pytest.fixture(scope="module")
def panel():
    return ex.panel()

@pytest.fixture(scope="module")
def result():
    return ex.run(save=False)

def test_source_month_range_and_fixed_neighborhood_geometry(panel):
    (a,b),y,meta,details=panel
    assert geo.MONTHS[0]=="2025-01"
    assert geo.MONTHS[-1]=="2026-09"
    assert len(geo.MONTHS)==21
    assert details["cvli"].shape==(21,121)
    assert details["cvp"].shape==(21,121)
    assert a.shape==(18*121,8)
    assert b.shape==(18*121,12)
    assert len(y)==18*121

def test_historical_status_source_counts_and_geo_loss(panel):
    (_, _),_,_,extra=panel
    assert int(extra["cvli"][:12].sum())==743
    assert int(extra["cvli"][12:].sum())==220
    assert int(extra["cvp"][:12].sum())==10183
    assert int(extra["cvp"][12:].sum())==3526
    assert all(r["assigned_to_bairro"]==r["total_api"]
               for r in extra["audit"] if r["category"]=="CVLI")
    assert sum(r["coordinates_outside_121_polygons"]
               for r in extra["audit"] if r["category"]=="CVP")==107

def test_no_2026_outcome_fit_and_2025_only_training(panel):
    x,y,meta,_=panel
    train=meta.year==2025
    test=meta.year==2026
    assert train.sum()==test.sum()==1089
    assert sorted(meta.loc[train,"month"].unique())[0]=="2025-04"
    assert meta.loc[train,"month"].max()=="2025-12"
    assert meta.loc[test,"month"].min()=="2026-01"
    assert meta.loc[test,"month"].max()=="2026-09"
    assert (meta.loc[test,"last_feature_month"]<meta.loc[test,"month"]).all()
    assert (meta.loc[train,"last_feature_month"]<meta.loc[train,"month"]).all()

def test_b1_equal_b0_feature_prefix_and_only_four_added(panel):
    (b0,b1),y,meta,_=panel
    np.testing.assert_array_equal(b0,b1[:,:b0.shape[1]])
    assert b0.shape[1]==len(ex.FEATURES_BASE)
    assert b1.shape[1]==len(ex.FEATURES_BASE)+len(ex.FEATURES_CVP)
    assert np.isfinite(b0).all() and np.isfinite(b1).all()

def test_future_target_changes_do_not_change_target_month_features(monkeypatch,panel):
    (a0,a1),y,meta,details=panel
    changed_cvli=details["cvli"].copy()
    changed_cvp=details["cvp"].copy()
    # September 2026 is target; features must end August 2026.
    changed_cvli[-1,0]+=2
    changed_cvp[-1,0]+=100
    changed_blocks={}
    for i,month in enumerate(geo.MONTHS):
        changed_blocks[("CVLI",month)]=changed_cvli[i]
        changed_blocks[("CVP",month)]=changed_cvp[i]
    monkeypatch.setattr(ex,"read_blocks",lambda:(changed_blocks,details["audit"]))
    (b0,b1),y2,meta2,_=ex.panel()
    subset=(meta.month=="2026-09").to_numpy()
    np.testing.assert_array_equal(a0[subset],b0[subset])
    np.testing.assert_array_equal(a1[subset],b1[subset])
    assert (y[subset]!=y2[subset]).any()
    assert (y[meta.year==2025]==y2[meta2.year==2025]).all()

def test_null_rate_is_not_76pct_accuracy_claim(result):
    assert result["status"]=="RETROSPECTIVE_RESEARCH_2026_PREVIOUSLY_SEEN_NOT_BLIND"
    assert result["B0"]["positive_bairro_months"]==156
    assert result["B0"]["instances"]==1089
    assert result["B1"]["prevalence"]==result["B0"]["prevalence"]
    assert result["B0"]["pr_auc_average_precision"]>result["B0"]["prevalence"]

def test_single_challenger_cvp_observed_did_not_win_primary_metrics(result):
    assert result["delta_PR_AUC_B1_minus_B0"]<0
    assert result["delta_Brier_B1_minus_B0"]>0
    assert result["delta_LogLoss_B1_minus_B0"]>0
    assert result["paired_month_bootstrap_Brier_gain_B1_over_B0_95pct"][1]<0
    assert result["B1"]["recall_at_20pct_territory"]>result["B0"]["recall_at_20pct_territory"]

def test_no_unapproved_sources_or_exports(result):
    assert result["data_source"]=="ONLY Status API sourcesId 202 CVLI & 204 CVP"
    assert result["no_MySQL_SSPDS_rows_used"]
    assert result["no_individual_predictions_or_area_rankings_exported"]
    assert result["not_actionable_operational_model"]
    assert result["2027_holdout_untouched"]
    assert result["CVP_zero_means_zero_observed_rows_not_zero_real_crime"]
    assert not result["CVP_official_historical_completeness_verified"]
    assert not result["CVLI_2026_official_independent_completeness_verified"]
