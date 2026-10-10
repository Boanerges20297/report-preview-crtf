"""Genetic adaptation constraints; all data synthetic and no operational changes."""
from __future__ import annotations

from copy import deepcopy
from datetime import timedelta
import numpy as np
import pandas as pd
import pytest
from shapely.geometry import box, mapping

from src.crtf.arte.adaptive_ga import GAPolicy, propose_adaptive_ga, km_distance
from src.crtf.arte.config import ARTEConfig


def setup():
    # Toy planar lon/lat neighborhood for five gene-centroids.
    prior=np.array([[-38.60,-3.80],[-38.57,-3.79],[-38.54,-3.78],
                    [-38.51,-3.77],[-38.48,-3.76]])
    boundary=mapping(box(-38.8,-4.0,-38.3,-3.5))
    dates=pd.date_range("2024-01-01",periods=120,freq="7D")
    arr=np.array([prior[i%5]+[.003,.002] for i in range(120)])
    frames=pd.DataFrame({"event_time":dates,
                         "lon":arr[:,0],"lat":arr[:,1]})
    return prior,boundary,frames


def objective(x):
    # Synthetic fitness optimum ~0.25 km to the east of the anchor
    anchor=np.array([-38.60,-3.80])
    dx=(x[0,0]-anchor[0])*111.
    return float(1.0-((dx-.25)**2)*.5)


def adapt(data, cutoff="2025-09-01"):
    prior,boundary,_=setup()
    return propose_adaptive_ga(data,prior,boundary,cutoff=cutoff,
        policy=GAPolicy(seed=19,population=8,generations=5,
                        max_shift_km=.8,move_penalty=.001,
                        relabel_penalty=.001,min_adjusted_gain=.00001),
        config=ARTEConfig(k=5),
        fitness=objective)


def test_genetic_algorithm_runs_constrained():
    old,outline,d=setup()
    a=adapt(d)
    assert a["events_visible"]==sum(d.event_time<=pd.Timestamp("2025-09-01"))
    assert a["activated"] is False
    assert a["evaluation_only"] is True
    assert a["average_movement_km"]<=.8
    assert float(km_distance(a["geometry_proposal"],old).max())<=.800001
    assert a["changed_assignment_fraction"]<=.15


def test_same_cutoff_and_seed_yield_same_candidate():
    _,_,frame=setup()
    a=adapt(frame)
    b=adapt(frame.copy(deep=True))
    np.testing.assert_array_equal(a["geometry_proposal"],b["geometry_proposal"])
    assert a["adjusted_gain"]==b["adjusted_gain"]


def test_adaptive_geometry_does_not_depend_on_historical_ais_labels():
    # AIS boundaries/numbering change over time. Geographic training must not.
    _, _, events=setup()
    original=events.copy()
    original["ais"]=["AIS ANTIGA 1"]*len(events)
    revised=events.copy()
    revised["ais"]=["AIS 2026 "+str(i%8) for i in range(len(events))]
    first=adapt(original)
    second=adapt(revised)
    np.testing.assert_array_equal(first["geometry_proposal"],second["geometry_proposal"])
    assert first["adjusted_gain"]==second["adjusted_gain"]
    assert first["events_visible"]==second["events_visible"]


def test_changes_in_future_must_not_affect_proposal():
    old,outline,d=setup()
    baseline=adapt(d)
    future=pd.DataFrame({"event_time":[pd.Timestamp("2027-01-01")]*20,
                         "lon":[-38.50]*20,"lat":[-3.75]*20})
    altered=adapt(pd.concat([d,future],ignore_index=True))
    np.testing.assert_array_equal(baseline["geometry_proposal"],
                                  altered["geometry_proposal"])
    assert baseline["events_visible"]==altered["events_visible"]
    assert baseline["adjusted_gain"]==altered["adjusted_gain"]


def test_abstention_when_fitness_cannot_improve():
    prior,boundary,d=setup()
    a=propose_adaptive_ga(d,prior,boundary,cutoff="2025-09-01",
                          config=ARTEConfig(k=5),fitness=lambda x:1.,
                          policy=GAPolicy(generations=3,population=6))
    assert a["accepted_training_gate"] is False
    np.testing.assert_array_equal(a["geometry_proposal"],prior)


def test_invalid_prior_outside_official_city_fails():
    prior,boundary,d=setup()
    prior[0]=[-37.0,-3.0]
    with pytest.raises(ValueError,match="inside the official"):
        propose_adaptive_ga(d,prior,boundary,cutoff="2025-09-01",
                            config=ARTEConfig(k=5),fitness=objective)


def test_pre_cutoff_training_source_immutable_and_not_changed():
    prior,boundary,d=setup()
    original=d.copy(deep=True)
    result=adapt(d)
    pd.testing.assert_frame_equal(d,original)
    assert np.array_equal(prior,result["prior_centroids"])


def test_bounds_and_no_future_training_with_sparse_events():
    prior,boundary,d=setup()
    with pytest.raises(ValueError,match="Insufficient"):
        propose_adaptive_ga(d,prior,boundary,cutoff="2024-01-15",
                            config=ARTEConfig(k=5),fitness=objective)
