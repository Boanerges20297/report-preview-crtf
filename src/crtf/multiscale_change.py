"""R6.5: sequential multi-scale local-share screens with hierarchical shrinkage.

Observational territorial share scan. Do NOT label as a fitted
hierarchical negative-binomial change-point model: this is a
moment-adjusted beta/binomial score with empirical-Bayes prior and
explicit per-bin Dirichlet-multinomial overdispersion approximation.

All time windows are complete, past only, 14-day atomic bins.
Four scores (14/28/56/84 days) are correlated; the MAXIMUM is
calibrated across regions, scales and repeated looks by full-trajectory
simulation, never p-value multiplication or simple unadjusted BH.
"""
from __future__ import annotations

from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class MultiscalePolicy:
    scales_bins: tuple[int,...]=(1,2,4,6)
    baseline_bins: int=12
    prior_strength: float=20.
    overdispersion_concentration: float=35.
    min_previous_events: int=4
    min_recent_events_up: int=2
    minimum_effect_ratio: float=1.35
    minimum_city_older: int=60
    minimum_city_recent: int=10
    episode_cooldown_bins: int=3

    def __post_init__(self):
        if not self.scales_bins or any(x<1 for x in self.scales_bins):
            raise ValueError("Non-empty positive multiscale horizon required")
        if tuple(sorted(set(self.scales_bins)))!=self.scales_bins:
            raise ValueError("Scales must be strictly increasing")
        if self.baseline_bins<3 or self.prior_strength<0:
            raise ValueError("Invalid previous-period evidence")
        if self.overdispersion_concentration<=0:
            raise ValueError("Dispersion must be positive")
        if self.minimum_effect_ratio<=1 or self.min_previous_events<0:
            raise ValueError("Require nontrivial effect and valid support")


def scoring_windows(counts, anchor_rates, policy=MultiscalePolicy()):
    """Return (T,K) maximum signed standardized share deviations.

    At t only includes complete bins 0..t (inclusive);
    baseline for each scale ends before that recent window begins.
    No future row enters the score at any earlier t.
    """
    data=np.asarray(counts)
    rates=np.asarray(anchor_rates,dtype=float)
    if (data.ndim!=2 or data.shape[1]<2 or
        not np.issubdtype(data.dtype,np.integer) or (data<0).any()):
        raise ValueError("Input must be nonnegative integral counts [T,K]")
    T,K=data.shape
    if (rates.shape!=(K,) or not np.isfinite(rates).all() or
        (rates<=0).any() or not np.isclose(rates.sum(),1.)):
        raise ValueError("2023 anchor rates must be strictly positive and normalized")
    ctot=data.sum(axis=1)
    pfx=np.concatenate([np.zeros((1,K),dtype=int),data.cumsum(axis=0)],axis=0)
    cfx=np.r_[0,ctot.cumsum()]
    results=np.zeros((T,K),dtype=float)
    directions=np.zeros((T,K),dtype=np.int8)
    best_scale=np.zeros((T,K),dtype=int)
    min_bins=policy.baseline_bins+max(policy.scales_bins)
    # t end is exclusive; emitted evidence after complete t-th window.
    for end in range(min_bins,T+1):
        leader=np.zeros(K,dtype=float)
        chosen=np.zeros(K,dtype=np.int8)
        scale_winner=np.zeros(K,dtype=int)
        for w in policy.scales_bins:
            recent_start=end-w
            older_start=recent_start-policy.baseline_bins
            old=pfx[recent_start]-pfx[older_start]
            n_old=int(cfx[recent_start]-cfx[older_start])
            new=pfx[end]-pfx[recent_start]
            n_new=int(cfx[end]-cfx[recent_start])
            if n_old<policy.minimum_city_older or n_new<policy.minimum_city_recent:
                continue
            strength=policy.prior_strength
            baseline=(old+strength*rates)/(n_old+strength)
            # Variance of independent 14d-bin Dirichlet-multinomial
            # observation shocks conditional on a stable share.
            nvec=ctot[recent_start:end].astype(float)
            intra=float(np.sum(nvec*(nvec-1))/(policy.overdispersion_concentration+1))
            obs_var=baseline*(1-baseline)*(n_new+intra)
            # Predictive uncertainty from finite historical evidence,
            # conservatively approximate posterior uncertainty of share.
            hist_var=n_new**2*baseline*(1-baseline)/(n_old+strength+1)
            var=np.maximum(obs_var+hist_var,1e-9)
            ratio=(new+.5)/(n_new+K*.5) / np.maximum(
                (old+strength*rates+.5)/(n_old+strength+K*.5),1e-12)
            eligible=old>=policy.min_previous_events
            upward=eligible&(new>=policy.min_recent_events_up)&(ratio>=policy.minimum_effect_ratio)
            downward=eligible&(ratio<=1/policy.minimum_effect_ratio)
            signed=(new-n_new*baseline)/np.sqrt(var)
            signed=np.where((signed>0)&upward | (signed<0)&downward,
                            signed,0.)
            better=np.abs(signed)>np.abs(leader)
            leader=np.where(better,signed,leader)
            chosen=np.where(better,np.sign(signed).astype(np.int8),chosen)
            scale_winner=np.where(better,w,scale_winner)
        results[end-1]=leader
        directions[end-1]=chosen
        best_scale[end-1]=scale_winner
    return {"signed_scores":results,"directions":directions,
            "best_scale_bins":best_scale,"city_totals":ctot}


def extract_alarms(scan,*,threshold,cooldown_bins=3):
    """Globally-calibrated absolute score threshold; no repeated-look pvals."""
    if threshold<=0 or not np.isfinite(threshold) or cooldown_bins<1:
        raise ValueError("Invalid calibrated threshold or cooldown")
    score=np.asarray(scan["signed_scores"])
    direction=np.asarray(scan["directions"])
    if score.shape!=direction.shape:
        raise ValueError("Scores and direction dimension mismatch")
    matches=np.argwhere((np.abs(score)>=threshold)&(direction!=0))
    events=[]
    for t,k in matches:
        events.append({
            "bin_index":int(t),
            "territory_index":int(k),
            "direction":"up" if direction[t,k]>0 else "down",
            "signed_evidence_score":round(float(score[t,k]),5),
            "scale_days":int(scan["best_scale_bins"][t,k])*14,
        })
    # Native episode grouping avoids mislabeling a standardized
    # evidence statistic as a posterior "probability" anywhere.
    groups={}
    for item in sorted(events,key=lambda e:(e["territory_index"],
                                              e["direction"],e["bin_index"])):
        key=(item["territory_index"],item["direction"])
        prior=groups.setdefault(key,[])
        t=item["bin_index"]
        magnitude=abs(item["signed_evidence_score"])
        if prior and t-prior[-1]["last_bin_index"]<=cooldown_bins:
            prior[-1]["last_bin_index"]=t
            prior[-1]["flags"]+=1
            prior[-1]["maximum_absolute_score"]=max(
                prior[-1]["maximum_absolute_score"],magnitude)
        else:
            prior.append({
                "territory_index":key[0],
                "direction":key[1],
                "first_bin_index":t,
                "last_bin_index":t,
                "flags":1,
                "maximum_absolute_score":magnitude,
            })
    episodes=[row for group in groups.values() for row in group]
    return {"events":events,"episodes":episodes}
