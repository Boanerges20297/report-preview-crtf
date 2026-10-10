"""Research-only genetic proposals for causal, versioned ARTE geometries.

This is an evolutionary GA (selection/crossover/mutation), NOT the
Simulated Annealing production trainer. Uses ONLY pre-cutoff events
and penalizes spatial churn relative to the preceding geometry.
It does not write to ARTERegistry, predict crime or publish snapshots.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable
import math

import numpy as np
import pandas as pd
from shapely.geometry import Point, shape

from .config import ARTEConfig
from .operational import ARTEOperationalTrainer


@dataclass(frozen=True)
class GAPolicy:
    population: int = 8
    generations: int = 4
    elite: int = 2
    max_shift_km: float = 0.8
    mutation_sd_km: float = 0.24
    max_reassignment_fraction: float = 0.15
    move_penalty: float = 0.02
    relabel_penalty: float = 0.03
    min_adjusted_gain: float = 0.005
    seed: int = 42

    def __post_init__(self):
        if self.population < 4 or self.generations < 1:
            raise ValueError("GA population>=4, generations>=1 required")
        if not 1 <= self.elite < self.population:
            raise ValueError("GA elitism must be within population")
        if self.max_shift_km <= 0 or self.mutation_sd_km <= 0:
            raise ValueError("Movement distances must be positive")
        if not 0 <= self.max_reassignment_fraction <= 1:
            raise ValueError("Reassignment limit must be a fraction [0,1]")


def km_distance(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Short-distance approximation sufficient for constrained proposals."""
    midlat = np.deg2rad((a[:, 1] + b[:, 1]) / 2)
    dx = (a[:, 0]-b[:, 0])*111.32*np.cos(midlat)
    dy = (a[:, 1]-b[:, 1])*111.32
    return np.hypot(dx,dy)


def _bound_displacement(points, anchors, cap):
    vec = np.asarray(points,dtype=float).copy()-anchors
    length = km_distance(points,anchors)
    factors = np.minimum(1.0,cap/np.maximum(length,1.e-12))
    return anchors + vec*factors[:,None]


def _mutate(candidate, anchors, boundary, policy, rng):
    out=candidate.copy()
    k=len(anchors)
    n=int(rng.integers(1,min(k,4)+1))
    for idx in rng.choice(k,size=n,replace=False):
        lon,lat=out[idx]
        dx,dy=rng.normal(0,policy.mutation_sd_km,size=2)
        proposed=np.array([lon+dx/(111.32*math.cos(math.radians(lat))),
                           lat+dy/111.32])
        clipped=_bound_displacement(proposed[None,:],anchors[idx:idx+1],
                                    policy.max_shift_km)[0]
        if boundary.covers(Point(float(clipped[0]),float(clipped[1]))):
            out[idx]=clipped
    return out


def propose_adaptive_ga(events:pd.DataFrame, prior_centroids,
                        boundary_geojson, *, cutoff,
                        policy:GAPolicy=GAPolicy(),
                        config:ARTEConfig=ARTEConfig(),
                        fitness:Callable|None=None):
    """Generate a geometry proposal using no records after cutoff.

    Returns a proposal + diagnostics, not a registered/activated geometry.
    'fitness' is injectable for toy tests; production uses ARTE's existing
    observed-state objective to avoid inventing a new prediction metric.
    """
    if not boundary_geojson:
        raise ValueError("Official boundary mandatory")
    boundary=shape(boundary_geojson)
    if not boundary.is_valid or boundary.is_empty:
        raise ValueError("Official study boundary invalid")
    original=np.asarray(prior_centroids,dtype=float).copy()
    if original.shape!=(config.k,2) or not np.isfinite(original).all():
        raise ValueError("Prior centroids must be Nx2 finite")
    if any(not boundary.covers(Point(float(lon),float(lat))) for lon,lat in original):
        raise ValueError("Prior geometry must be inside the official boundary")
    required={"event_time","lon","lat"}
    if not required.issubset(events.columns):
        raise ValueError("Input must have event_time and lon/lat")
    end=pd.Timestamp(cutoff)
    if end.tzinfo is not None:
        raise ValueError("Use date-local cutoff without timezone")
    raw_dates=pd.to_datetime(events["event_time"],errors="coerce")
    if raw_dates.isna().any():
        raise ValueError("Unparseable event date")
    past=events.loc[raw_dates<=end].copy()
    if len(past)<config.k:
        raise ValueError("Insufficient observed data for genetic adaptation")
    observed_points=past[["lon","lat"]].to_numpy(dtype=float)
    if not np.isfinite(observed_points).all():
        raise ValueError("NaN/inf geographic observations")

    trainer=ARTEOperationalTrainer(config)
    baseline_assignments=trainer._assign(observed_points,original)
    if fitness is None:
        def fitness(x):
            return float(trainer._evaluate_operational(past,x,end).score)

    evaluated={}
    def assess(candidate):
        key=candidate.tobytes()
        if key in evaluated:
            return evaluated[key]
        displacement=km_distance(candidate,original)
        moved=float(displacement.mean())
        if (displacement>policy.max_shift_km+1e-7).any():
            return (-float("inf"),None,0.,0.)
        assignments=trainer._assign(observed_points,candidate)
        changed=float((assignments!=baseline_assignments).mean())
        if changed>policy.max_reassignment_fraction:
            return (-float("inf"),None,moved,changed)
        raw=float(fitness(candidate))
        if not np.isfinite(raw):
            raise ValueError("Genetic fitness was not finite")
        adjusted=raw - policy.move_penalty*(moved/policy.max_shift_km) - \
                  policy.relabel_penalty*changed
        value=(adjusted,raw,moved,changed)
        evaluated[key]=value
        return value

    initial=assess(original)
    # Best candidate must beat immutable anchor after movement penalty.
    rng=np.random.default_rng(policy.seed)
    population=[original.copy()]
    while len(population)<policy.population:
        population.append(_mutate(original,original,boundary,policy,rng))
    best=original.copy()
    best_score=initial
    for _ in range(policy.generations):
        ranked=sorted(((assess(x),x) for x in population),
                      key=lambda item:item[0][0],reverse=True)
        if ranked[0][0][0] > best_score[0]:
            best_score=ranked[0][0]
            best=ranked[0][1].copy()
        survivors=[entry[1].copy() for entry in ranked[:policy.elite]]
        pool=[entry[1] for entry in ranked[:max(policy.elite,policy.population//2)]]
        population=survivors
        while len(population)<policy.population:
            p1,p2=rng.choice(len(pool),size=2,replace=True)
            mask=rng.random(config.k)<.5
            child=np.where(mask[:,None],pool[p1],pool[p2]).copy()
            population.append(_mutate(child,original,boundary,policy,rng))

    # Compare against anchor AFTER penalties. If gain insufficient, abstain.
    accepted=(best_score[0]-initial[0])>=policy.min_adjusted_gain
    return {
        "accepted_training_gate":bool(accepted),
        "geometry_proposal":best.copy() if accepted else original.copy(),
        "prior_centroids":original.copy(),
        "baseline_training_score":round(initial[1],6),
        "candidate_training_score":round(best_score[1],6),
        "adjusted_gain":round(best_score[0]-initial[0],6),
        "average_movement_km":round(best_score[2],4) if accepted else 0.,
        "changed_assignment_fraction":round(best_score[3],5) if accepted else 0.,
        "data_cutoff":end.isoformat(),
        "events_visible":len(past),
        "policy":policy,
        "evaluation_only":True,
        "activated":False,
    }
