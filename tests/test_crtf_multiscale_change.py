"""R6.5 invariants for multiscale conservative observational change scan."""
import numpy as np
import pytest

from src.crtf.multiscale_change import (
    MultiscalePolicy,scoring_windows,extract_alarms)
from scripts.r65_multiscale_hierarchical_audit import (
    sample_null,sample_shift,variants,ONSET)


def test_past_scores_unchanged_when_appending_future_crimes():
    rng=np.random.default_rng(11)
    shares=np.array([.2,.1,.15,.25,.3])
    arr=sample_null(rng,shares)
    policy=MultiscalePolicy(prior_strength=20.)
    original=scoring_windows(arr[:35],shares,policy)
    future=arr.copy()
    future[35:]=0
    future[35:,0]=28
    latter=scoring_windows(future,shares,policy)
    np.testing.assert_array_equal(original["signed_scores"],
                                  latter["signed_scores"][:35])
    np.testing.assert_array_equal(original["best_scale_bins"],
                                  latter["best_scale_bins"][:35])


def test_steady_territory_does_not_force_positive_score():
    data=np.tile(np.array([4,5,6,7,8]),(48,1))
    shares=data[0]/data[0].sum()
    x=scoring_windows(data.astype(int),shares)
    assert np.max(np.abs(x["signed_scores"]))==pytest.approx(0.)


def test_last_day_not_used_until_complete_bin_received():
    counts=np.tile(np.array([4,5,6,7,8]),(18,1))
    share=counts[0]/counts[0].sum()
    x=scoring_windows(counts,share)
    assert np.all(x["signed_scores"][:17]==0)


def test_effect_gate_rejects_single_cvli_after_zero_historical_support():
    data=np.tile(np.array([0,4,4,4,4]),(48,1))
    data[-1,0]=1
    shares=np.full(5,.2)
    vals=scoring_windows(data,shares,MultiscalePolicy(
        scales_bins=(1,),prior_strength=20.))
    assert vals["signed_scores"][-1,0]==0


def test_extract_alarms_coalesces_repeated_flags():
    scores=np.array([[0.,0.],[3.,0.],[4.,0.],[0.,-3.],[0.,0.]])
    signs=np.sign(scores).astype(np.int8)
    scale=np.ones_like(scores,dtype=int)
    out=extract_alarms({"signed_scores":scores,
                        "directions":signs,
                        "best_scale_bins":scale},threshold=2.5)
    assert len(out["events"])==3
    assert len(out["episodes"])==2
    assert sorted(x["flags"] for x in out["episodes"])==[1,2]


def test_no_future_target_or_2025_tuning_in_policies():
    choices=variants()
    assert len(choices)==4
    assert choices["one_scale_unpooled_binomial"].scales_bins==(1,)
    assert choices["multiscale_hierarchical_overdispersed"].prior_strength==20
    assert choices["multiscale_hierarchical_overdispersed"].overdispersion_concentration==35


def test_calibrated_scale_validation_no_zero_division():
    data=np.zeros((48,5),dtype=int)
    shares=np.full(5,.2)
    x=scoring_windows(data,shares)
    assert np.isfinite(x["signed_scores"]).all()
    assert np.count_nonzero(x["signed_scores"])==0
    for bad in (
        np.array([0,.2,.3,.3,.2]),
        np.array([1.,0.,0.,0.,0.]),
        np.array([.2,.2,.2,.2,.3]),
    ):
        with pytest.raises(ValueError):
            scoring_windows(data,bad)


def test_synthetic_uses_conserved_city_count_not_events_created():
    rng=np.random.default_rng(18)
    shares=np.full(35,1/35)
    a=sample_shift(rng,shares,target=2,direction="up",overdisp=True)
    assert a.shape==(48,35)
    assert a.dtype.kind in "iu"
    assert a.min()>=0
    assert a.sum()>0
