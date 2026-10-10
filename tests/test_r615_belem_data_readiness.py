"""Belém transfer: public dataset, no temporal year metadata, unsafe mirror flags."""
import pandas as pd
import pytest
from scripts.r615_belem_data_feasibility import profile
from scripts.r615_belem_public_catalog import p

@pytest.fixture(scope="module")
def audit():
    return profile(save=False)

def test_public_belem_dataset_has_2004_rows_36_columns_and_balanced_classes():
    d=pd.read_csv(p,sep=";")
    assert d.shape==(2004,36)
    assert d.Class.value_counts().to_dict()=={1:1034,0:970}
    assert "quant_homicidio_crb" in d.columns
    assert "quant_roubo_crb" in d.columns

def test_public_belem_dataset_cannot_supply_chronological_year_holdout():
    d=pd.read_csv(p,sep=";")
    cols={c.casefold() for c in d.columns}
    assert not cols.intersection({"ano","year","ano_crb","year_crb"})
    assert not cols.intersection({"bairro","neighborhood","bairro_crb"})
    assert "mes_num_crb" in cols

def test_status_mirror_not_proven_34type_historical_panel(audit):
    assert audit["source_n_total"]==129319
    assert audit["fortaleza_2023_2025_n"]==60339
    assert audit["fortaleza_unique_tipo_evento"]==55
    assert audit["can_reproduce_original_34_features"] is False
    assert audit["safe_to_use_zero_for_missing_types_or_months"] is False
    assert audit["year_completeness_against_official_sspds_34crime_catalog"]=="UNVERIFIED"

def test_official_cvli_reference_is_not_status_mirror(audit):
    assert audit["verified_sspds_tipo_groups"]["CVLI"]==2315
    assert audit["fortaleza_3year_tipo_group"]["CVLI"]==4536
    assert audit["verified_sspds_tipo_groups"]["CVLI"]!=audit["fortaleza_3year_tipo_group"]["CVLI"]
    assert audit["no_fit_or_test_set_used"]
    assert audit["2027_blind_holdout_unread"]
