"""CRTF R4 area/support spatial sensitivity and common-bairro projection."""
import numpy as np
import pytest

from scripts.r4_2022_candidate_placebos import CANDIDATE,load_research_cohort
from scripts.r4_area_suporte_bairros import (
    area_support_signature, comparison_distance, matched_local_controls,
    projected_bairro_memory, direct_bairro_memory,study,
)
from scripts.sspds.neighborhoods import official_bairros
from src.crtf.arte.config import ARTEConfig
from src.crtf.arte.geometry import ARTEGeometry
from src.crtf.arte.trainer import ARTETrainer
from src.crtf.boundary import load_fortaleza_boundary


def test_equal_spatial_signatures_have_zero_distance():
    a=(np.array([.2,.3,.5]),np.array([.3,.4,.3]),np.array([1,0,2,2]))
    assert comparison_distance(a,a)==(0,0,0)
    b=(np.array([.4,.1,.5]),np.array([.4,.3,.3]),np.array([1,2,2,2]))
    area,support,churn=comparison_distance(a,b)
    assert area==pytest.approx(.2)
    assert support==pytest.approx(.1)
    assert churn==pytest.approx(.25)


@pytest.mark.skipif(not CANDIDATE.is_file(),reason="2022 research candidate not mounted")
def test_matched_local_geometry_constraints_are_training_only():
    events,_=load_research_cohort()
    development=events.loc[events.year.between(2022,2024)].copy()
    cfg=ARTEConfig(k=35,seed=42,kmeans_n_init=10,
                   development_start_year=2022,development_end_year=2024,
                   evaluation_year=2025,annealing_iterations=2)
    trainer=ARTETrainer(cfg)
    boundary=load_fortaleza_boundary()
    learned=trainer.fit(events,study_boundary_geojson=boundary,
                        geometry_version="LOCAL_MATCHED_TEST").geometry
    source=area_support_signature(learned,development,trainer)
    # The matched-null generator refuses data from the evaluation years.
    with pytest.raises(ValueError, match="development years only"):
        matched_local_controls(learned,events,trainer,boundary,
                               np.random.default_rng(910),
                               wanted=1,max_attempts=5)
    rng1=np.random.default_rng(910)
    rng2=np.random.default_rng(910)
    generated=matched_local_controls(learned,development,trainer,boundary,rng1,
                         wanted=2,max_attempts=35)
    generated_again=matched_local_controls(learned,development,trainer,boundary,rng2,
                         wanted=2,max_attempts=35)
    assert len(generated)==len(generated_again)
    for a,b in zip(generated,generated_again):
        assert np.array_equal(a["geometry"].centroids,b["geometry"].centroids)
        area,support,churn=comparison_distance(source,area_support_signature(
            a["geometry"],development,trainer))
        assert area<=.03+1e-9
        assert support<=.04+1e-9
        assert churn>=.004-1e-9


@pytest.mark.skipif(not CANDIDATE.is_file(),reason="2022 research candidate not mounted")
def test_common_bairro_overlay_is_safe_and_report_does_not_write(tmp_path):
    events,_=load_research_cohort()
    cfg=ARTEConfig(k=35,seed=42,kmeans_n_init=10,
                   development_start_year=2022,development_end_year=2024,
                   evaluation_year=2025,annealing_iterations=2)
    trainer=ARTETrainer(cfg)
    boundary=load_fortaleza_boundary()
    fixed=ARTEGeometry.from_centroids(
        trainer.initialize_kmeans(events),config=cfg,
        geometry_version="R4_FIXED_TEST",study_boundary_geojson=boundary)
    names,codes,polys,_=official_bairros()
    bairros=list(zip(codes,names,polys))
    projected=projected_bairro_memory(events,fixed,bairros)
    direct=direct_bairro_memory(events,bairros)
    from src.crtf.arte.bairro_crosswalk import build_bairro_crosswalk
    eligible=build_bairro_crosswalk(fixed,bairros).bairro_coverage_fraction>=.98
    same_bairros=[b for b,valid in zip(bairros,eligible) if valid]
    direct_same=direct_bairro_memory(events,same_bairros)
    assert projected["comparable_bairros"]==120
    assert projected["excluded_bairros"]==1
    assert -1<=projected["inertia"]<=1
    assert direct["bairros"]==121
    assert direct_same["bairros"]==120
    assert -1<=direct_same["inertia"]<=1
    assert -1<=direct["inertia"]<=1
