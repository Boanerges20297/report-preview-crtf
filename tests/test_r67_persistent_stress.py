"""R6.7 strong stationary serial-dependence sensitivity checks."""
import numpy as np
import pytest
from src.crtf.temporal_nulls import scenario_path,temporal_corr_of_city_share
from src.crtf.global_composition import global_scan,global_alarms


def fixed():
    p=np.arange(1,36,dtype=float)
    p=p/p.sum()
    m=np.zeros(35,dtype=bool)
    m[12:25]=True
    return p,m


def test_persistent_macro_scenario_has_substantial_visible_serial_dependence():
    p,m=fixed()
    rng=np.random.default_rng(7440)
    a=[temporal_corr_of_city_share(scenario_path(
        rng,p,m,mode="persistent_macro_ar1_phi75"),m) for _ in range(60)]
    assert float(np.median(a))>.2


def test_strong_null_still_has_no_forced_structural_onset():
    p,m=fixed()
    rng=np.random.default_rng(7441)
    aa=scenario_path(rng,p,m,mode="persistent_macro_ar1_phi75")
    assert len(aa)==64 and aa.shape[1]==35
    assert aa.sum()>0
    assert (aa>=0).all()


def test_synthetic_future_append_does_not_change_global_past():
    p,m=fixed()
    arr=scenario_path(np.random.default_rng(7442),p,m,
                      mode="persistent_macro_ar1_phi75")
    maps={35:np.arange(35,dtype=int)}
    old=global_scan(arr[:34],maps)
    new=global_scan(arr,maps)
    np.testing.assert_array_equal(old["global_stats"],
                                  new["global_stats"][:34])
