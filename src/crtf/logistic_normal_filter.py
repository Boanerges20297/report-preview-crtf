"""CRTF R6.8: online logistic-normal dynamic compositional count model.

This is a BASELINE bootstrap particle filter, not Saxena et al. Fenrir,
not full Bayesian hyperparameter inference, and not a fitted B-DARMA.

Data: K-category counts Y_t conditional on observed city total N_t.
Latent share logits: z_t = rho * z_(t-1) + epsilon_t, gaussian
innovation sd = stationary_sd * sqrt(1-rho^2).
Shares: softmax(log(2023 share) + z_t)
Emission: Dirichlet-multinomial with phi=75 (working, 2023-based).

One-step forecast is computed BEFORE assimilating Y_t, retaining
strict as-of online prequential evaluations. No historical geodata
is emitted, scores are not crime probabilities or risk maps.

Numerically stable systematic resampling, explicit diagnostics and
functional seeded reproducibility.
"""
from __future__ import annotations

from dataclasses import dataclass
import numpy as np
from scipy.special import gammaln,logsumexp,softmax


@dataclass(frozen=True)
class DynamicPolicy:
    rho: float=.90
    stationary_sd: float=.50
    concentration: float=75.
    particles: int=256
    resample_ess_fraction: float=.50
    forgetting: float=.80
    prior_strength: float=35.

    def __post_init__(self):
        if not 0<=self.rho<1 or self.stationary_sd<=0:
            raise ValueError("Invalid stationary AR1 dynamics")
        if self.concentration<=0 or self.particles<32:
            raise ValueError("Invalid predictive dispersion or particle count")
        if not 0<self.resample_ess_fraction<=1:
            raise ValueError("Invalid particle resampling policy")
        if not 0<self.forgetting<1 or self.prior_strength<=0:
            raise ValueError("Invalid adaptive-count baseline")


def _valid_shares(shares):
    shares=np.asarray(shares,dtype=float)
    if (shares.ndim!=1 or len(shares)<2 or not np.isfinite(shares).all()
        or (shares<=0).any() or not np.isclose(shares.sum(),1.)):
        raise ValueError("Anchor probabilities must be valid simplex")
    return shares


def dm_logpmf(counts,probabilities,phi):
    """Conditional Dirichlet-multinomial log PMF; vectorized over particles.

    Counts K, probabilities K or B×K, same city total in all predictions.
    """
    y=np.asarray(counts)
    p=np.asarray(probabilities,dtype=float)
    if y.ndim!=1 or not np.issubdtype(y.dtype,np.integer) or (y<0).any():
        raise ValueError("Nonnegative integer category count vector needed")
    if (p.ndim not in (1,2) or p.shape[-1]!=len(y) or
        (p<=0).any() or not np.isfinite(p).all() or
        not np.allclose(p.sum(axis=-1),1.,rtol=1e-9,atol=1e-9)
        or phi<=0):
        raise ValueError("Invalid DM probability matrix or phi")
    total=int(y.sum())
    common=float(gammaln(total+1)-gammaln(y+1).sum()+
                 gammaln(phi)-gammaln(phi+total))
    return common + (gammaln(phi*p+y)-gammaln(phi*p)).sum(axis=-1)


def systematic_resample(weights,rng):
    w=np.asarray(weights,dtype=float)
    if (w.ndim!=1 or not np.isfinite(w).all() or
        (w<0).any() or not np.isclose(w.sum(),1.)):
        raise ValueError("Invalid particle weights")
    cdf=np.cumsum(w)
    positions=(rng.random()+np.arange(len(w)))/len(w)
    return np.searchsorted(cdf,positions,side="left")


class OnlineCompositionModels:
    """Paired baseline and dynamic forecasts at the same observed cutoff.

    The generative model assumes conditional overdispersion phi and a
    stationary logistic-normal latent AR(1); all parameters frozen.
    """
    def __init__(self,anchor_rates,policy=DynamicPolicy(),*,seed=42):
        self.anchor=_valid_shares(anchor_rates)
        self.p=policy
        self.rng=np.random.default_rng(seed)
        self.z=self.rng.normal(0,policy.stationary_sd,
                               size=(policy.particles,len(self.anchor)))
        self.weights=np.full(policy.particles,1/policy.particles)
        self.discounted_counts=np.zeros(len(self.anchor),dtype=float)
        self.total_events=0
        self.steps=0
        self.logbase=np.log(self.anchor)
        self.min_ess=float(policy.particles)
        self.n_resamples=0

    def update(self,counts):
        """Return PRE-UPDATE one-step log score for all three models."""
        y=np.asarray(counts)
        if (y.shape!=self.anchor.shape or
            not np.issubdtype(y.dtype,np.integer) or (y<0).any()):
            raise ValueError("Expected nonnegative integer K-vector")
        p=self.p
        # Evolve prior state BEFORE seeing this bin, including bin one.
        self.z=p.rho*self.z+(
            p.stationary_sd*np.sqrt(1-p.rho**2)*
            self.rng.normal(size=self.z.shape))
        probs=softmax(self.logbase[None,:]+self.z,axis=1)
        loglike=dm_logpmf(y,probs,p.concentration)
        lw=np.log(np.maximum(self.weights,1e-300))+loglike
        dynamic=float(logsumexp(lw))
        fixed=float(dm_logpmf(y,self.anchor,p.concentration))
        adaptable=(self.discounted_counts+p.prior_strength*self.anchor)
        adaptable/=adaptable.sum()
        adapted=float(dm_logpmf(y,adaptable,p.concentration))
        # The current observation can only affect FUTURE predictions.
        self.weights=np.exp(lw-dynamic)
        ess=float(1/np.sum(self.weights**2))
        self.min_ess=min(self.min_ess,ess)
        if ess<p.resample_ess_fraction*p.particles:
            ids=systematic_resample(self.weights,self.rng)
            self.z=self.z[ids]
            self.weights.fill(1/p.particles)
            self.n_resamples+=1
        self.discounted_counts=p.forgetting*self.discounted_counts+y
        self.total_events+=int(y.sum())
        self.steps+=1
        return {
            "static_dm":fixed,
            "discounted_dm":adapted,
            "logistic_normal_pf_dm":dynamic,
            "particle_ess_before_resample":ess,
            "n_city_events":int(y.sum()),
        }


def prequential_log_scores(series,anchor_rates,policy=DynamicPolicy(),*,seed=42):
    data=np.asarray(series)
    base=_valid_shares(anchor_rates)
    if (data.ndim!=2 or data.shape[1]!=len(base) or
        not np.issubdtype(data.dtype,np.integer) or (data<0).any()):
        raise ValueError("Series must be T×K nonnegative integer counts")
    monitor=OnlineCompositionModels(base,policy,seed=seed)
    rows=[monitor.update(row) for row in data]
    return {
        "scores":rows,
        "bins":len(data),
        "total_city_events":monitor.total_events,
        "particle_resamples":monitor.n_resamples,
        "minimum_ess":round(monitor.min_ess,5),
        "forecast_horizon":"the next FULL 14-day bin conditional on its city total",
        "no_future_information_used":True,
    }


def rolling_dynamic_evidence(forecasts,*,periods=4,warmup=12):
    """Best multi-bin dynamic-vs-fixed relative log score, not a probability.

    Dynamic improvement is an EVIDENCE proxy for time-varying
    composition, not a certified abrupt change-point or causation.
    """
    if periods<2 or warmup<1:
        raise ValueError("Valid monitoring windows required")
    rows=forecasts["scores"]
    delta=np.array([x["logistic_normal_pf_dm"]-x["static_dm"] for x in rows])
    score=np.zeros(len(delta),dtype=float)
    for end in range(max(warmup,periods),len(delta)+1):
        score[end-1]=max(0.,float(delta[end-periods:end].sum()))
    return score


def alarm_episodes(scores,threshold,*,cooldown_bins=3):
    value=np.asarray(scores,dtype=float)
    if value.ndim!=1 or not np.isfinite(value).all() or threshold<=0:
        raise ValueError("Expected finite 1-D scores and positive threshold")
    inds=np.flatnonzero(value>=threshold)
    episodes=[]
    for index in inds:
        k=int(index)
        if episodes and k-episodes[-1]["last_bin_index"]<=cooldown_bins:
            episodes[-1]["last_bin_index"]=k
            episodes[-1]["flags"]+=1
            episodes[-1]["max_evidence"]=max(episodes[-1]["max_evidence"],float(value[k]))
        else:
            episodes.append({"first_bin_index":k,
                             "last_bin_index":k,
                             "flags":1,
                             "max_evidence":float(value[k])})
    return episodes
