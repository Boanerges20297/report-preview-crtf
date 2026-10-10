"""R5 checks: time fences, transition definitions and score validity."""
import numpy as np
import pandas as pd
import pytest

from scripts.r5_independent_transitions import (
    feature_target, transition_labels, score_binary,
    independent_kmeans_centroids, signature_distances,
)


def _toy_direct():
    d={}
    for y in (2022,2023,2024,2025):
        for q in (1,2,3):
            flags=np.array([False,True,False,True])
            d[(y,q)]={"counts":np.array([0.,4.,1.,8.])+y-2022,
                       "ranks":np.array([.125,.75,.375,1.]),
                       "critical":flags.copy()}
    return d


def test_future_labels_cannot_enter_features():
    d=_toy_direct()
    x1,y1,p1=feature_target(d,target_year=2025)
    d[(2025,1)]["critical"]=~d[(2025,1)]["critical"]
    d[(2025,1)]["counts"][:]=999
    d[(2025,1)]["ranks"][:]=.01
    x2,y2,p2=feature_target(d,target_year=2025)
    np.testing.assert_array_equal(x1,x2)
    np.testing.assert_array_equal(p1,p2)
    assert not np.array_equal(y1,y2)


def test_projection_features_require_two_prior_years():
    d=_toy_direct()
    proj={(yr,q):np.full(4,float(yr-2022)/10)
          for yr in (2022,2023,2024) for q in (1,2,3)}
    x,_,_=feature_target(d,proj,target_year=2024,quarters=(1,))
    assert x.shape==(4,10)
    # Feature history for 2025 genuinely needs 2024, never 2025.
    del proj[(2024,1)]
    with pytest.raises(KeyError):
        feature_target(d,proj,target_year=2025,quarters=(1,))


def test_transition_four_states():
    a=np.array([False,False,True,True])
    b=np.array([False,True,True,False])
    np.testing.assert_array_equal(transition_labels(a,b),[0,1,2,3])
    with pytest.raises(ValueError):
        transition_labels(a,b[:2])


def test_null_rejects_evaluation_points_even_if_coordinates_look_valid():
    rows=pd.DataFrame({"year":[2022,2023,2025],
                       "lon":[-38.5,-38.51,-38.52],
                       "lat":[-3.7,-3.71,-3.72]})
    with pytest.raises(ValueError,match="development-only"):
        independent_kmeans_centroids(rows,seed=42,k=2)


def test_scores_and_unlabeled_signatures():
    s=score_binary([0,1,0,1],[.1,.8,.2,.9])
    assert s["auc"]==1.0
    assert s["positives"]==2
    assert score_binary([0,0],[.2,.3])["auc"] is None
    with pytest.raises(ValueError):
        score_binary([0,1],[.2,1.1])
    a=(np.array([.1,.9]),np.array([.8,.2]),np.array([1,0]))
    b=(np.array([.9,.1]),np.array([.2,.8]),np.array([0,1]))
    assert signature_distances(a,b)=={"area_sorted_L1":0.,"support_sorted_L1":0.}
