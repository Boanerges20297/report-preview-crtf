"""Unverified 2022 aggregate-matched sources may not silently become ARTE training."""
from __future__ import annotations
from pathlib import Path
import pandas as pd
import pytest

from src.crtf.arte.trainer import ARTETrainer
from src.crtf.arte.operational import ARTEOperationalTrainer
from src.crtf.arte.source_admission import assert_eligible_geo_source


def synthetic_events(tmp_path,tag=None):
    record={
        "id_evento":[1,2],
        "cidade":["FORTALEZA","FORTALEZA"],
        "tipo":["CVLI","CVLI"],
        "data":["2023-01-01","2023-01-02"],
        "latitude":[-3.75,-3.76],
        "longitude":[-38.55,-38.56],
    }
    if tag is not None:
        record["nivel_proveniencia"]=[tag]*2
    path=tmp_path/"cases.csv"
    pd.DataFrame(record).to_csv(path,index=False)
    return path


@pytest.mark.parametrize("loader",[ARTETrainer,ARTEOperationalTrainer])
def test_reject_2022_unverified_candidate_at_data_loading(tmp_path,loader):
    source=synthetic_events(tmp_path,"MYSQL_AGGREGADO_923_923_SEM_JSON")
    with pytest.raises(ValueError,match="not eligible for canonical"):
        loader().load_events_csv(source)


@pytest.mark.parametrize("loader",[ARTETrainer,ARTEOperationalTrainer])
def test_accept_explicit_verified_source(tmp_path,loader):
    path=synthetic_events(tmp_path,"SSPDS_JSON_VERIFIED")
    assert len(loader().load_events_csv(path))==2


@pytest.mark.parametrize("loader",[ARTETrainer,ARTEOperationalTrainer])
def test_backward_compatibility_for_existing_unlabeled_source(tmp_path,loader):
    path=synthetic_events(tmp_path)
    assert len(loader().load_events_csv(path))==2


def test_mixed_source_rejected_entirely():
    data=pd.DataFrame({
       "nivel_proveniencia":["SSPDS_JSON_VERIFIED","MYSQL_AGGREGADO_923_923_SEM_JSON"]
    })
    with pytest.raises(ValueError,match="mixed"):
        assert_eligible_geo_source(data)


def test_null_level_refused():
    with pytest.raises(ValueError,match="unverified"):
        assert_eligible_geo_source(pd.DataFrame({"nivel_proveniencia":[None]}))
