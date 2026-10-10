"""R6 GA objective is finite, time-fenced, and not total-event maximization."""
import numpy as np
import pandas as pd
import pytest
from src.crtf.arte.tension_objective import (
    histogram_spacetime,evaluate_tension_geometry,rank_discount_gain)


def test_total_cvli_same_for_different_geometry_but_spacetime_distribution_changes():
    rng=np.random.default_rng(10)
    events=pd.DataFrame({
        "event_time":pd.to_datetime("2024-12-31")-pd.to_timedelta(
            np.repeat(np.arange(10)*30,14),unit="D"),
        "lon":np.r_[np.repeat(-38.56,70),np.repeat(-38.50,70)]+rng.normal(0,.002,140),
        "lat":np.repeat(-3.76,140)+rng.normal(0,.002,140),
    })
    a=np.array([[-38.56,-3.76],[-38.50,-3.76]])
    b=np.array([[-38.58,-3.76],[-38.54,-3.76]])
    cutoff=pd.Timestamp("2024-12-31")
    one=histogram_spacetime(events,a,cutoff=cutoff,window_days=30,windows=10)
    two=histogram_spacetime(events,b,cutoff=cutoff,window_days=30,windows=10)
    assert one.sum()==two.sum()==140
    assert not np.array_equal(one,two)


def test_future_events_do_not_change_pre_cutoff_fitness_counts():
    events=pd.DataFrame({
        "event_time":pd.date_range("2024-01-01",periods=365,freq="D"),
        "lon":np.where(np.arange(365)%2,-38.56,-38.50),
        "lat":np.full(365,-3.76)})
    centers=np.array([[-38.56,-3.76],[-38.50,-3.76]])
    cutoff=pd.Timestamp("2024-12-31")
    old=histogram_spacetime(events,centers,cutoff=cutoff,window_days=30,windows=10)
    new=pd.concat([events,pd.DataFrame({
        "event_time":[pd.Timestamp("2025-01-15")]*100,
        "lon":[-38.50]*100,"lat":[-3.76]*100})],ignore_index=True)
    np.testing.assert_array_equal(old,histogram_spacetime(
        new,centers,cutoff=cutoff,window_days=30,windows=10))


def test_training_objective_never_reinterprets_rank_as_probability():
    history=np.array([
        [15,5,3,2],[15,4,4,2],[10,9,4,2],[7,11,4,3],
        [6,14,4,1],[5,15,3,2],
    ],dtype=float)
    report=evaluate_tension_geometry(history,[.25]*4)
    assert np.isfinite(report["objective"])
    assert 0<=report["train_internal_ndcg"]<=1
    assert report["training_cvli_events"]==int(history.sum())
    assert report["not_a_future_forecast"]
    assert report["sliver_fraction"]==0


def test_small_areas_are_penalized_not_rewarded_for_raw_concentration():
    counts=np.tile(np.array([15,10,5,5]),(6,1))
    stable=evaluate_tension_geometry(counts,[.25]*4)
    sliver=evaluate_tension_geometry(counts,[.0001,.2499,.25,.5])
    assert sliver["objective"]<stable["objective"]


def test_tied_ranking_is_deterministic_and_invalid_counts_blocked():
    assert rank_discount_gain([.3,.3,0,0],[1,0,0,0],top_fraction=.25)==1
    with pytest.raises(ValueError):
        evaluate_tension_geometry(np.zeros((5,4)),[.25]*4)
    with pytest.raises(ValueError):
        rank_discount_gain([1,2],[1,-1])
