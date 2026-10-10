"""CRTF R6.6 — citywide spatial composition change, before localization.

Research-only MULTINOMIAL TWO-SAMPLE GLR scan (Jensen-Shannon divergence):
  H0: territorial share vector equal across pre/post windows.
  H1: shares differ in at least one territory.

The same 2023-trained fine K35 cells are COARSENED into nested K15/K10
groups. This preserves exact count conservation and avoids accidental
claims that independent, nonnested KMeans regions are directly comparable.
Change is in CVLI DISTRIBUTION, NOT overall city crime rate or factions.

Familywise repeated-look evidence uses model-based Monte-Carlo of the
GLOBAL MAX over all granularities, recent scales and time points.
No unadjusted per-territory p-values or post-selected 'significance'.
"""
from __future__ import annotations
from dataclasses import dataclass
import numpy as np
from sklearn.cluster import KMeans


@dataclass(frozen=True)
class GlobalPolicy:
    recent_bins: tuple[int,...]=(2,4,6)
    older_bins: int=12
    minimum_city_before: int=100
    minimum_city_recent: int=30
    window_days: int=14
    cooldown_bins: int=3
    fine_k: int=35

    def __post_init__(self):
        if not self.recent_bins or sorted(set(self.recent_bins))!=list(self.recent_bins):
            raise ValueError("Recent scales must be sorted unique")
        if min(self.recent_bins)<1 or self.older_bins<2:
            raise ValueError("Invalid scan duration")
        if self.minimum_city_before<1 or self.minimum_city_recent<1:
            raise ValueError("No municipal support")
        if self.window_days<7 or self.cooldown_bins<1 or self.fine_k<3:
            raise ValueError("Invalid base geometry/window policy")


def nested_partition(fine_centers, fine_counts, *, levels=(10,15,35),seed=42):
    """2023-only weighted clusters of fine polygon centers, nested in K35.

    K10/K15 are unions of K35 fine regions, NOT direct KMeans10/15 geometry.
    Their ids are experimental labels, not official bairro/AIS identifiers.
    """
    xy=np.asarray(fine_centers,dtype=float)
    n=np.asarray(fine_counts,dtype=float)
    if xy.ndim!=2 or xy.shape[1]!=2 or len(xy)!=35 or n.shape!=(35,):
        raise ValueError("K35 centers/counts needed")
    if not np.isfinite(xy).all() or not np.isfinite(n).all() or (n<0).any():
        raise ValueError("Invalid geometry input")
    if tuple(sorted(set(levels)))!=tuple(levels) or levels[-1]!=35:
        raise ValueError("Require ordered coarse levels including fine 35")
    result={}
    for k in levels:
        if k==35:
            result[k]=np.arange(35,dtype=int)
        else:
            model=KMeans(n_clusters=k,n_init=10,random_state=seed)
            result[k]=model.fit_predict(xy,sample_weight=n+.5).astype(int)
            if len(np.unique(result[k]))!=k:
                raise ValueError("Empty nested super-region")
    return result


def aggregate_levels(fine_counts,maps):
    data=np.asarray(fine_counts)
    if data.ndim!=2 or data.shape[1]!=35 or (data<0).any() or not np.issubdtype(data.dtype,np.integer):
        raise ValueError("Expected T × 35 valid CVLI counts")
    out={}
    for k,groups in maps.items():
        groups=np.asarray(groups,dtype=int)
        if groups.shape!=(35,) or (groups<0).any() or (groups>=k).any():
            raise ValueError("K35 -> K mapping is invalid")
        m=np.zeros((len(data),k),dtype=np.int64)
        for i,j in enumerate(groups):
            m[:,j]+=data[:,i]
        if not np.array_equal(data.sum(axis=1),m.sum(axis=1)):
            raise AssertionError("Lost or duplicated CVLI during spatial aggregation")
        out[k]=m
    return out


def multinomial_glr_contributions(old,recent):
    """2×(N_old KL(p_old||p_pool)+N_new KL(p_new||p_pool)).

    Per-category contributions are NONNEGATIVE mathematically, but
    indicate descriptive contributions ONLY, not territorial confidence.
    """
    a=np.asarray(old,dtype=float);b=np.asarray(recent,dtype=float)
    if a.shape!=b.shape or a.ndim!=1 or len(a)<2 or (a<0).any() or (b<0).any():
        raise ValueError("Both segments need valid counts and same territories")
    na=float(a.sum());nb=float(b.sum())
    if na<=0 or nb<=0:
        raise ValueError("Zero municipal events")
    pooled=(a+b)/(na+nb)
    pa=a/na;pb=b/nb
    def part(x,p):
        with np.errstate(divide="ignore",invalid="ignore"):
            return np.where(x>0,x*np.log(np.divide(p,pooled,
                out=np.ones_like(p),where=pooled>0)),0.)
    contributions=2*(part(a,pa)+part(b,pb))
    contributions=np.maximum(0.,contributions)
    return float(contributions.sum()),contributions


def global_scan(fine_counts,maps,policy=GlobalPolicy()):
    """Global maximum G2/(K-1) at every complete observed fortnight.

    Audit-only internals include contributions per K and scale;
    the public-facing alarm API suppresses them without a calibrated
    whole-city detection first. All evidence at t is measurable at t.
    """
    agg=aggregate_levels(fine_counts,maps)
    T=len(fine_counts)
    result=np.zeros(T,dtype=float)
    best_k=np.zeros(T,dtype=int)
    best_scale=np.zeros(T,dtype=int)
    best_contrib=[None]*T
    first_allowed=policy.older_bins+max(policy.recent_bins)
    for k,series in agg.items():
        prefix=np.concatenate([np.zeros((1,k),dtype=np.int64),
                               series.cumsum(axis=0)],axis=0)
        for end in range(first_allowed,T+1):
            for w in policy.recent_bins:
                cut=end-w
                old=prefix[cut]-prefix[cut-policy.older_bins]
                recent=prefix[end]-prefix[cut]
                if old.sum()<policy.minimum_city_before or recent.sum()<policy.minimum_city_recent:
                    continue
                stat,local=multinomial_glr_contributions(old,recent)
                # Raw nested multinomial GLR is MONOTONE in K: K35
                # would always beat K15/K10 simply by having extra
                # free parameters. This complexity-normalized score
                # is calibrated by the GLOBAL null simulation.
                normalized=stat/(k-1)
                if normalized>result[end-1]:
                    result[end-1]=normalized
                    best_k[end-1]=k
                    best_scale[end-1]=w*policy.window_days
                    best_contrib[end-1]=local
    return {"global_stats":result,"winner_k":best_k,
            "winner_recent_days":best_scale,
            "winner_contributions":best_contrib,
            "total_bins":T,"granularities":tuple(sorted(maps))}


def global_alarms(scan,threshold,policy=GlobalPolicy(),*,allow_localization=False):
    """Only globally thresholded alarms, optional RESEARCH-ONLY contributors.

    The largest contributor may be random under sparse samples. No
    operational geographical hot spots or local p-values emitted.
    """
    if threshold<=0 or not np.isfinite(threshold):
        raise ValueError("Use separately calibrated, positive threshold")
    s=np.asarray(scan["global_stats"],dtype=float)
    passed=np.flatnonzero(s>=threshold)
    events=[]
    for idx in passed:
        entry={"bin_index":int(idx),"global_statistic":round(float(s[idx]),6),
               "winning_k":int(scan["winner_k"][idx]),
               "recent_days":int(scan["winner_recent_days"][idx])}
        if allow_localization:
            contrib=scan["winner_contributions"][idx]
            if contrib is not None:
                entry["leading_coarse_contribution_fraction"]=round(
                    float(max(contrib)/max(float(sum(contrib)),1e-12)),6)
                # DO NOT serialize the region id, coordinates, or raw CVLI.
        events.append(entry)
    episodes=[]
    for ev in events:
        if episodes and ev["bin_index"]-episodes[-1]["last_bin_index"]<=policy.cooldown_bins:
            episodes[-1]["last_bin_index"]=ev["bin_index"]
            episodes[-1]["flags"]+=1
            episodes[-1]["max_global_statistic"]=max(episodes[-1]["max_global_statistic"],
                                                    ev["global_statistic"])
        else:
            episodes.append({"first_bin_index":ev["bin_index"],
                             "last_bin_index":ev["bin_index"],"flags":1,
                             "max_global_statistic":ev["global_statistic"]})
    return {"events":events,"episodes":episodes}
