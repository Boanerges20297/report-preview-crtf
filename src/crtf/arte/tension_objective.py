"""Research-only GA objective: concentrate informative space-time changes.

All internal pseudo-futures lie on or BEFORE training cutoff. The external
2025/2026 scores and 2027 blind holdout are NEVER consulted. Evaluates a
geometry's *potential* for temporal ranking, not forecast accuracy.

Area and support penalties discourage trivial pathological tessellations.
No registry writes, model promotion, screenshot export, or probabilities.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Any

import numpy as np
import pandas as pd
from shapely.geometry import shape
from pyproj import Transformer
from shapely.ops import transform

from .config import ARTEConfig
from .geometry import ARTEGeometry
from .trainer import ARTETrainer


PROJ=Transformer.from_crs("EPSG:4326","EPSG:31984",always_xy=True).transform


def rank_discount_gain(scores, relevance, *,top_fraction=.2):
    """Deterministic normalized DCG@top fraction; null returns zero."""
    x=np.asarray(scores,dtype=float)
    y=np.asarray(relevance,dtype=float)
    if x.ndim!=1 or y.shape!=x.shape or len(x)<2 or not np.isfinite(x).all() or not np.isfinite(y).all():
        raise ValueError("Invalid input to spatial ranking quality")
    if (y<0).any():
        raise ValueError("Relevance cannot be negative")
    k=int(np.ceil(len(y)*top_fraction))
    k=max(1,k)
    tie=np.arange(len(y))
    order=np.lexsort((tie,-x))[:k]
    ideal=np.lexsort((tie,-y))[:k]
    weights=1.0/np.log2(np.arange(2,k+2))
    highest=float(np.sum(y[ideal]*weights))
    return float(np.sum(y[order]*weights)/highest) if highest>0 else 0.


def histogram_spacetime(frame, centers, *, cutoff,window_days=60,windows=10):
    """Exact time fence, independent local 60-day bins, count every CVLI once."""
    end=pd.Timestamp(cutoff)
    if end.tzinfo is not None:
        raise ValueError("Only timezone-naive municipal cutoff")
    if windows<5 or window_days<7:
        raise ValueError("At least five windows of a week required")
    x=frame.copy()
    if not {"event_time","lon","lat"}.issubset(x.columns):
        raise ValueError("Required event fields missing")
    dates=pd.to_datetime(x["event_time"],errors="raise")
    mask=dates<=end
    x=x.loc[mask]
    dates=dates.loc[mask]
    start=end-pd.Timedelta(days=windows*window_days-1)
    retained=dates.ge(start)
    x=x.loc[retained]
    dates=dates.loc[retained]
    if len(x)<max(35,2*len(centers)):
        raise ValueError("Insufficient development observations")
    assignments=ARTETrainer._assign(x[["lon","lat"]].to_numpy(dtype=float),
                                    np.asarray(centers,dtype=float))
    # Bin 0 oldest, bin windows-1 most recent. Integer day arithmetic
    # ensures each event is counted in exactly one training window.
    age=(end.normalize()-dates.dt.normalize()).dt.days.to_numpy(dtype=int)
    index=windows-1-(age//window_days)
    if (index<0).any() or (index>=windows).any():
        raise ValueError("Temporal bin indexing violated cutoff")
    counts=np.zeros((windows,len(centers)),dtype=int)
    np.add.at(counts,(index,assignments),1)
    if int(counts.sum())!=len(x):
        raise AssertionError("Event loss or duplication")
    if (counts.sum(axis=1)<12).any():
        raise ValueError("Sparse historical subwindow; abstain")
    return counts


def _area_shares(centers,config,boundary):
    geo=ARTEGeometry.from_centroids(
        centers,geometry_version="research-tension-fitness",
        config=config,study_boundary_geojson=boundary)
    regions=geo.geojson["features"]
    areas=np.array([transform(PROJ,shape(item["geometry"])).area
                    for item in regions],dtype=float)
    if not np.isfinite(areas).all() or (areas<=0).any():
        raise ValueError("Invalid polygon areas")
    return areas/areas.sum()


def evaluate_tension_geometry(
    history_counts,area_shares, *,pseudocount=.5,top_fraction=.2,
):
    """Training-only proxy of earlier observed redistribution predictability.

    Metric is NOT a CVLI forecast. Training windows [0..N-1] provide
    in-training internal next-window targets [3..N-1]; later held-out
    external years NEVER influence GA fitness.
    """
    c=np.asarray(history_counts,dtype=float)
    area=np.asarray(area_shares,dtype=float)
    if c.ndim!=2 or c.shape[0]<5 or area.shape!=(c.shape[1],):
        raise ValueError("Bad territorial windows or area shares")
    if (c<0).any() or (area<=0).any() or not np.isclose(area.sum(),1):
        raise ValueError("Nonnegative counts and valid partition required")
    n,k=c.shape
    if (c.sum(axis=1)<12).any():
        raise ValueError("Sparse windows; cannot score")
    # Region shares remove city-wide fluctuations while keeping absolute
    # city totals available for the later ranker as a separate predictor.
    shares=(c+pseudocount)/(c.sum(axis=1,keepdims=True)+k*pseudocount)
    intra_train_ndcg=[]
    for t in range(2,n-1):
        recent=shares[t]
        change=np.maximum(0,recent-shares[t-1])
        prediction=.5*recent+.5*change
        # Future relative share increase is *known in training* because
        # t+1 is <= cutoff. This is NEVER an evaluation-period label.
        next_growth=np.maximum(0,shares[t+1]-recent)
        intra_train_ndcg.append(rank_discount_gain(
            prediction,next_growth,top_fraction=top_fraction))
    # Bounded HHI; lower bound of 1/K for uniform region shares.
    avg_share=shares.mean(axis=0)
    hhi=float((np.square(avg_share).sum()-1/k)/(1-1/k))
    # Prevent the GA from collapsing city geometry into slivers or
    # starving regions of historical observations.
    sliver_fraction=float(np.mean(area<.002))
    sparse_fraction=float(np.mean(c.sum(axis=0)<3))
    temporal_signal=float(np.mean(intra_train_ndcg))
    objective=.8*temporal_signal+.2*hhi-1.5*sliver_fraction-.4*sparse_fraction
    return {
        "objective":float(objective),
        "train_internal_ndcg":temporal_signal,
        "historical_concentration_hhi":hhi,
        "sliver_fraction":sliver_fraction,
        "poor_support_fraction":sparse_fraction,
        "train_only_windows":n,
        "training_cvli_events":int(c.sum()),
        "not_a_future_forecast":True,
    }


@dataclass
class TensionObjective:
    """Callable adapter for propose_adaptive_ga(...,fitness=...)."""
    history_frame:pd.DataFrame
    cutoff:pd.Timestamp
    boundary:Mapping[str,Any]
    config:ARTEConfig
    windows:int=10
    window_days:int=60

    def __post_init__(self):
        time=pd.to_datetime(self.history_frame["event_time"],errors="raise")
        self.history_frame=self.history_frame.loc[time.le(self.cutoff)].copy()
        if self.history_frame.empty:
            raise ValueError("No training events at cutoff")
        if self.history_frame["event_time"].max()>self.cutoff:
            raise AssertionError("Future data visible to GA objective")

    def diagnostics(self,centers):
        counts=histogram_spacetime(
            self.history_frame,centers,cutoff=self.cutoff,
            windows=self.windows,window_days=self.window_days)
        return evaluate_tension_geometry(
            counts,_area_shares(centers,self.config,self.boundary))

    def __call__(self,centers):
        return self.diagnostics(centers)["objective"]
