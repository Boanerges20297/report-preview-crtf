"""CRTF R6.2: historical trend and *candidate* structural break detection.

Distinct from forecast ranker: only observations strictly PRIOR to as_of.
Uses fixed geometry, 7 disjoint 30-day windows, tests relative CVLI SHARE
among city events (not an unadjusted absolute-count spike), scans interior
change points with Monte Carlo binomial null and controls multiplicity across
35 territories using Benjamini-Hochberg. Signals are observational, never
causal or forecast probabilities. 2025 already seen: non-confirmatory.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib

import numpy as np
import pandas as pd
from scipy.stats import beta


@dataclass(frozen=True)
class RegimeDetectionPolicy:
    windows: int = 7
    window_days: int = 30
    min_city_events_per_window: int = 12
    bootstrap_replicates: int = 1024
    change_fdr: float = .10
    meaningful_ratio: float = 1.4
    trend_probability: float = .9
    trend_meaningful_ratio: float = 1.25
    min_new_events: int = 4
    min_old_events: int = 4

    def __post_init__(self):
        if self.windows < 6 or self.window_days < 7:
            raise ValueError("At least six independent weekly-or-longer windows")
        if self.bootstrap_replicates < 200:
            raise ValueError("At least 200 null replicates required")
        if not (0 < self.change_fdr <= .2 and .5 < self.trend_probability < 1):
            raise ValueError("Invalid evidence thresholds")
        if self.meaningful_ratio<=1 or self.trend_meaningful_ratio<=1:
            raise ValueError("Require meaningful effect sizes")


def disjoint_territory_bins(events,labels,k,cutoff,policy=RegimeDetectionPolicy()):
    """Absolute time fence and conservation of all included real events."""
    cutoff=pd.Timestamp(cutoff)
    if cutoff.tzinfo is not None:
        raise ValueError("Timezone-aware cutoff not accepted")
    if len(events)!=len(labels):
        raise ValueError("Territory assignment length mismatch")
    timestamp=pd.to_datetime(events["event_time"],errors="raise")
    if timestamp.dt.tz is not None:
        raise ValueError("Mixed timezone event source")
    # Exclusive cutoff, so running exactly at midnight cannot read today.
    start=cutoff-pd.Timedelta(days=policy.windows*policy.window_days)
    visible=timestamp.ge(start)&timestamp.lt(cutoff)
    selected=timestamp.loc[visible]
    label=np.asarray(labels,dtype=int)[visible.to_numpy()]
    if len(selected)==0 or (label<0).any() or (label>=k).any():
        raise ValueError("No usable events / invalid assignments")
    # Exact disjoint half-open bins, inclusive of start, exclusive of cutoff.
    elapsed=(selected-start).dt.total_seconds().to_numpy()
    bin_id=np.floor(elapsed/(policy.window_days*86400)).astype(int)
    if (bin_id<0).any() or (bin_id>=policy.windows).any():
        raise RuntimeError("Temporal fence violated")
    counts=np.zeros((policy.windows,k),dtype=np.int64)
    np.add.at(counts,(bin_id,label),1)
    if int(counts.sum())!=int(visible.sum()):
        raise AssertionError("Lost or duplicated event")
    if (counts.sum(axis=1)<policy.min_city_events_per_window).any():
        raise ValueError("Sparse municipal coverage; abstain")
    return counts


def _ll_success(success, trials):
    """Binomial log-likelihood at MLE, up to combinatorial constants."""
    successes=np.asarray(success,dtype=float)
    totals=np.asarray(trials,dtype=float)
    p=np.divide(successes,totals,out=np.zeros_like(successes),where=totals>0)
    part=np.zeros_like(successes)
    mask=successes>0
    part[mask]+=successes[mask]*np.log(np.maximum(p[mask],1e-15))
    mask=(totals-successes)>0
    part[mask]+=(totals[mask]-successes[mask])*np.log(np.maximum(1-p[mask],1e-15))
    return part


def scan_change_statistic(counts,total):
    """GLR scan, split requires >=2 bins on BOTH sides."""
    y=np.asarray(counts,dtype=float)
    n=np.asarray(total,dtype=float)
    if y.shape!=n.shape or y.ndim!=1 or len(y)<6 or (y<0).any() or (y>n).any():
        raise ValueError("Invalid counts for scan")
    best=-1.
    selected=None
    for split in range(2,len(y)-1):
        old_y=float(y[:split].sum());old_n=float(n[:split].sum())
        new_y=float(y[split:].sum());new_n=float(n[split:].sum())
        combined=float(_ll_success(np.array([old_y+new_y]),np.array([old_n+new_n]))[0])
        separate=float(_ll_success(np.array([old_y]),np.array([old_n]))[0]+
                       _ll_success(np.array([new_y]),np.array([new_n]))[0])
        stat=max(0.,2*(separate-combined))
        if stat>best:
            best=stat
            selected=split
    return float(best),int(selected)


def bootstrap_scan_pvalue(y,n,*,replicates,seed):
    """Parametric null calibrates MAXIMUM scan statistic, not one chosen split."""
    y=np.asarray(y,dtype=int);n=np.asarray(n,dtype=int)
    observed,where=scan_change_statistic(y,n)
    rng=np.random.default_rng(seed)
    p=float(y.sum())/float(n.sum())
    simulations=rng.binomial(n[None,:],p,size=(replicates,len(n)))
    # Vectorized scan over bootstrap replicates; 35 regions x many months
    # otherwise would recompute millions of tiny Python likelihood loops.
    cumulative=simulations.cumsum(axis=1)
    n_cumulative=n.cumsum()
    splits=np.arange(2,len(n)-1)
    before=cumulative[:,splits-1]
    before_n=np.broadcast_to(n_cumulative[splits-1],before.shape)
    after=cumulative[:,-1,None]-before
    after_n=np.broadcast_to(n.sum()-n_cumulative[splits-1],after.shape)
    pool=_ll_success(cumulative[:,-1],np.full(replicates,int(n.sum())))
    tests=2*(_ll_success(before,before_n)+_ll_success(after,after_n)-pool[:,None])
    simulated=np.maximum(0,tests.max(axis=1))
    value=(1+int((simulated>=observed-1e-10).sum()))/(1+replicates)
    return observed,where,float(value)


def benjamini_hochberg(pvalues):
    p=np.asarray(pvalues,dtype=float)
    if p.ndim!=1 or not len(p) or not np.isfinite(p).all() or (p<0).any() or (p>1).any():
        raise ValueError("Invalid p-values")
    order=np.argsort(p,kind="mergesort")
    raw=p[order]*len(p)/np.arange(1,len(p)+1)
    monotone=np.minimum.accumulate(raw[::-1])[::-1]
    q=np.empty(len(p),dtype=float)
    q[order]=np.minimum(1,monotone)
    return q


def _beta_trend_probability(old_y,old_n,new_y,new_n,ratio,*,draws=4096,seed=0):
    """Historical posterior share comparison, NOT a forecast probability."""
    rng=np.random.default_rng(seed)
    first=rng.beta(.5+old_y,.5+old_n-old_y,size=draws)
    last=rng.beta(.5+new_y,.5+new_n-new_y,size=draws)
    return float(np.mean(last>ratio*first)),float(np.mean(first>ratio*last))


def detect_regime_changes(counts, *, cutoff, seed=42,
                          policy=RegimeDetectionPolicy()):
    """Evidence tiers: break_cand, trend_signal, stable-high or no evidence.

    Never force one of the four user-facing states when evidence is weak.
    Full change-point scan is multiplicity corrected; trend is uncorrected
    posterior screening ONLY and must not be presented as confirmed break.
    """
    counts=np.asarray(counts,dtype=int)
    if counts.ndim!=2 or counts.shape[0]!=policy.windows or counts.shape[1]<2:
        raise ValueError("Expected 7-bin time series for multiple territories")
    if (counts<0).any() or (counts.sum(axis=1)<policy.min_city_events_per_window).any():
        raise ValueError("Sparse / negative observations")
    city=counts.sum(axis=1)
    k=counts.shape[1]
    p=[];split=[];stat=[]
    for j in range(k):
        s,cp,pv=bootstrap_scan_pvalue(
            counts[:,j],city,replicates=policy.bootstrap_replicates,
            seed=seed*10007+j)
        stat.append(s);split.append(cp);p.append(pv)
    corrected=benjamini_hochberg(p)
    results=[]
    for j in range(k):
        y=counts[:,j]
        cp=split[j]
        old_count=int(y[:cp].sum());new_count=int(y[cp:].sum())
        old_city=int(city[:cp].sum());new_city=int(city[cp:].sum())
        # Smoothed relative shares do not divide by zero.
        old_share=(old_count+.5)/(old_city+1.)
        new_share=(new_count+.5)/(new_city+1.)
        ratio=float(new_share/old_share)
        old3_y=int(y[-5:-2].sum());old3_n=int(city[-5:-2].sum())
        recent2_y=int(y[-2:].sum());recent2_n=int(city[-2:].sum())
        recent2_share=(recent2_y+.5)/(recent2_n+1.)
        sustained_ratio=float(recent2_share/old_share)
        trend_up,trend_down=_beta_trend_probability(
            old3_y,old3_n,recent2_y,recent2_n,
            policy.trend_meaningful_ratio,seed=seed*5501+j)
        # Split scans adapt to observed data: the exact changepoint is
        # retrospective descriptive evidence, not forecast onset time.
        change=(corrected[j]<=policy.change_fdr and
                old_count>=policy.min_old_events and
                new_count>=policy.min_new_events)
        high=recent2_y>=policy.min_new_events and (
            np.mean(y[-2:]/np.maximum(city[-2:],1))>=
            np.quantile(np.sum(counts[-2:],axis=0)/recent2_n,.75))
        if change and ratio>=policy.meaningful_ratio and sustained_ratio>=policy.meaningful_ratio:
            status="candidate_upward_regime_break"
        elif change and ratio<=1/policy.meaningful_ratio and sustained_ratio<=1/policy.meaningful_ratio:
            status="candidate_downward_regime_break"
        elif trend_up>=policy.trend_probability and recent2_y>=policy.min_new_events:
            status="upward_trend_screen"
        elif trend_down>=policy.trend_probability and old3_y>=policy.min_old_events:
            status="downward_trend_screen"
        elif high:
            status="high_volume_observed_not_break"
        else:
            status="insufficient_evidence_of_change"
        results.append({
            "territory_id":f"A{j+1:02d}",
            "status":status,
            "scan_pvalue":round(float(p[j]),6),
            "scan_bh_qvalue":round(float(corrected[j]),6),
            "scan_split_bin":int(cp),
            "observed_share_ratio_post_pre_scan":round(ratio,4),
            "last60d_share_ratio_to_pre_scan":round(sustained_ratio,4),
            "historical_trend_posterior_up":round(trend_up,4),
            "historical_trend_posterior_down":round(trend_down,4),
            "last_60d_cvli":recent2_y,
            "prev_90d_cvli":old3_y,
            "evidence_semantics":("candidate_break_corrected_multiplicity" if
                                  status.startswith("candidate_") else
                                  "screen_only_not_confirmed"),
        })
    return {
        "schema":"crtf-r62-observed-trend-break-v1",
        "as_of_exclusive":pd.Timestamp(cutoff).isoformat(),
        "window_days":policy.window_days,
        "windows":policy.windows,
        "city_cvli_visible":int(counts.sum()),
        "city_bin_totals":city.tolist(),
        "status_counts":{key:sum(r["status"]==key for r in results)
                         for key in sorted({r["status"] for r in results})},
        "territories":results,
        "limitations":[
            "Observational screen from past data, NOT prospective regime prediction.",
            "Scan dates selected retrospectively; BH controls same-date multiplicity, not serial repeated looks.",
            "Trend posterior probabilities are not calibrated future CVLI chances.",
            "Low-count CVLI can be uninformative; status abstains rather than invents transitions.",
            "Spatial boundaries must be versioned; no AIS historical linkage inferred."],
        "publication_allowed":False,
    }
