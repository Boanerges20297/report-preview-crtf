"""R6.3: held-out future label, chronology and geographic-neighbor controls."""
import numpy as np
import pandas as pd
import pytest

# Research model dependencies are intentionally absent in runtime production.
pytest.importorskip('lightgbm')
pytest.importorskip('xgboost')
pytest.importorskip('catboost')

from scripts.r63_auditar_rotulos_regime import (
    sustained_shift_labels,cutoffs_for_provisional_test)
from scripts.r63_benchmark_rankers_regime import (
    features_asof,metrics_for_rank,train_models,K)


def test_sustained_label_requires_both_future_windows_not_single_spike():
    # 5 territories, baseline n=100 -> share 0.1 for first.
    before=np.array([10,20,20,20,30])
    high=np.array([5,5,5,5,5])
    low=np.array([0,7,6,6,6])
    ups,_=sustained_shift_labels(before,high,high,ratio=1.35)
    assert ups[0]  # share 20% vs baseline ~10%
    one,_=sustained_shift_labels(before,high,low,ratio=1.35)
    assert not one[0]


def test_single_event_cannot_be_automatic_new_regime():
    before=np.array([0,20,20,20,40])
    first=np.array([1,9,8,9,8])
    second=np.array([1,8,9,9,8])
    rise,_=sustained_shift_labels(before,first,second)
    assert not rise[0]


def test_future_event_injection_cannot_change_past_features():
    end=pd.Timestamp("2024-07-01")
    dates=pd.to_datetime(["2024-01-01","2024-04-01","2024-06-01","2024-06-14"])
    frame=pd.DataFrame({"event_time":dates})
    assign=np.array([0,1,0,1])
    W=np.zeros((K,K),dtype=float)
    W[0,1]=1
    W[1,0]=1
    old=features_asof(frame,assign,end,W)
    future=pd.concat([frame,pd.DataFrame({
        "event_time":pd.to_datetime(["2024-07-01","2024-07-15"])})],
        ignore_index=True)
    extra_assign=np.r_[assign,[0,0]]
    now=features_asof(future,extra_assign,end,W)
    for a,b in zip(old,now):
        np.testing.assert_array_equal(a,b)


def test_ranker_refuses_2025_fit_or_insufficient_training_positives():
    q={"date":"2025-01-01","y":np.array([1]*K),"X_base":np.zeros((K,3)),
       "X_graph":np.zeros((K,5))}
    with pytest.raises(ValueError,match="2024"):
        train_models([q])
    q["date"]="2024-07-01"
    q["y"]=np.zeros(K,dtype=int)
    with pytest.raises(ValueError,match="Insufficient"):
        train_models([q])


def test_rank_metrics_handle_all_zero_month_without_fake_ap():
    scores=np.arange(K,dtype=float)
    y=np.zeros(K,dtype=int)
    report=metrics_for_rank(scores,y)
    assert report["ap"] is None
    assert report["ndcg_at20"] is None
    assert report["false_alert_fraction_top"]==1.


def test_training_labels_end_before_retrospective_year():
    dates=cutoffs_for_provisional_test()
    assert all((d+pd.Timedelta(days=60)).year==2024
               for d in dates["2024_development"])
    assert all(d.year==2025 for d in dates["2025_retrospective"])
    assert all(d.year==2026 for d in dates["2026B1_sensitivity"])
