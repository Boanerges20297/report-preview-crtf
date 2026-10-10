"""R6.10 source integrity, complete horizons, and strict past-only temporal features."""
import numpy as np
import pytest
from scripts.r610_cvp_lagged_future_cvli import (
    data_matrices,design,cutoffs,LOOKBACKS,HORIZONS,
    MODEL_NAMES,TEMPORAL_PLACEBO_SHIFT,
    START,END,PRIMARY,K)


@pytest.fixture(scope="module")
def source():
    return data_matrices()


def test_daily_xlsx_reconciled_with_official_monthly_and_yearly(source):
    cvli,cvp,w,info=source
    assert cvli.shape==cvp.shape==(1096,10)
    assert info["official_cvp_annual"]=={
        "2023":29121,"2024":25085,"2025":19033}
    assert info["cvli_verified_annual"]=={
        "2023":738,"2024":834,"2025":743}
    assert info["cvp_unassigned_annual"]=={
        "2023":1218,"2024":1003,"2025":943}
    assert info["official_bairros_mapped"]==121
    assert info["real_geographic_undirected_edges"]==18


def test_no_borrowing_incidents_from_outside_ais(source):
    cvli,cvp,w,info=source
    assert int(cvp.sum())+sum(info["cvp_unassigned_annual"].values())==(
        29121+25085+19033)
    assert np.array_equal((w>0),(w.T>0))
    assert np.all(np.diag(w)==0)


@pytest.mark.parametrize("horizon",HORIZONS)
def test_target_windows_are_complete_disjoint_within_year(horizon):
    dates=cutoffs(horizon)
    for year in (2023,2024,2025):
        starts=[t for t,y in dates if y==year]
        assert starts==sorted(starts)
        assert all(b-a==horizon for a,b in zip(starts,starts[1:]))
        from datetime import datetime,timedelta
        year_end=(datetime(year+1,1,1)-START).days
        assert all(t+horizon<=year_end for t in starts)
    assert max(t+horizon for t,y in dates)<=(END-START).days


@pytest.mark.parametrize("lookback",LOOKBACKS)
@pytest.mark.parametrize("horizon",HORIZONS)
def test_all_horizons_valid_without_nonfinite_features(source,lookback,horizon):
    cvli,cvp,w,_=source
    x,y,m,l=design(cvli,cvp,w,lookback=lookback,horizon=horizon)
    assert set(x)==set(MODEL_NAMES[:4])
    assert len(y)==len(m)==len(l)
    assert all(np.isfinite(data).all() for data in x.values())
    assert all(a.shape[0]==len(y) for a in x.values())
    assert x["neighbor_cvp"].shape[1]==x["local_cvp"].shape[1]+3


@pytest.mark.parametrize("kind",("cvli","cvp"))
def test_current_or_future_events_never_enter_same_cutoff_features(source,kind):
    cvli,cvp,w,_=source
    x,y,meta,l=design(cvli,cvp,w,lookback=30,horizon=30)
    t=next(day for day,year in cutoffs(30) if year==2024)
    which=(meta.cutoff_day==t).to_numpy()
    ca= cvli.copy(); cb=cvp.copy()
    if kind=="cvli":
        ca[t:,0]+=99
    else:
        cb[t:,0]+=99
    newer,changed_y,meta2,_=design(ca,cb,w,lookback=30,horizon=30)
    for key in x:
        np.testing.assert_array_equal(x[key][which],newer[key][which])
    if kind=="cvli":
        assert not np.array_equal(y[which],changed_y[which])


def test_backward_cvp_placebo_does_not_affect_cvli_only(source):
    cvli,cvp,w,_=source
    a,ya,ma,la=design(cvli,cvp,w,lookback=30,horizon=30)
    b,yb,mb,lb=design(cvli,cvp,w,lookback=30,horizon=30,
                       cvp_shift=TEMPORAL_PLACEBO_SHIFT)
    np.testing.assert_array_equal(a["cvli_only"],b["cvli_only"])
    np.testing.assert_array_equal(ya,yb)
    np.testing.assert_array_equal(la,lb)
    assert not np.array_equal(a["neighbor_cvp"],b["neighbor_cvp"])


def test_permuting_graph_cannot_modify_earlier_cvli_or_local_features(source):
    cvli,cvp,w,_=source
    rng=np.random.default_rng(610)
    shift=rng.permutation(K)
    perm=w[shift,:][:,shift]
    a,ya,ma,la=design(cvli,cvp,w,lookback=30,horizon=30)
    b,yb,mb,lb=design(cvli,cvp,perm,lookback=30,horizon=30)
    for arm in ("cvli_only","municipal_cvp","local_cvp"):
        np.testing.assert_array_equal(a[arm],b[arm])
    assert not np.array_equal(a["neighbor_cvp"],b["neighbor_cvp"])


def test_invalid_horizons_cvp_future_shift_rejected(source):
    cvli,cvp,w,_=source
    with pytest.raises(ValueError):
        design(cvli,cvp,w,lookback=15,horizon=30)
    with pytest.raises(ValueError):
        design(cvli,cvp,w,lookback=30,horizon=60,cvp_shift=-30)
