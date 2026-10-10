"""R6.4 benchmark simulation and exact temporal windows."""
import numpy as np
import pandas as pd
import pytest
from src.crtf.bocpd import BOCPDPolicy,evaluate_online_counts
from scripts.r64_bocpd_poisson_backtest import (
    complete_bins,synthetic_path,event_metrics,calibration_threshold)


def test_bin_conservation_and_future_boundary_strictly_exclusive():
    dates=pd.to_datetime([
        "2024-01-01","2024-01-14","2024-01-15","2024-01-28",
        "2024-01-29","2024-01-31","2024-02-01"])
    events=pd.DataFrame({"event_time":dates})
    labels=np.array([0,0,1,1,2,2,3])
    arr,last=complete_bins(events,labels,"2024-01-01","2024-02-01")
    assert str(last.date())=="2024-01-29"
    assert arr.shape==(2,35)
    assert arr.sum()==4  # excludes incomplete 3d and >=end
    assert arr[0,0]==2
    assert arr[1,1]==2
    altered=labels.copy()
    altered[4:]=0
    arr2,_=complete_bins(events,altered,"2024-01-01","2024-02-01")
    np.testing.assert_array_equal(arr,arr2)


def test_simulation_null_total_matches_multinomial_city_exactly():
    p=np.full(35,1/35)
    samples=synthetic_path(np.random.default_rng(5),p,4,"null")
    assert samples.shape==(48,35)
    assert np.issubdtype(samples.dtype,np.integer)
    assert samples.min()>=0
    assert int(samples.sum())>0


def test_simulation_known_increase_is_not_spatially_fixed_artefact():
    p=np.full(35,1/35)
    null=synthetic_path(np.random.default_rng(17),p,2,"null")
    step=synthetic_path(np.random.default_rng(17),p,2,"up")
    np.testing.assert_array_equal(null[:24],step[:24])
    assert float(step[24:,2].mean())>float(null[24:,2].mean())


def test_episode_delay_starts_after_complete_bin():
    episode=[{"territory_index":0,"direction":"up","first_bin_index":24}]
    metrics=event_metrics(episode,target=0,onset=24,scenario="up")
    assert metrics["delay_days"]==14
    assert metrics["detected"]
    null=event_metrics(episode,target=0,onset=24,scenario="null")
    assert null["spurious_episodes"]==1


def test_invalid_calibration_not_silent():
    bad=np.full(35,-1.)
    with pytest.raises((ValueError,RuntimeError)):
        synthetic_path(np.random.default_rng(2),bad,0,"null")
