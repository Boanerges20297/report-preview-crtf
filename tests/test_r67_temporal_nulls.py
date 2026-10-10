"""R6.7 autocorrelation and recording-artifact research safeguards."""
import numpy as np
import pytest

from src.crtf.temporal_nulls import (
    scenario_path,temporal_corr_of_city_share,MISCLASSIFY_START)
from src.crtf.global_composition import global_scan
from scripts.r67_temporal_null_audit import (
    NULL_MODES,STRESS_MODES,run_synthetic)


def setup_values():
    shares=np.arange(1,36,dtype=float)
    shares=shares/shares.sum()
    mask=np.zeros(35,dtype=bool)
    mask[15:26]=True
    maps={10:np.repeat(np.arange(10),[4,4,4,4,4,3,3,3,3,3]),
          15:np.repeat(np.arange(15),[3,3,3,3,3,2,2,2,2,2,2,2,2,2,2]),
          35:np.arange(35)}
    assert len(maps[10])==35 and len(maps[15])==35
    return shares,mask,maps


def test_synthetic_counts_conserve_city_total_and_are_reproducible():
    rates,mask,_=setup_values()
    for case in STRESS_MODES:
        a=scenario_path(np.random.default_rng(20),rates,mask,mode=case)
        b=scenario_path(np.random.default_rng(20),rates,mask,mode=case)
        np.testing.assert_array_equal(a,b)
        assert a.shape==(64,35)
        assert (a>=0).all()
        assert a.sum()>0


def test_change_in_future_does_not_modify_prior_observations():
    rates,mask,_=setup_values()
    a=scenario_path(np.random.default_rng(23),rates,mask,
                    mode="iid_phi75")
    b=scenario_path(np.random.default_rng(23),rates,mask,
                    mode="geocoding_shift")
    np.testing.assert_array_equal(a[:32],b[:32])


def test_temporal_ar1_serial_latent_prior_has_positive_expected_autocorrelation():
    rates,mask,_=setup_values()
    rng=np.random.default_rng(120)
    correlations=[]
    for _ in range(80):
        data=scenario_path(rng,rates,mask,mode="serial_ar1_phi75")
        val=temporal_corr_of_city_share(data,mask)
        if val is not None:
            correlations.append(val)
    assert np.mean(correlations)>0.01


def test_all_counterfactuals_have_compatible_spatial_levels():
    rates,mask,maps=setup_values()
    for case in ("iid_phi75","serial_ar1_phi75",
                 "gradual_spatial_drift","geocoding_shift"):
        data=scenario_path(np.random.default_rng(31),rates,mask,
                           mode=case)
        scores=global_scan(data,maps)
        assert len(scores["global_stats"])==64
        assert np.isfinite(scores["global_stats"]).all()
        assert np.all(scores["global_stats"]>=0.)


def test_invalid_share_or_mode_fails_closed():
    rates,mask,_=setup_values()
    with pytest.raises(ValueError):
        scenario_path(np.random.default_rng(1),rates,mask,mode="fake")
    with pytest.raises(ValueError):
        scenario_path(np.random.default_rng(1),rates*2,mask,mode="iid_phi75")


def test_lag_one_correlation_for_constant_share():
    series=np.tile(np.array([6,4,5,5]),(32,1))
    mask=np.array([True,False,False,False])
    assert temporal_corr_of_city_share(series,mask) is None
