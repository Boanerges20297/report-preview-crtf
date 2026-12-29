"""R6.16: Belém nonlethal provenance and single-classifier temporal leakage gates."""
import numpy as np
import pandas as pd
import pytest
from scripts import r616_belem_crime_type_gate as gate
from scripts import r616_belem_city_cvp_pilot as pilot


@pytest.fixture(scope="module")
def annual_audit():
    return gate.main(save=False)


@pytest.fixture(scope="module")
def source():
    return pilot.source_data()


@pytest.fixture(scope="module")
def panel(source):
    cvli,cvp,integrity=source
    return pilot.make_panel(cvli,cvp)


@pytest.fixture(scope="module")
def evals():
    return pilot.run(save=False)


def test_official_cvp_full_months_conserve_city_denominator():
    x=gate.official_monthly_cvp()
    assert len(x)==36
    assert {y:sum(c for mon,c in x.items() if mon[:4]==str(y))
            for y in (2023,2024,2025)}=={
            2023:29121,2024:25085,2025:19033}


def test_city_mirror_missing_cvp_in_every_month(annual_audit):
    assert annual_audit["nonlethal_types_detected"]==51
    assert annual_audit["nonlethal_types_with_all_36_months_of_some_source_rows"]==6
    assert annual_audit["nonlethal_types_with_official_proven_complete_month_bairro_count"]==0
    assert annual_audit["B1_neighborhood_nonlethal_model_authorized"] is False
    assert annual_audit["forbid_missing_as_zero_for_mirror_types"] is True
    for yr in ("2023","2024","2025"):
        assert annual_audit["cvp_year_audit"][yr]["months_mirror_raw_below_official"]==12
        assert annual_audit["cvp_year_audit"][yr]["months_mirror_raw_above_official"]==0
    assert annual_audit["geography"]["official_reference_bairros"]==121


def test_maria_da_penha_missing_year_not_a_2024_true_zero(annual_audit):
    category=next(x for x in annual_audit["nonlethal_type_rows"]
                  if "MARIA DA PENHA" in x["nature"] and
                  x["source_rows_by_year"]["2025"]==10565)
    assert category["source_rows_by_year"]=={"2023":14,"2024":0,"2025":10565}
    assert not category["bairro_month_no_record_is_valid_zero"]
    assert category["feature_status"]=="NOT_ADMITTED_UNVERIFIED_CATEGORY_COMPLETENESS"


def test_binary_admission_requires_four_independent_checks():
    all_yes={"spatial_verified":True,
      "category_official_verified":True,
      "monthly_denominator_verified":True,
      "documented_same_definition":True}
    assert gate.gate_eligibility(**all_yes)
    for item in all_yes:
        candidate=all_yes|{item:False}
        assert not gate.gate_eligibility(**candidate)


def test_cvli_full_verified_bairro_denominator_and_cvp_city_only(source):
    cvli,cvp,integrity=source
    assert cvli.shape==(36,121)
    assert cvp.shape==(36,)
    assert integrity["city_cvli_by_year"]=={"2023":738,"2024":834,"2025":743}
    assert integrity["city_cvp_by_year"]=={
      "2023":29121,"2024":25085,"2025":19033}
    assert cvli.min()>=0
    assert cvp.min()>0


def test_b0_features_are_exact_prefix_of_b1_and_no_geographic_cvp(panel):
    x,y,meta=panel
    a=x[pilot.ARMS[0]]
    b=x[pilot.ARMS[1]]
    assert a.shape[0]==b.shape[0]==len(y)==len(meta)
    assert a.shape[1]==8 and b.shape[1]==11
    np.testing.assert_array_equal(a,b[:,:8])
    # Municipal CVP is the exact SAME signal for all 121 bairros in a month.
    for mon in meta.month.unique():
        vals=b[meta.month==mon,-3:]
        assert vals.shape[0]==121
        np.testing.assert_array_equal(vals,np.repeat(vals[:1],121,axis=0))


def test_target_month_not_used_in_features(source):
    cvli,cvp,_=source
    a,y,meta=pilot.make_panel(cvli,cvp)
    mon="2024-06"
    idx=(meta.month==mon).to_numpy()
    cvli_future=cvli.copy()
    cvp_future=cvp.copy()
    # June 2024 is month index 17 (Jan 2023 is zero).
    target_ind=pilot.PERIODS.get_loc(pd.Period(mon))
    cvli_future[target_ind:,2]+=90
    cvp_future[target_ind:]+=900
    b,y_changed,m=pilot.make_panel(cvli_future,cvp_future)
    for arm in pilot.ARMS:
        np.testing.assert_array_equal(a[arm][idx],b[arm][idx])
    assert not np.array_equal(y[idx],y_changed[idx])


def test_train_test_temporally_separate_for_both_years(panel):
    x,y,meta=panel
    for year in (2024,2025):
        train=(meta.year<year)
        test=(meta.year==year)
        assert train.sum()>0 and test.sum()==121*12
        assert meta.loc[train,"month"].max()<meta.loc[test,"month"].min()
        assert set(y[train])=={0,1}
        assert set(y[test])=={0,1}


def test_yearly_results_do_not_claim_cvp_gain(evals):
    assert evals["status"]=="RETROSPECTIVE_ALREADY_INSPECTED_YEARS_NOT_BLIND"
    assert evals["no_CVP_ais_to_bairro_distribution"]
    assert evals["no_area_rankings_or_predictions_exported"]
    assert evals["no_2026_or_2027_data_read"]
    assert evals["deployment_allowed"] is False
    for yr in ("2024","2025"):
        entry=evals["year_results"][yr]
        assert entry["test_bairro_months"]==1452
        assert entry["delta_PR_AUC_B1_minus_B0"]<0
        for arm in ("B0","B1"):
            assert entry[arm]["pr_auc_average_precision"]>entry[arm]["prevalence"]


def test_2025_city_indicator_cannot_claim_independent_bairro_prediction(evals):
    assert evals["protocol"]["municipal_CVP_features_identical_to_all_bairros_of_same_month"]
    assert evals["protocol"]["nonlethal_bairro_source_used"] is False
    assert evals["protocol"]["year_2024_2025_previously_explored"]
