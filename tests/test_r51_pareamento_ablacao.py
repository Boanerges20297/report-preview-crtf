"""R5.1: verify temporal ablation is genuine and spatial selection time-fenced."""
import numpy as np
import pandas as pd
import pytest

from scripts.r51_pareamento_ablacao import (
    spatial_signature_gap, spatial_only_loss, historical_columns,
    matched_independent_controls, AREA_L1_LIMIT, SUPPORT_L1_LIMIT)
from scripts.r5_independent_transitions import feature_target


def test_independent_marginal_gap_is_id_invariant_and_finite():
    a=(np.array([.1,.2,.7]),np.array([.8,.1,.1]),np.array([0,1,2]))
    b=(np.array([.7,.1,.2]),np.array([.1,.8,.1]),np.array([2,0,1]))
    assert spatial_signature_gap(a,b)==pytest.approx((0,0))
    assert spatial_only_loss(a,b)==pytest.approx(0.0)
    assert AREA_L1_LIMIT>0 and SUPPORT_L1_LIMIT>0


def test_ablation_removes_older_year_and_delta_not_just_redundant_difference():
    assert historical_columns(False,"one_lag")== (1,3,5,6)
    assert historical_columns(True,"one_lag")== (1,3,5,6,8)
    assert historical_columns(False,"two_lags")==tuple(range(7))
    assert historical_columns(True,"two_lags")==tuple(range(10))
    with pytest.raises(ValueError):
        historical_columns(True,"drop_only_delta")


def test_one_lag_features_not_affected_by_even_large_changes_to_older_year():
    direct={}
    region={}
    for year in (2022,2023,2024):
        for q in (1,2,3):
            ranks=np.array([.2,.5,.8,1.])
            direct[year,q]={"counts":np.array([1.,2.,3.,4.]),
                             "ranks":ranks.copy(),
                             "critical":ranks>=.75}
            region[year,q]=ranks.copy()
    x,y,_=feature_target(direct,region,target_year=2024,quarters=(1,))
    keep=historical_columns(True,"one_lag")
    direct[2022,1]["counts"]*=99.
    direct[2022,1]["ranks"][:]=.99
    region[2022,1][:]=.01
    x2,y2,_=feature_target(direct,region,target_year=2024,quarters=(1,))
    np.testing.assert_array_equal(x[:,keep],x2[:,keep])
    assert not np.array_equal(x,x2)
    np.testing.assert_array_equal(y,y2)


def test_null_matcher_refuses_future_years_before_accessing_geometry():
    mixed=pd.DataFrame({"year":[2022,2023,2024,2025],
                        "lon":[-38.5,-38.55,-38.56,-38.54],
                        "lat":[-3.7,-3.71,-3.72,-3.73]})
    with pytest.raises(ValueError,match="ONLY 2022-24"):
        matched_independent_controls(mixed,None,None,None,seed=7)
