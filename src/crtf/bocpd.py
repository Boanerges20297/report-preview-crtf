"""R6.4 research-only BOCPD Gamma-Poisson with city-CVLI exposure.

Each territory: y_t ~ Poisson(lambda_segment * city_cvli_t), independently
across disjoint fortnight bins as a working approximation. Gamma(shape,rate)
prior on lambda gives a negative-binomial one-step prediction. A constant
hazard prior permits online change-point posterior over run lengths.
Reset transition uses the NEW segment prior predictive, not previous-run
predictive; all operations use data observed at or before the current bin.

IMPORTANT: city total includes the territory count, so Poisson+offset is
an approximation to a conditional multinomial/binomial model. No causal
faction information; no calibrated operational risk.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
import numpy as np
from scipy.special import gammaln,logsumexp


@dataclass(frozen=True)
class BOCPDPolicy:
    window_days: int = 14
    hazard: float = 1. / 26.   # expected 26 fortnight windows per segment
    prior_alpha: float = .5
    prior_beta: float = 17.5   # prior territory share ~ 1/35
    recent_run_bins: int = 2
    warmup_bins: int = 8
    support_recent: int = 3
    support_previous: int = 4
    meaningful_ratio: float = 1.5
    max_run_bins: int = 104

    def __post_init__(self):
        if not (0<self.hazard<.5 and self.prior_alpha>0 and self.prior_beta>0):
            raise ValueError("Invalid Gamma-Poisson prior/hazard")
        if not (self.window_days>=7 and self.recent_run_bins>=1 and self.warmup_bins>=4):
            raise ValueError("Invalid windows")
        if (self.support_recent<1 or self.support_previous<1
            or self.meaningful_ratio<=1 or self.max_run_bins<self.warmup_bins):
            raise ValueError("Invalid statistical support or effect size")


def _log_predictive(y: int, exposure: float, alpha, beta):
    if y<0 or exposure<0 or not np.isfinite(exposure):
        raise ValueError("Counts/exposure must be nonnegative")
    a=np.asarray(alpha,dtype=float)
    b=np.asarray(beta,dtype=float)
    if (a<=0).any() or (b<=0).any():
        raise ValueError("Gamma parameters must be positive")
    if exposure==0:
        if y!=0:
            raise ValueError("Positive count with zero exposure")
        return np.zeros_like(a)
    return (gammaln(a+y)-gammaln(a)-gammaln(y+1)+
            a*(np.log(b)-np.log(b+exposure))+
            y*(np.log(exposure)-np.log(b+exposure)))


class BOCPDFilter:
    """Online exact run-length recursion until max length, then tail pruning.

    No retrospective full-series fit. Every update depends only on preceding
    filter state and the new observed pair (territory count, city count).
    """
    def __init__(self, policy: BOCPDPolicy=BOCPDPolicy()):
        self.policy=policy
        self.probs=np.array([1.],dtype=float)
        self.alpha=np.array([policy.prior_alpha],dtype=float)
        self.beta=np.array([policy.prior_beta],dtype=float)
        self.steps=0

    def update(self, count: int, city_exposure: int):
        y=int(count);n=int(city_exposure)
        if (y!=count or n!=city_exposure or y<0 or n<0 or y>n):
            raise ValueError("Observed territory count cannot exceed city total")
        # Lack of municipal surveillance data: do not infer a change.
        if n==0:
            self.steps+=1
            return dict(recent_break_probability=0.,map_run_bins=None,
                        missing_city_observations=True)
        p=self.policy
        oldpred=_log_predictive(y,n,self.alpha,self.beta)
        newpred=float(_log_predictive(y,n,p.prior_alpha,p.prior_beta))
        log_prev=np.log(np.maximum(self.probs,1e-300))
        log_growth=log_prev+math.log1p(-p.hazard)+oldpred
        log_change=logsumexp(log_prev)+math.log(p.hazard)+newpred
        log_new=np.r_[log_change,log_growth]
        if len(log_new)>p.max_run_bins+1:
            # Truncation redistributes only the last (oldest) tail
            # probability, which needs separate calibration against exact.
            log_new=log_new[:p.max_run_bins+1]
        log_new=log_new-logsumexp(log_new)
        self.probs=np.exp(log_new)
        self.alpha=np.r_[p.prior_alpha+y,self.alpha+y][:len(log_new)]
        self.beta=np.r_[p.prior_beta+n,self.beta+n][:len(log_new)]
        self.steps+=1
        return {
            "recent_break_probability":float(self.probs[:p.recent_run_bins+1].sum()),
            "map_run_bins":int(np.argmax(self.probs)),
            "missing_city_observations":False,
        }


def _log_beta_binomial(y, n, alpha, beta):
    """Exact conditional predictive for y local among n city events."""
    if y<0 or n<0 or y>n:
        raise ValueError("Counts inconsistent with municipal total")
    a=np.asarray(alpha,dtype=float)
    b=np.asarray(beta,dtype=float)
    if (a<=0).any() or (b<=0).any():
        raise ValueError("Invalid Beta prior")
    return (gammaln(n+1)-gammaln(y+1)-gammaln(n-y+1)
            +gammaln(y+a)+gammaln(n-y+b)-gammaln(n+a+b)
            +gammaln(a+b)-gammaln(a)-gammaln(b))


class BetaBinomialFilter:
    """Online BOCPD with conditional local-share Beta-Binomial likelihood.

    This model respects 0 <= territorial events <= city CVLI totals,
    unlike a Poisson rate with city events used as an offset.
    """
    def __init__(self,policy: BOCPDPolicy=BOCPDPolicy()):
        self.policy=policy
        self.probs=np.array([1.],dtype=float)
        self.alpha=np.array([policy.prior_alpha],dtype=float)
        self.beta=np.array([policy.prior_beta],dtype=float)
        self.steps=0

    def update(self,count: int,city_exposure: int):
        y=int(count);n=int(city_exposure)
        if y!=count or n!=city_exposure or y<0 or n<0 or y>n:
            raise ValueError("Invalid territorial share count")
        if n==0:
            self.steps+=1
            return dict(recent_break_probability=0.,map_run_bins=None,
                        missing_city_observations=True)
        p=self.policy
        log_old=np.log(np.maximum(self.probs,1e-300))
        predictive=_log_beta_binomial(y,n,self.alpha,self.beta)
        fresh=float(_log_beta_binomial(y,n,p.prior_alpha,p.prior_beta))
        log_growth=log_old+math.log1p(-p.hazard)+predictive
        log_reset=logsumexp(log_old)+math.log(p.hazard)+fresh
        log_next=np.r_[log_reset,log_growth][:p.max_run_bins+1]
        log_next-=logsumexp(log_next)
        self.probs=np.exp(log_next)
        self.alpha=np.r_[p.prior_alpha+y,self.alpha+y][:len(log_next)]
        self.beta=np.r_[p.prior_beta+n-y,self.beta+n-y][:len(log_next)]
        self.steps+=1
        return {
            "recent_break_probability":float(self.probs[:p.recent_run_bins+1].sum()),
            "map_run_bins":int(np.argmax(self.probs)),
            "missing_city_observations":False,
        }


def evaluate_online_counts(counts, *,
                           threshold: float,
                           policy: BOCPDPolicy=BOCPDPolicy(),
                           family: str="poisson"):
    """Read one complete observed bin at a time; no future peek."""
    matrix=np.asarray(counts)
    if (matrix.ndim!=2 or matrix.shape[1]<2 or
        not np.issubdtype(matrix.dtype,np.integer) or (matrix<0).any()):
        raise ValueError("Expected [T,K] nonnegative integer CVLI counts")
    if matrix.shape[0]<policy.warmup_bins+4:
        raise ValueError("Not enough bins to evaluate")
    if not 0<threshold<=1:
        raise ValueError("Invalid alarm threshold")
    T,K=matrix.shape
    city=matrix.sum(axis=1)
    if family not in ("poisson","beta_binomial"):
        raise ValueError("Only supported statistical families allowed")
    cls=BOCPDFilter if family=="poisson" else BetaBinomialFilter
    filters=[cls(policy) for _ in range(K)]
    probabilities=np.zeros((T,K),dtype=float)
    out=[]
    for t in range(T):
        for k in range(K):
            probabilities[t,k]=filters[k].update(int(matrix[t,k]),int(city[t]))[
                "recent_break_probability"]
        if t<policy.warmup_bins or city[t]==0:
            continue
        # Compare recent two observed bins to six earlier complete bins.
        old0=max(0,t-7);old1=t-1
        before_y=matrix[old0:old1].sum(axis=0)
        before_n=int(city[old0:old1].sum())
        recent_y=matrix[t-1:t+1].sum(axis=0)
        recent_n=int(city[t-1:t+1].sum())
        if before_n<40 or recent_n<15:
            continue
        share_before=(before_y+.5)/(before_n+K*.5)
        share_recent=(recent_y+.5)/(recent_n+K*.5)
        ratios=share_recent/share_before
        support=(before_y>=policy.support_previous)&(recent_y>=policy.support_recent)
        direction_up=support&(ratios>=policy.meaningful_ratio)
        direction_down=support&(ratios<=1/policy.meaningful_ratio)
        for k in range(K):
            if probabilities[t,k]>=threshold and (direction_up[k] or direction_down[k]):
                out.append({
                    "bin_index":t,
                    "territory_index":k,
                    "direction":"up" if direction_up[k] else "down",
                    "recent_break_probability":round(float(probabilities[t,k]),6),
                    "relative_share_ratio":round(float(ratios[k]),4),
                    "previous_cvli":int(before_y[k]),
                    "recent_cvli":int(recent_y[k]),
                })
    return {
        "events":out,
        "probabilities":probabilities,   # caller MUST NOT publish per-territory scores
        "total_bins":T,"territories":K,
        "city_counts":city,
    }


def unique_alarm_episodes(events,*,cooldown_bins=3):
    """Consecutive/mid-range same-direction alarms count once per episode."""
    if cooldown_bins<1:
        raise ValueError("cooldown must be >=1")
    groups={}
    for row in sorted(events,key=lambda r:(r["territory_index"],r["direction"],r["bin_index"])):
        key=(row["territory_index"],row["direction"])
        episodes=groups.setdefault(key,[])
        idx=int(row["bin_index"])
        if episodes and idx-episodes[-1]["last_bin_index"]<=cooldown_bins:
            episodes[-1]["last_bin_index"]=idx
            episodes[-1]["flags"]+=1
            episodes[-1]["max_recent_probability"]=max(
                episodes[-1]["max_recent_probability"],row["recent_break_probability"])
        else:
            episodes.append({
                "territory_index":key[0],"direction":key[1],
                "first_bin_index":idx,"last_bin_index":idx,"flags":1,
                "max_recent_probability":row["recent_break_probability"],
            })
    return [x for g in groups.values() for x in g]
