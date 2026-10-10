"""R6.4 BOCPD invariants: posterior, causal updates and repeated alarms."""
import numpy as np
import pytest
from scipy.special import gammaln
from src.crtf.bocpd import (
    BOCPDFilter,BetaBinomialFilter,BOCPDPolicy,_log_predictive,_log_beta_binomial,
    evaluate_online_counts,unique_alarm_episodes)


def test_gamma_poisson_predictive_normalizes_for_finite_support():
    a=2.;b=8.;exposure=9.
    probs=np.exp([_log_predictive(y,exposure,a,b) for y in range(0,120)])
    assert float(probs.sum())==pytest.approx(1.,abs=1e-12)
    assert probs.min()>=0


def test_filter_online_posteriors_normalized_and_deterministic():
    seq=[(1,30),(0,20),(2,35),(1,28),(4,30),(1,29),(0,31)]
    def run():
        m=BOCPDFilter()
        traces=[]
        for y,n in seq:
            state=m.update(y,n)
            assert m.probs.sum()==pytest.approx(1.,abs=1e-13)
            assert np.isfinite(m.alpha).all()
            traces.append(state["recent_break_probability"])
        return traces
    assert run()==run()


def test_changing_future_points_cannot_mutate_past_online_states():
    before=[(1,28),(1,30),(0,27),(1,24),(1,29),(0,30),(1,32)]
    def history(trail):
        tracker=BOCPDFilter()
        return [tracker.update(y,n)["recent_break_probability"] for y,n in trail]
    original=history(before)
    extended=history(before+[(21,30),(17,30)])
    np.testing.assert_array_equal(original,extended[:len(original)])


def test_recent_posterior_can_exceed_hazard_only_after_surprising_observations():
    p=BOCPDPolicy(hazard=.02)
    f=BOCPDFilter(p)
    prev=[]
    for _ in range(20):
        prev.append(f.update(1,30)["recent_break_probability"])
    surprising=f.update(15,30)["recent_break_probability"]
    assert surprising>prev[-1]


def test_no_future_counts_positive_when_no_city_observations():
    tracker=BOCPDFilter()
    missing=tracker.update(0,0)
    assert missing["missing_city_observations"]
    assert missing["recent_break_probability"]==0
    with pytest.raises(ValueError):
        tracker.update(1,0)


def test_region_diagnostics_abstain_on_flat_neighborhood_shares():
    matrix=np.tile(np.array([5,4,3,5,3,4,3]),(18,1))
    output=evaluate_online_counts(matrix.astype(int),threshold=.99)
    assert not output["events"]


def test_alarm_episode_cooldown_not_count_as_independent_transitions():
    events=[
        {"bin_index":9,"territory_index":0,"direction":"up","recent_break_probability":.93},
        {"bin_index":10,"territory_index":0,"direction":"up","recent_break_probability":.96},
        {"bin_index":17,"territory_index":0,"direction":"up","recent_break_probability":.92},
        {"bin_index":11,"territory_index":0,"direction":"down","recent_break_probability":.95},
    ]
    episodes=unique_alarm_episodes(events,cooldown_bins=3)
    assert len(episodes)==3
    up=[x for x in episodes if x["direction"]=="up"]
    assert sorted(x["flags"] for x in up)==[1,2]


def test_bad_inputs_fail_closed():
    with pytest.raises(ValueError):
        BOCPDFilter().update(2,1)
    with pytest.raises(ValueError):
        BOCPDPolicy(prior_alpha=-1)
    with pytest.raises(ValueError):
        evaluate_online_counts(np.zeros((8,4),dtype=int),threshold=.2)


def test_conditional_beta_binomial_predictive_normalizes():
    vals=np.exp([_log_beta_binomial(y,18,.5,17.5) for y in range(19)])
    assert vals.sum()==pytest.approx(1.,abs=1e-12)


def test_conditional_online_does_not_see_future_and_is_normalized():
    seq=[(1,30),(0,27),(2,32),(1,25),(3,28),(0,23),(2,29)]
    def run(tail):
        m=BetaBinomialFilter()
        trace=[]
        for y,n in seq+tail:
            state=m.update(y,n)
            trace.append(state["recent_break_probability"])
            assert m.probs.sum()==pytest.approx(1.,abs=1e-12)
        return trace
    original=run([])
    extended=run([(12,30),(13,31)])
    np.testing.assert_allclose(original,extended[:len(original)])


def test_conditional_model_supports_same_no_change_abstention():
    matrix=np.tile(np.array([5,4,3,5,3,4,3]),(18,1))
    x=evaluate_online_counts(matrix.astype(int),threshold=.99,family="beta_binomial")
    assert not x["events"]
    with pytest.raises(ValueError,match="families"):
        evaluate_online_counts(matrix.astype(int),threshold=.9,family="unknown")
