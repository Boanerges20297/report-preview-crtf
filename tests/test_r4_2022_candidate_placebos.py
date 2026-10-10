"""Research-only R4 candidate: tests are local and never promote 2022."""
from hashlib import sha256

import numpy as np
import pandas as pd
import pytest

from scripts.r4_2022_candidate_placebos import (
    AUDIT, CANDIDATE, OUT, SOURCE, load_research_cohort,
    temporal_label_placebo_inertia, year_pair_critical_flags,
    evaluate,
)
from src.crtf.arte.operational import ARTEOperationalTrainer
from src.crtf.arte.config import ARTEConfig


def test_2022_candidate_rejected_by_canonical_loaders():
    with pytest.raises(ValueError, match="unverified"):
        ARTEOperationalTrainer(ARTEConfig()).load_events_csv(CANDIDATE)


@pytest.mark.skipif(not CANDIDATE.is_file(), reason="2022 candidate not mounted")
def test_research_candidate_preserves_original_sources():
    a = sha256(CANDIDATE.read_bytes()).hexdigest()
    b = sha256(SOURCE.read_bytes()).hexdigest()
    cohort, report = load_research_cohort()
    assert report["2022_research_candidate_raw_fortaleza"] == 850
    assert cohort.groupby("year").size().loc[2023:2025].to_dict() == {
        2023:737, 2024:834, 2025:743}
    assert report["2022_research_candidate_within_IBGE"] >= 840
    assert sha256(CANDIDATE.read_bytes()).hexdigest() == a
    assert sha256(SOURCE.read_bytes()).hexdigest() == b


@pytest.mark.skipif(not CANDIDATE.is_file(), reason="2022 candidate not mounted")
def test_research_training_geometry_is_independent_of_future_rows_and_input_order():
    from src.crtf.arte.trainer import ARTETrainer
    events, _ = load_research_cohort()
    config=ARTEConfig(seed=42, k=35, kmeans_n_init=10,
                      development_start_year=2022, development_end_year=2024,
                      evaluation_year=2025)
    trainer=ARTETrainer(config)
    future_free=events.loc[events.year<=2025].copy()
    permuted=events.sample(frac=1, random_state=991)
    permuted=permuted.sort_values(
        ["event_time","lon","lat"], kind="mergesort").reset_index(drop=True)
    g1=trainer.initialize_kmeans(future_free)
    g2=trainer.initialize_kmeans(events)
    g3=trainer.initialize_kmeans(permuted)
    assert np.array_equal(g1,g2)
    assert np.array_equal(g1,g3)
    # Full SA must also be immune to adding 2026 and to input row order.
    from src.crtf.boundary import load_fortaleza_boundary
    from dataclasses import replace
    short_trainer=ARTETrainer(replace(config,annealing_iterations=4))
    boundary=load_fortaleza_boundary()
    s1=short_trainer.fit(future_free,study_boundary_geojson=boundary,
                         geometry_version="FREEZE")
    s2=short_trainer.fit(permuted,study_boundary_geojson=boundary,
                         geometry_version="FREEZE")
    assert np.array_equal(s1.geometry.centroids,s2.geometry.centroids)


def test_temporal_placebo_independent_identity_expectation():
    # Artificial persistence: exact matched flags; null must not preserve it.
    rng = np.random.default_rng(12)
    flags = []
    for q in range(3):
        a=np.zeros(35, dtype=bool)
        a[q*5:q*5+9]=True
        flags.append((a, a.copy()))
    results = [temporal_label_placebo_inertia(flags, rng) for _ in range(500)]
    observed = 1.0
    assert observed > max(results)
    assert abs(float(np.mean(results))) < 0.09


@pytest.mark.skipif(not CANDIDATE.is_file(), reason="2022 candidate not mounted")
def test_r4_research_dry_run_no_export(tmp_path):
    a = sha256(CANDIDATE.read_bytes()).hexdigest()
    b = sha256(SOURCE.read_bytes()).hexdigest()
    output = tmp_path/"do_not_create.json"
    result=evaluate(seeds=(42,), iterations=2, null_repetitions=3,
                    save=False, out=output)
    assert result["status"].startswith("EXPLORATORY_NONCANONICAL")
    assert not output.exists()
    assert result["parameters"]["sa_iterations"] == 2
    assert result["provenance"]["2022_research_candidate_raw_fortaleza"] == 850
    assert sha256(CANDIDATE.read_bytes()).hexdigest() == a
    assert sha256(SOURCE.read_bytes()).hexdigest() == b
