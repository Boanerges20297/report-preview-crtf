"""R6.1 four-arm invariants and causal time fences."""
import numpy as np
import pandas as pd
import pytest
from shapely.geometry import box

from scripts.r61_quatro_bracos_ranking import (
    strictly_past_events,official_30d_counts,
    future_target_for_audit,prepare_bairro_features,
    nearest_quadrimester_start,score_rank,ranker_fit,summary)


def tiny_events():
    return pd.DataFrame({
        "event_time":pd.to_datetime([
            "2024-02-01","2024-03-01","2024-03-25",
            "2024-04-02","2024-04-03","2024-06-01"]),
        "official_bairro":["A","B","A","B","B","C"],
        "lon":[-38.5]*6,"lat":[-3.7]*6})


def three_bairros():
    return [
        (1,"A",box(-38.51,-3.71,-38.5,-3.70)),
        (2,"B",box(-38.5,-3.71,-38.49,-3.70)),
        (3,"C",box(-38.49,-3.71,-38.48,-3.70))]


def test_past_features_cannot_see_future_observations():
    events=tiny_events()
    cutoff=pd.Timestamp("2024-04-01")
    past=strictly_past_events(events,cutoff)
    assert len(past)==3
    old,_=prepare_bairro_features(past,three_bairros(),cutoff)
    future=events.copy()
    future.loc[len(future)]=[pd.Timestamp("2024-04-15"),"A",-38.5,-3.7]
    filtered=strictly_past_events(future,cutoff)
    new,_=prepare_bairro_features(filtered,three_bairros(),cutoff)
    np.testing.assert_array_equal(old,new)
    with pytest.raises(ValueError,match="Leakage"):
        prepare_bairro_features(events,three_bairros(),cutoff)


def test_future_30day_heating_is_external_fixed_bairro_count_difference():
    future,relevance=future_target_for_audit(
        tiny_events(),["A","B","C"],pd.Timestamp("2024-04-01"))
    np.testing.assert_array_equal(future,[0,2,0])
    np.testing.assert_array_equal(relevance,[0,2,0])


def test_quadrimester_geometry_freezes_in_four_month_blocks():
    assert nearest_quadrimester_start("2024-04-01")==pd.Timestamp("2024-01-01")
    assert nearest_quadrimester_start("2024-05-01")==pd.Timestamp("2024-05-01")
    assert nearest_quadrimester_start("2024-08-01")==pd.Timestamp("2024-05-01")
    assert nearest_quadrimester_start("2025-12-01")==pd.Timestamp("2025-09-01")


def test_rank_captures_heating_not_bogus_probabilities():
    y=np.array([2,1,0,0,0])
    future=np.array([3,1,0,0,0])
    good=score_rank(np.array([5,4,3,2,1]),y,future)
    bad=score_rank(np.array([1,2,3,4,5]),y,future)
    assert good["ndcg_heating_at_20pct"]>bad["ndcg_heating_at_20pct"]
    assert good["future_cvli_in_top"]==3
    assert good["capture_cvli_at_20pct"]==.75
    with pytest.raises(ValueError,match="ranking inputs"):
        score_rank(np.array([1,np.nan,2,3,4]),y,future)


def test_ranker_refuses_future_labeled_training_group():
    q=[{"date":"2025-01-01","X_fixed":np.zeros((10,2)),
        "relevance":np.array([0,1]*5)}]
    with pytest.raises(ValueError,match="ONLY 2024"):
        ranker_fit(q,features="X_fixed")


def test_previous_30d_count_never_includes_decision_day():
    before=strictly_past_events(tiny_events(),"2024-04-01")
    counts=official_30d_counts(before,["A","B","C"],"2024-04-01",days=30)
    assert counts.sum()==1
    assert counts[0]==1


def test_whole_calendar_month_targets_cover_february_without_overlap():
    events=pd.DataFrame({
        "event_time":pd.to_datetime([
            "2026-01-31","2026-02-28","2026-03-01","2026-03-31","2026-04-30"]),
        "official_bairro":["A"]*5})
    starts=pd.date_range("2026-01-01","2026-04-01",freq="MS")
    scores=[int(future_target_for_audit(events,["A"],start)[0].sum())
            for start in starts]
    assert scores==[1,1,2,1]
    assert sum(scores)==len(events)


def test_rate_adjustment_avoids_spurious_february_heating():
    events=pd.DataFrame({
        "event_time":pd.to_datetime(["2026-01-31","2026-02-15"]),
        "official_bairro":["A","A"]})
    future,y=future_target_for_audit(events,["A"],"2026-02-01")
    assert int(future[0])==1
    assert int(y[0])==0  # one event per 28 days vs one event per past 30


def test_monthly_summary_same_four_comparators_and_no_fake_rows():
    one={
      "fixed_simple":{"ndcg_heating_at_20pct":.1,"ap_heating":.2,
                      "capture_cvli_at_20pct":.3,"false_alert_fraction_top":.4},
      "fixed_lambdarank":{"ndcg_heating_at_20pct":.2,"ap_heating":.3,
                          "capture_cvli_at_20pct":.4,"false_alert_fraction_top":.5},
      "ga_simple":{"ndcg_heating_at_20pct":.3,"ap_heating":.4,
                   "capture_cvli_at_20pct":.5,"false_alert_fraction_top":.6},
      "ga_lambdarank":{"ndcg_heating_at_20pct":.4,"ap_heating":.5,
                       "capture_cvli_at_20pct":.6,"false_alert_fraction_top":.7},
    }
    aggregate=summary([{"scores":one}])
    assert len(aggregate)==4
    assert aggregate["ga_lambdarank"]["ndcg_heating_at_20pct"]==.4
