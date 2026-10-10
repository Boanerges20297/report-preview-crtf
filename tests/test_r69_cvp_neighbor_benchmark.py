"""R6.9: CVP genuine historical source, spatial graph, future fence."""
import numpy as np
import pytest

from src.crtf.cvp_historical_crosswalk import load_crosswalk,AIS_NOMES
from scripts.r69_cvp_neighbor_incremental_benchmark import (
    ROOT,AIS,MONTHS,LEVELS,matrix_from_sources,build_design,
    single_fit,eval_holdout)


def test_all_official_neighborhoods_crosswalked_and_neighbors_are_real():
    data=load_crosswalk(ROOT,strict=True)
    assert data["geo_count"]==121
    assert data["matching_count"]==121
    assert not data["missing_geo"]
    assert not data["unused_official"]
    assert data["neighbor_count"]==18
    assert not data["isolated_ais"]


def test_verifiable_annual_cvp_totals_and_historical_code_identity():
    cvli,cvp,w,info=matrix_from_sources()
    assert info["official_cvp_by_year"]=={
        "2023":29121,"2024":25085,"2025":19033}
    assert info["verified_cvli_by_year"]=={
        "2023":738,"2024":834,"2025":743}
    codes=info["2025_pdf_identity_verified"]
    assert codes["xlsx_AIS08_vs_2025_PDF_AIS1_Jan"]==108
    assert codes["xlsx_AIS16_vs_2025_PDF_AIS3_Jan"]==163
    assert codes["xlsx_AIS05_vs_2025_PDF_AIS4_Jan"]==111
    assert codes["xlsx_AIS08_vs_2024_PDF_AIS1_Jan"]==153
    assert cvli.shape==cvp.shape==(36,10)


def test_adjacency_is_topological_symmetric_and_no_self_or_isolate():
    a,b,w,_=matrix_from_sources()
    assert np.all(np.diag(w)==0)
    assert np.allclose(w.sum(axis=1),1.)
    assert np.array_equal(w>0,w.T>0)
    assert np.count_nonzero(w)==36


def test_features_at_prediction_month_are_invariant_to_future_cvli():
    a,b,w,_=matrix_from_sources()
    X0,y,meta,th,lab=build_design(a,b,w)
    a2=a.copy();a2[18:,3]+=90
    X1,_,_,_,_=build_design(a2,b,w)
    for method in LEVELS:
        np.testing.assert_array_equal(
            X0[method][meta.month=="2024-07"],
            X1[method][meta.month=="2024-07"])
    assert y[meta.month=="2024-07"].sum()!=a2[18].sum()


def test_features_at_prediction_month_are_invariant_to_current_future_cvp():
    a,b,w,_=matrix_from_sources()
    X0,y,meta,th,lab=build_design(a,b,w)
    b2=b.copy();b2[18:,2]+=130
    X1,_,_,_,_=build_design(a,b2,w)
    for method in LEVELS:
        np.testing.assert_array_equal(
            X0[method][meta.month=="2024-07"],
            X1[method][meta.month=="2024-07"])


def test_neighbor_features_differ_from_local_cvp_for_real_graph():
    a,b,w,_=matrix_from_sources()
    X,_,_,_,_=build_design(a,b,w)
    assert X[LEVELS[3]].shape[1]==X[LEVELS[2]].shape[1]+3
    assert not np.allclose(X[LEVELS[3]][:,-3:],
                           X[LEVELS[3]][:,-6:-3])


def test_temporal_training_and_holdout_years_disjoint():
    a,b,w,_=matrix_from_sources()
    X,y,meta,th,lab=build_design(a,b,w)
    for dev,hold in ((2023,2024),(2024,2025)):
        out=eval_holdout(X,y,meta,th,lab,
                         train_end_year=dev,test_year=hold)
        assert out["test_area_months"]==120
        assert out["train_last_year"]<out["evaluated_year"]
        assert all(name in out["scores"] for name in LEVELS)


def test_invalid_lookahead_train_fails_closed():
    a,b,w,_=matrix_from_sources()
    X,y,meta,th,lab=build_design(a,b,w)
    with pytest.raises(ValueError):
        eval_holdout(X,y,meta,th,lab,train_end_year=2025,test_year=2024)
