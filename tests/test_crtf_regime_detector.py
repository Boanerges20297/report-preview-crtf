"""R6.2 observational detector invariants; no claims of predictive calibration."""
import numpy as np
import pandas as pd
import pytest
from src.crtf.regime_detector import (
    RegimeDetectionPolicy,disjoint_territory_bins,
    scan_change_statistic,benjamini_hochberg,detect_regime_changes)


def test_half_open_windows_exclude_future_and_conserve_events():
    policy=RegimeDetectionPolicy(min_city_events_per_window=1,bootstrap_replicates=200)
    cutoff=pd.Timestamp("2025-01-01")
    days=[cutoff-pd.Timedelta(days=i) for i in range(1,211)]
    future=[cutoff,cutoff+pd.Timedelta(days=1)]
    times=pd.to_datetime(days+future)
    events=pd.DataFrame({"event_time":times})
    labels=np.array([i%3 for i in range(len(times))])
    a=disjoint_territory_bins(events,labels,3,cutoff,policy)
    assert a.shape==(7,3)
    assert a.sum()==210
    assert np.array_equal(a.sum(axis=1),np.array([30]*7))
    changed=labels.copy()
    changed[-2:]=2
    b=disjoint_territory_bins(events,changed,3,cutoff,policy)
    np.testing.assert_array_equal(a,b)


def test_bh_correction_controls_territorial_multiplicity():
    q=benjamini_hochberg([.001,.04,.05,.5,1.])
    assert q[0]==pytest.approx(.005)
    assert q[1]==pytest.approx(.08333333,abs=1e-6)
    assert q[2]==pytest.approx(.08333333,abs=1e-6)
    assert (q>=np.array([.001,.04,.05,.5,1.])).all()


def test_simulated_large_persistent_spatial_share_shift_detectable():
    # Synthetic ONLY: city volume constant, spatial share moves sharply.
    n=200
    early=np.array([[8,48,48,48,48]]*4)
    later=np.array([[48,38,38,38,38]]*3)
    counts=np.concatenate([early,later],axis=0)
    policy=RegimeDetectionPolicy(bootstrap_replicates=400)
    out=detect_regime_changes(counts,cutoff="2025-01-01",
                              seed=7,policy=policy)
    lead=out["territories"][0]
    assert lead["status"]=="candidate_upward_regime_break"
    assert lead["scan_bh_qvalue"]<.10
    assert lead["observed_share_ratio_post_pre_scan"]>3
    assert lead["last_60d_cvli"]>=4


def test_flat_spatial_distribution_not_forced_into_regime_change():
    counts=np.tile([8,48,48,48,48],(7,1))
    out=detect_regime_changes(
        counts,cutoff="2025-01-01",policy=RegimeDetectionPolicy(
            bootstrap_replicates=250),seed=10)
    assert all(not x["status"].startswith("candidate_") for x in out["territories"])
    assert not out["publication_allowed"]


def test_invalid_cohort_abstains_and_bad_scans_fail_closed():
    policy=RegimeDetectionPolicy(min_city_events_per_window=12)
    events=pd.DataFrame({"event_time":pd.to_datetime(["2025-01-01"])})
    with pytest.raises(ValueError):
        disjoint_territory_bins(events,[0],3,"2025-02-01",policy)
    with pytest.raises(ValueError):
        scan_change_statistic([1,2],[1,2])
    with pytest.raises(ValueError):
        detect_regime_changes(np.zeros((7,5),dtype=int),
                              cutoff="2025-01-01")
