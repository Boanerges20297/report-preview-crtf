"""CRTF R6.8: strict online compositional-filter invariants."""
import numpy as np
import pytest
from scipy.special import logsumexp
from src.crtf.logistic_normal_filter import (
    DynamicPolicy,dm_logpmf,systematic_resample,
    OnlineCompositionModels,prequential_log_scores,
    rolling_dynamic_evidence,alarm_episodes)


def test_dirichlet_multinomial_is_normalized_and_vectorized():
    p=np.array([.2,.3,.5])
    coeffs=[]
    for a in range(5):
        for b in range(5-a):
            c=4-a-b
            coeffs.append(float(dm_logpmf(np.array([a,b,c]),p,75.)))
    assert np.exp(logsumexp(coeffs))==pytest.approx(1.,abs=1e-12)
    matrix=np.tile(p,(17,1))
    np.testing.assert_allclose(
        dm_logpmf(np.array([1,2,1]),matrix,75.),
        dm_logpmf(np.array([1,2,1]),p,75.))


def test_seeded_particle_filter_reproducible_and_numerically_finite():
    rng=np.random.default_rng(12)
    rates=np.array([.1,.15,.25,.2,.3])
    data=np.array([rng.multinomial(25,rates) for _ in range(24)])
    def go():
        return prequential_log_scores(data,rates,DynamicPolicy(particles=128),seed=40)
    a,b=go(),go()
    assert a["scores"]==b["scores"]
    assert a["particle_resamples"]>=0
    assert 0<a["minimum_ess"]<=128
    assert all(np.isfinite(v["logistic_normal_pf_dm"]) for v in a["scores"])


def test_future_append_cannot_mutate_past_prequential_scores():
    rng=np.random.default_rng(13)
    p=np.array([.15,.25,.2,.4])
    data=np.array([rng.multinomial(35,p) for _ in range(26)])
    original=prequential_log_scores(data,p,DynamicPolicy(particles=128),seed=44)
    future=np.vstack([data,np.tile([1,1,1,32],(10,1))])
    extension=prequential_log_scores(future,p,DynamicPolicy(particles=128),seed=44)
    assert original["scores"]==extension["scores"][:len(data)]


def test_next_bin_contingent_on_prior_observations_only():
    p=np.array([.4,.3,.3])
    first=np.array([8,10,12])
    second=np.array([10,8,12])
    left=OnlineCompositionModels(p,DynamicPolicy(particles=128),seed=5)
    right=OnlineCompositionModels(p,DynamicPolicy(particles=128),seed=5)
    a=left.update(first)
    b=right.update(first)
    assert a==b
    a2=left.update(second)
    b2=right.update(np.array([0,0,30]))
    assert a2["particle_ess_before_resample"]!=b2["particle_ess_before_resample"]
    assert a2["static_dm"]!=b2["static_dm"]


def test_dynamic_evidence_rolling_counts_and_episode_merging():
    f={"scores":[{"logistic_normal_pf_dm":float(i),
                  "static_dm":0.} for i in range(20)]}
    vals=rolling_dynamic_evidence(f,periods=4,warmup=10)
    assert np.count_nonzero(vals[:9])==0
    assert vals[9]>0
    e=alarm_episodes(np.array([0,10,12,0,0,0,13.]),9.,cooldown_bins=3)
    assert len(e)==2
    assert [x["flags"] for x in e]==[2,1]


def test_invalid_counts_rates_and_policy_fail_closed():
    with pytest.raises(ValueError):
        DynamicPolicy(particles=5)
    with pytest.raises(ValueError):
        OnlineCompositionModels([0.,1.])
    with pytest.raises(ValueError):
        dm_logpmf(np.array([-1,2]),np.array([.5,.5]),75.)
    with pytest.raises(ValueError):
        systematic_resample(np.array([.5,.6]),np.random.default_rng(0))


def test_paired_block_bootstrap_uses_same_time_indices_and_is_reproducible():
    from scripts.r68_score_uncertainty import paired_moving_block_ci
    diff=np.linspace(-2.,2.,40)
    counts=np.full(40,28.)
    result=paired_moving_block_ci(diff,counts,block=4,reps=200,seed=802)
    repeated=paired_moving_block_ci(diff,counts,block=4,reps=200,seed=802)
    assert result==repeated
    assert result["mean_logscore_gain_per_city_event"]==pytest.approx(0.,abs=1e-8)
    assert result["circular_block95pct_interval"][0]<=0<=result["circular_block95pct_interval"][1]


def test_adaptive_baseline_updates_only_after_observed_bin():
    rates=np.array([.5,.3,.2])
    seq1=OnlineCompositionModels(rates,DynamicPolicy(particles=64),seed=8)
    seq2=OnlineCompositionModels(rates,DynamicPolicy(particles=64),seed=8)
    first1=seq1.update(np.array([20,0,0]))
    first2=seq2.update(np.array([0,20,0]))
    assert first1["discounted_dm"]!=first2["discounted_dm"]
    assert seq1.discounted_counts[0]==20
    assert seq2.discounted_counts[1]==20
    # Second bin forecast MUST be informed by different preceding events.
    second=np.array([8,8,4])
    a=seq1.update(second)
    b=seq2.update(second)
    assert a["discounted_dm"]!=b["discounted_dm"]
