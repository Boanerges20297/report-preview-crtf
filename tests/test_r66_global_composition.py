"""R6.6 invariant tests: global-first, nested partitions, causal time fence."""
import numpy as np
import pytest

from src.crtf.global_composition import (
    GlobalPolicy,nested_partition,aggregate_levels,
    multinomial_glr_contributions,global_scan,global_alarms)


def maps():
    x=np.column_stack([np.arange(35,dtype=float),np.sin(np.arange(35))])
    count=np.arange(1,36,dtype=int)
    return nested_partition(x,count)


def test_nested_levels_are_fixed_and_conserve_every_event():
    partitions=maps()
    assert set(partitions)=={10,15,35}
    assert all(len(np.unique(partitions[k]))==k for k in partitions)
    fine=np.arange(1,36,dtype=int)[None,:]
    aggregated=aggregate_levels(np.tile(fine,(3,1)),partitions)
    assert all(v.shape==(3,k) for k,v in aggregated.items())
    assert all(np.array_equal(v.sum(axis=1),np.tile(fine.sum(),3))
               for v in aggregated.values())


def test_glr_zero_for_identical_composition_different_city_totals():
    stat,local=multinomial_glr_contributions(
        np.array([10,20,30]),np.array([20,40,60]))
    assert stat==pytest.approx(0.,abs=1e-10)
    assert np.all(local>=0)
    assert sum(local)==pytest.approx(stat)


def test_glr_strong_positive_for_redistribution():
    stat,local=multinomial_glr_contributions(
        np.array([100,1,1]),np.array([1,100,1]))
    assert stat>150
    assert local.shape==(3,)


def test_glr_invariant_to_relabelling():
    before=np.array([10,5,45,20]);after=np.array([45,20,5,10])
    a,_=multinomial_glr_contributions(before,after)
    b,_=multinomial_glr_contributions(before[[3,2,0,1]],
                                      after[[3,2,0,1]])
    assert a==pytest.approx(b)


def test_future_not_visible_in_prior_global_state():
    groups=maps()
    rng=np.random.default_rng(42)
    prior=rng.multinomial(50,np.ones(35)/35,size=30)
    future=np.zeros((7,35),dtype=int)
    future[:,0]=50
    common=global_scan(prior,groups)
    extra=global_scan(np.vstack([prior,future]),groups)
    np.testing.assert_array_equal(common["global_stats"],
                                  extra["global_stats"][:len(prior)])
    np.testing.assert_array_equal(common["winner_k"],
                                  extra["winner_k"][:len(prior)])
    assert common["global_stats"][:17].max()==0


def test_only_global_qualified_threshold_can_release_descriptive_fraction():
    fake={
        "global_stats":np.array([1.,100.,2.]),
        "winner_k":np.array([10,10,10]),
        "winner_recent_days":np.array([28,56,84]),
        "winner_contributions":[np.array([1.,4.])]*3,
    }
    hidden=global_alarms(fake,threshold=50.,allow_localization=False)
    assert len(hidden["events"])==1
    assert "leading_coarse_contribution_fraction" not in hidden["events"][0]
    shown=global_alarms(fake,threshold=50.,allow_localization=True)
    assert shown["events"][0]["leading_coarse_contribution_fraction"]==pytest.approx(.8)
    assert all("territory_index" not in a for a in shown["events"])


def test_successive_global_alarm_flags_are_one_episode():
    fake={
        "global_stats":np.array([0.,20.,22.,23.,0.,0.,0.,20.]),
        "winner_k":np.full(8,10),
        "winner_recent_days":np.full(8,28),
        "winner_contributions":[None]*8,
    }
    report=global_alarms(fake,threshold=10.)
    assert len(report["events"])==4
    assert len(report["episodes"])==2
    assert [r["flags"] for r in report["episodes"]]==[3,1]


def test_bad_spatial_levels_and_counts_fail_closed():
    arr=np.zeros((10,35),dtype=int)
    with pytest.raises(ValueError):
        aggregate_levels(arr,{15:np.full(35,15,dtype=int)})
    with pytest.raises(ValueError):
        multinomial_glr_contributions([0,0],[1,3])
    with pytest.raises(ValueError):
        global_alarms({"global_stats":[]},0)
