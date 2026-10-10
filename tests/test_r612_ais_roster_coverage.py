"""R6.12 — conservative territorial roster time/version readiness audit."""
from copy import deepcopy
from pathlib import Path
import pytest
from src.crtf.ais_roster_coverage import (
    ROSTER_2023_LEGACY, NAMES_2023_TO_IPLANFOR,
    OFFICIAL_CONTEMPORANEOUS_CORROBORATION,
    PUBLICATION_2023_CVLI, PUBLICATION_2023_CVP,
    roster_from_words,canonical_2023,compare_to_2026,
)
from src.crtf.cvp_historical_crosswalk import AIS_NOMES
from scripts.r612_versioned_roster_audit import ROOT,run


@pytest.fixture(scope="module")
def check():
    return compare_to_2026(ROOT)


def test_2023_document_transcription_covers_117_distinct_neighborhoods():
    x=roster_from_words(ROSTER_2023_LEGACY)
    assert len(x)==117
    assert len(ROSTER_2023_LEGACY)==10
    assert x["rachel de queiroz"]=="5" # historic Dendê renamed
    assert x["tauape"]=="10"
    assert x["conjunto ceara i"]=="2"
    assert x["conjunto ceara ii"]=="2"
    assert x["praia do futuro i"]=="10"
    assert x["praia do futuro ii"]=="10"


def test_2023_report_source_is_contemporaneous_not_a_new_AIS_reconstruction():
    assert "/2023/11/CVLI_AIS.pdf" in PUBLICATION_2023_CVLI
    assert "/2023/11/CVP_AIS.pdf" in PUBLICATION_2023_CVP
    assert "dende" in NAMES_2023_TO_IPLANFOR
    assert canonical_2023("Dendê")=="rachel de queiroz"


def test_identifies_all_five_list_omissions_without_faking_boundaries(check):
    assert check["reference_bairros"]==121
    assert check["source_2023_listed_bairros"]==117
    assert check["source_2026_listed_bairros"]==120
    assert check["common_listed_bairros"]==116
    assert set(check["2023_not_listed"])=={
        "aracape","coco","jardim das oliveiras","novo mondubim"}
    assert check["2026_not_listed"]==["praia de iracema"]
    assert not check["same_code_permutation_disagreements_among_listed_bairros"]


def test_three_historical_associations_supported_by_2023_dated_sources(check):
    found=check["2023_missing_from_summary_with_2023_official_AIS_corroboration"]
    assert found.keys()=={
       "aracape","coco","jardim das oliveiras"
    }
    assert {key:obj["legacy_AIS"] for key,obj in found.items()}=={
       "aracape":"9","coco":"10","jardim das oliveiras":"7"}
    assert all(obj["date"].startswith("2023-") and
               obj["url"].startswith("https://") for obj in found.values())
    unverified=check["2023_missing_from_summary_unverified_AIS"]
    assert list(unverified)==["novo mondubim"]


def test_common_ref_area_is_only_counterfactual_2019_projection(check):
    assert 0.96<check["reference_coverage_common_listed_fraction"]<0.98
    assert check["2023_list_omission_area_km2"]>0
    assert check["2026_list_omission_area_km2"]>0
    assert not check["2023_has_confirmatory_dated_geopolygons"]
    assert not check["2026_has_confirmatory_dated_geopolygons"]
    assert not check["area_identity_certified"]
    assert not check["full_historical_ais_geometric_crosswalk_ready"]
    assert check["cvp_cannot_be_reassigned_to_old_or_new_bairro_with_aggregate_only"]


@pytest.mark.parametrize("bad",[
    {"1":"Aldeota|Aldeota"},
    {"1":"Meireles","2":"Meireles"},
])
def test_roster_duplicate_bairro_fails_closed(bad):
    with pytest.raises(ValueError):
        roster_from_words(bad)


def test_actual_2026_praia_missing_from_list_does_not_become_zero_area(check):
    info=check["2026_Praia_de_Iracema_missing_list_but_2026_official_context"]
    assert info["claimed_AIS"]=="08"
    assert info["treat_as"]=="2026_DOCUMENT_TEXT_DISCREPANCY"
    assert "praia de iracema" in check["2026_not_listed"]
    assert check["2026_list_omission_area_km2"]>0


def test_readiness_does_not_derive_2027_labels_and_keeps_gates_closed():
    report=run(save=False)
    assert report["real_confirmed_cvli_change_episodes"]==0
    assert report["context_documents_automatically_promoted_to_regime"]==0
    assert report["holds_2027_unread"] is True
    assert report["operational_use_allowed"] is False
    assert report["audit"]["area_identity_certified"] is False
    assert len(report["blockers"])>=4


def test_full_documentary_report_is_idempotent_no_model_fitting():
    assert run(save=False)==run(save=False)
