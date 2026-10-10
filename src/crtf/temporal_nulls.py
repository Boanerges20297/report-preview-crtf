"""R6.7: alternative temporal null scenarios for compositional CVLI streams.

Model-based SYNTHETIC stress test (not a fitted DARMA or a real crime
generation process). 2023-fixed proportions underpin the 35 cells.

1) Correlated latent log shares: stationary Gaussian AR(1) in log-ratio
   space (rho=.75, sigma=.35), then Dirichlet(phi=75), then multinomial.
2) Smooth secular redistribution without an ABRUPT break: macro share
   changes gradually, 1 -> 1.5x over 40 bins.
3) Reporting/geocoding artifact: same latent true events, but recording
   begins diverting a proportion of ONE coarse subgroup to another.

These are distinct scientific hypotheses. Neither serial correlation
nor gradual change nor data artifact proves faction movements.
"""
from __future__ import annotations

import numpy as np
from scipy.special import softmax

RHO=.75
LATENT_SD=.35
DISPERSION=75.
GRADUAL_MULTIPLIER=1.5
GRADUAL_START=12
GRADUAL_DURATION=40
MISCLASSIFY_START=32
MISCLASSIFY_FRACTION=.18


def scenario_path(rng,anchor_rates,macro_mask,*,mode,city_mean=28,
                  bins=64,onset=32,effect=2.5):
    """Produce fine K35 synthetic observation path with strict conservation.

    Returned matrix is what a recorder would observe; underlying latent
    'true' composition is in general unknowable for artifact scenarios.
    """
    p0=np.asarray(anchor_rates,dtype=float)
    mask=np.asarray(macro_mask,dtype=bool)
    if p0.shape!=(35,) or mask.shape!=(35,) or not mask.any() or mask.all():
        raise ValueError("Need validated 35-territory composition and macro group")
    if (p0<=0).any() or not np.isclose(p0.sum(),1.):
        raise ValueError("Missing normalized historical proportions")
    modes={"iid_phi75","city_surge_phi75","serial_ar1_phi75",
           "gradual_spatial_drift","geocoding_shift",
           "macro_abrupt_iid","macro_abrupt_serial",
           "macro_down_serial","persistent_macro_ar1_phi75"}
    if mode not in modes:
        raise ValueError("Unsupported scenario")
    N=rng.poisson(city_mean,size=bins)
    if mode=="city_surge_phi75":
        N[onset:]=rng.poisson(1.8*city_mean,size=bins-onset)
    latent=np.zeros(35,dtype=float)
    logbase=np.log(p0)
    output=np.zeros((bins,35),dtype=int)
    macro_latent=0.
    macroidx=np.flatnonzero(mask)
    otheridx=np.flatnonzero(~mask)
    # Deterministic 2023-derived destinations; need >0 outside macro
    # to simulate a quality-of-recording change without true crime change.
    src=int(macroidx[0]);dst=int(otheridx[0])
    for t,n in enumerate(N):
        if mode in ("serial_ar1_phi75","macro_abrupt_serial","macro_down_serial"):
            latent=(RHO*latent+np.sqrt(1-RHO**2)*LATENT_SD*
                    rng.normal(size=35))
        else:
            latent.fill(0.)
        means=logbase+latent
        if mode=="persistent_macro_ar1_phi75":
            # Strong coherent LONG-RUN temporal persistence of area share.
            # Purely synthetic sensitivity assumption, not fitted to CVLI.
            macro_latent=(.90*macro_latent+
                          np.sqrt(1-.90**2)*.85*rng.normal())
            means[mask]+=macro_latent
        if mode in ("macro_abrupt_iid","macro_abrupt_serial") and t>=onset:
            means[mask]+=np.log(effect)
        if mode=="macro_down_serial" and t>=onset:
            means[mask]+=np.log(.30)
        if mode=="gradual_spatial_drift":
            frac=np.clip((t-GRADUAL_START)/GRADUAL_DURATION,0,1)
            means[mask]+=frac*np.log(GRADUAL_MULTIPLIER)
        probs=softmax(means)
        if mode in ("macro_abrupt_serial","macro_down_serial",
                    "serial_ar1_phi75","iid_phi75","city_surge_phi75",
                    "gradual_spatial_drift","geocoding_shift",
                    "persistent_macro_ar1_phi75"):
            probs=rng.dirichlet(DISPERSION*probs)
        row=rng.multinomial(int(n),probs)
        if mode=="geocoding_shift" and t>=MISCLASSIFY_START:
            # True n stays fixed; classification changes in logged data.
            moved=int(rng.binomial(int(row[src]),MISCLASSIFY_FRACTION))
            row[src]-=moved
            row[dst]+=moved
        output[t]=row
    return output


def temporal_corr_of_city_share(counts,group_mask):
    """Lag-one correlation of observed share across disjoint complete bins."""
    y=np.asarray(counts,dtype=int)
    mask=np.asarray(group_mask,dtype=bool)
    n=y.sum(axis=1)
    obs=(y[:,mask].sum(axis=1)+.5)/(n+1.)
    if len(obs)<4 or np.std(obs[:-1])<1e-9 or np.std(obs[1:])<1e-9:
        return None
    return float(np.corrcoef(obs[:-1],obs[1:])[0,1])
