"""CRTF R5.2 spatial-only control invariants and reproducibility."""
import numpy as np
import pandas as pd
import pytest

from scripts.r52_support_comum import (
    historical_only,density_weights,independent_spatial_centroids,audit_seed,
    diagnostic_agreement,permitted,weighted_gap_objective,
    AREA_L1_LIMIT,SUPPORT_L1_LIMIT)


def toy():
    rng=np.random.default_rng(42)
    n=80
    return pd.DataFrame({
        "year":np.tile([2022,2023,2024,2023],n//4),
        "event_time":pd.date_range("2022-01-01",periods=n,freq="D"),
        "lon":rng.uniform(-38.65,-38.45,n),
        "lat":rng.uniform(-3.85,-3.65,n)})


def test_weights_depend_on_spatial_location_not_calendar_or_year():
    df=toy()
    w=density_weights(df,grid_km=.8,alpha=1.)
    copied=df.copy()
    copied["year"]=2024
    copied["event_time"]=pd.Timestamp("2024-01-01")
    np.testing.assert_allclose(w,density_weights(copied,grid_km=.8,alpha=1.))
    assert w.mean()==pytest.approx(1.)
    np.testing.assert_allclose(density_weights(df,1.6,0.),np.ones(len(df)))


def test_independent_initializer_ignores_order_and_never_accepts_future():
    df=toy()
    orig=independent_spatial_centroids(df,seed=7,alpha=.5,grid_km=1.6,k=4)
    reorder=independent_spatial_centroids(df.sample(frac=1,random_state=99),
                                           seed=7,alpha=.5,grid_km=1.6,k=4)
    np.testing.assert_allclose(orig,reorder)
    with pytest.raises(ValueError,match="development-only"):
        independent_spatial_centroids(
            pd.concat([df,df.assign(year=2025)]),seed=7,alpha=0,
            grid_km=.8,k=4)


def test_training_assignment_agreement_label_invariant():
    r=(np.array([]),np.array([]),np.array([0,0,1,1,2,2]))
    c=(np.array([]),np.array([]),np.array([2,2,0,0,1,1]))
    assert diagnostic_agreement(r,c)==pytest.approx(1.0)
    mixed=(np.array([]),np.array([]),np.array([0,1,0,1,0,1]))
    assert diagnostic_agreement(r,mixed)<1.


def test_fixed_gate_requires_both_metrics():
    assert permitted((AREA_L1_LIMIT,SUPPORT_L1_LIMIT))
    assert not permitted((AREA_L1_LIMIT+1e-3,SUPPORT_L1_LIMIT/2))
    assert not permitted((AREA_L1_LIMIT/2,SUPPORT_L1_LIMIT+1e-3))
    assert weighted_gap_objective((0,0))==0.
    assert weighted_gap_objective((AREA_L1_LIMIT,SUPPORT_L1_LIMIT))==pytest.approx(2.)


def test_research_loader_rejects_years_outside_development():
    df=toy()
    with pytest.raises(ValueError,match="ONLY 2022-24"):
        historical_only(df.assign(year=2025))
    # Even the top-level seed runner refuses evaluation rows before fitting.
    with pytest.raises(ValueError,match="ONLY 2022-24"):
        audit_seed(df.assign(year=2025),None,seed=7,iterations=2)
