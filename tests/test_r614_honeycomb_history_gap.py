"""R6.14 original regular hex honeycomb historical gap controls."""
import numpy as np
import pandas as pd
import pytest
from scripts import r614_regular_hex_ga_gap_experiment as ga
from scripts import r614_hex_historical_gap_preflight as pf


@pytest.fixture(scope="module")
def observations():
    return ga.get_source()


@pytest.fixture(scope="module")
def result():
    return ga.run(save=False)


def test_real_original_regular_hex_grid_is_not_voronoi(observations):
    events,boundary,bbox=observations
    g=ga.fixed_config()
    grid=ga.grid_of(g,boundary,bbox)
    assert len(grid.display_hexagons)>=25
    assert len(grid.display_hexagons)<=60
    # polygons of six equal-length sides before boundary clipping
    raw=next(p for p in grid.hexagons if p.geom_type=="Polygon")
    assert len(raw.exterior.coords)==7


def test_asof_fence_and_source_provenance(observations):
    events,boundary,bbox=observations
    assert events.event_time.min()>=pd.Timestamp("2023-01-01")
    assert events.event_time.max()<pd.Timestamp("2025-01-01")
    assert len(events)>=1500


def test_original_code_short_gap_has_invalid_hardcoded_split(observations):
    from pathlib import Path
    code=(ga.LEGACY/"predictor.py").read_text(encoding="utf8")
    assert 'train_split_date="2025-12-31"' in code
    assert "def evaluate_model(" in code
    assert "df_train, df_test = split_train_test" in code
    assert "if len(df_train) == 0 or len(df_test) == 0:" in code
    assert "return np.nan" in code


@pytest.mark.parametrize("gap",ga.GAPS)
def test_gap_training_never_contains_internal_or_external_validation(result,gap):
    x=next(q for q in result["arms"] if q["gap_days"]==gap)
    start=pd.Timestamp(x["train_start"])
    end=pd.Timestamp(x["fit_end_exclusive"])
    inner=pd.Timestamp(x["inner_optimization_validation_start"])
    outer=pd.Timestamp(x["outer_common_holdout_start"])
    assert start<end==inner<outer
    assert (outer-start).days==gap
    assert (outer-inner).days==28
    assert x["fit_event_count"]>ga.TARGET_HEX


def test_same_outer_holdout_and_real_boundary_for_all_gaps(result):
    assert result["geometry_boundary"]=="official municipal IBGE Fortaleza"
    assert [x["outer_event_count"] for x in result["arms"]]==[78]*4
    assert result["prior_settings"]["gaps_days"]==[90,180,365,540]


def test_accepted_honeycombs_are_k35_and_no_municipal_area_missing(result):
    for arm in result["arms"]:
        fixed=arm["fixed_hex_baseline_common_holdout"]
        assert fixed["city_polygon_coverage_fraction"]>=.995
        for candidate in arm["GA_runs"]:
            if candidate["accepted"]:
                assert abs(candidate["inner_score"]["hex_count"]-35)<=5
                assert candidate["inner_score"]["city_polygon_coverage_fraction"]>=.995
                assert candidate["common_dec_2024_score"]["city_polygon_coverage_fraction"]>=.995
                assert candidate["common_dec_2024_score"]["test_events"]==78


def test_2024_only_exploratory_no_ranking_not_hawkes_win(result):
    assert result["status"]=="INTERNAL_BACKTEST_PREVIOUSLY_EXPLORED_YEAR_NOT_BLIND"
    assert result["test_month"]=="2024-12"
    assert result["2027_blind_holdout_unread"]
    assert not result["deployment_allowed"]
    assert all("GA_runs" in x for x in result["arms"])


def test_preflight_gap_counts_source_does_not_use_future():
    preflight=pf.run(save=False)
    actual=[x["number_verified_cvli"] for x in preflight["experiment_arms"]]
    assert actual==[198,386,831,1567]
    assert preflight["asof_exclusive"]=="2025-01-01"
    assert preflight["zero_cvli_regime_confirmed"]


def test_optimized_geometry_independent_of_common_december_target(observations,monkeypatch,result):
    events,boundary,bbox=observations
    modified=events.copy()
    future=modified.event_time>=ga.TRAIN_END
    origin=modified.loc[~future,["lon","lat"]].iloc[0]
    modified.loc[future,["lon","lat"]]=origin.to_numpy()
    monkeypatch.setattr(ga,"get_source",lambda:(modified,boundary,bbox))
    rerun=ga.run(save=False)
    for original,adversarial in zip(result["arms"],rerun["arms"]):
        assert [x.get("g") for x in original["GA_runs"]]==[
            x.get("g") for x in adversarial["GA_runs"]]
    assert result["arms"][0]["GA_runs"][0]["common_dec_2024_score"]!=(
        rerun["arms"][0]["GA_runs"][0]["common_dec_2024_score"])
