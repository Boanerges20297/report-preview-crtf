"""R6.11 administrative AIS version and independently adjudicated contexts."""
from datetime import date
import json
import pytest

from src.crtf.ais_version_audit import (
    LEGACY_TO_2026, AIS_NOMES,PUBLICATIONS,
    SOURCE_DISCREPANCIES,VERSIONS,
    make_audit,comparable,version_at,validate_registry)
from src.crtf.independent_episodes import (
    ExternalEvidence,IndependentReview,ContextEpisode,
    new_empty_ledger,validate_ledger,local_freeze_manifest)
from scripts.r611_regime_truth_geography_readiness import ROOT,run


def test_unique_codes_do_not_certify_same_area():
    assert validate_registry()
    assert len(LEGACY_TO_2026)==10
    assert set(LEGACY_TO_2026.values())==set(AIS_NOMES)
    assert len({v.version_id for v in VERSIONS})==3
    assert version_at("2023-01-01").version_id=="unverified-2023-legacy"
    assert version_at("2024-12-31").version_id.startswith("2024-2025")
    # The 2026 legal effective date is NOT established by Jan 1.
    with pytest.raises(ValueError,match="effective day unresolved"):
        version_at("2026-01-01")
    assert not comparable(start_date="2024-01-01",end_date="2025-01-01")
    assert not comparable(start_date="2025-02-01",end_date="2026-08-01",
                          has_contemporaneous_roster=True,
                          verified_geometry_crosswalk=True)


def test_documented_name_only_change_not_faction_or_geometry():
    issue=next(x for x in SOURCE_DISCREPANCIES
               if x["name"]=="DENDE_RACHEL_RENAME")
    assert issue["classification"]=="LEGALLY_VERIFIED_NAME_ALIAS_NOT_BOUNDARY_CHANGE"
    assert issue["safe_assignment"] is True
    assert "dende_rename_2023" in PUBLICATIONS
    assert sum(not x["safe_assignment"] for x in SOURCE_DISCREPANCIES)==3


def test_121_polygon_crosswalk_exploratory_and_three_source_conflicts():
    a=make_audit(ROOT)
    assert a["reference_geography_neighborhoods"]==121
    assert a["issue_counts"]=={
        "name_only_verified":1,"membership_source_conflicts":3}
    assert all(not x["membership_complete_verified"] for x in a["versions"])
    assert a["2023_2025_R69_R610_only_exploratory"]
    assert not a["can_use_2025_2026_crosscut_ais_as_ground_truth"]


def evidence(key,origin,*,cvli_target=False,model_derived=False):
    return ExternalEvidence(
        evidence_id=key,source_uri=f"https://example.org/{key}",
        origin_institution_id=origin,
        publication_date=date(2025,5,1),
        event_date_start=date(2025,3,1),
        event_date_end_exclusive=date(2025,4,1),
        type_of_evidence="independent_field_review",
        independent_of_crtf_models=not model_derived,
        relates_to_cvli_count_used_as_target=cvli_target,
        verified_publication=True,
    )


def review(k,*,blind=True):
    return IndependentReview(
        reviewer_key=k,decision="supports",
        documented_before_review=True,
        saw_crtf_predictions=not blind,
        reviewer_independent_of_model_development=True,
    )


def episode(*,docs=("one","two"),revs=("r1","r2"),geometry=True):
    return ContextEpisode(
        episode_id="synthetic-test-only",
        geography_version_id="geo-authoritative-version",
        scope_code="aggregate-citywide-demo",
        start=date(2025,3,10),end_exclusive=date(2025,3,20),
        evidence_ids=docs,
        reviews=tuple(review(r) for r in revs),
        geometry_mapping_documented=geometry,
    )


def test_external_independent_context_does_not_certify_cvli_regime():
    docs={"one":evidence("one","agencyA"),
          "two":evidence("two","agencyB")}
    validated=episode().audit(docs)
    assert validated["status"]=="ADJUDICATED_EXTERNAL_CONTEXT_ONLY"
    assert validated["cvli_regime_confirmed"] is False
    assert validated["has_independent_target_verification"] is False


@pytest.mark.parametrize("kind",[
    "source_not_independent","evidence_is_cvli_target",
    "duplicate_sources","duplicate_reviewer","unmapped_geo",
    "model_visible_to_reviewer","only_one_document",
    "only_one_reviewer"
])
def test_bad_episode_truth_fails_closed(kind):
    docs={"one":evidence("one","agencyA"),
          "two":evidence("two","agencyB")}
    candidate=episode()
    if kind=="source_not_independent":
        docs["two"]=evidence("two","agencyB",model_derived=True)
    if kind=="evidence_is_cvli_target":
        docs["two"]=evidence("two","agencyB",cvli_target=True)
    if kind=="duplicate_sources":
        docs["two"]=evidence("two","agencyA")
    if kind=="duplicate_reviewer":
        candidate=episode(revs=("r1","r1"))
    if kind=="unmapped_geo":
        candidate=episode(geometry=False)
    if kind=="model_visible_to_reviewer":
        candidate=ContextEpisode(
           episode_id="test",geography_version_id="version",
           scope_code="citywide",start=date(2025,3,10),
           end_exclusive=date(2025,3,20),
           evidence_ids=("one","two"),
           reviews=(review("r1",blind=False),review("r2")),
           geometry_mapping_documented=True,
        )
    if kind=="only_one_document":
        candidate=episode(docs=("one",))
    if kind=="only_one_reviewer":
        candidate=episode(revs=("r1",))
    with pytest.raises(ValueError):
        candidate.audit(docs)


def test_empty_real_ground_truth_ledger_does_not_generate_fake_labels():
    ledger=new_empty_ledger()
    assert validate_ledger(ledger)
    assert ledger["episodes"]==[]
    assert ledger["confirmed_cvli_regime_episodes"]==0
    assert ledger["r67_strong_serial_null_retained_candidates"]==0
    corrupt={**ledger,"confirmed_cvli_regime_episodes":1}
    with pytest.raises(ValueError):
        validate_ledger(corrupt)


def test_freeze_protocol_hash_reproducible_and_never_claims_preregistration():
    manifest=local_freeze_manifest()
    again=local_freeze_manifest()
    assert manifest==again
    assert len(manifest["fingerprint_sha256"])==64
    assert manifest["protocol"]["type"]=="PREPARATORY_PROTOCOL_NOT_PREREGISTERED_EXTERNALLY"
    assert manifest["protocol"]["2027_blind_holdout_not_accessed"]
    assert manifest["protocol"]["release_blocked"]


def test_readiness_report_is_fail_closed_and_reproducible():
    left=run(save=False)
    right=run(save=False)
    assert left==right
    assert left["number_independent_cvli_regime_labels"]==0
    assert not left["can_enable_screenshot_or_operational_alert"]
    assert not left["can_claim_2024_2025_out_of_time_tests_are_blind"]
    assert left["2027_holdout_accessed"] is False


def outcome_review(reviewer,*,onset=date(2027,3,1),saw=False):
    from src.crtf.independent_episodes import BlindOutcomeAdjudication
    return BlindOutcomeAdjudication(
        reviewer_key=reviewer,
        outcome_source_sha256="0"*64,
        onset=onset,
        end_exclusive=date(2027,4,1),
        saw_model_forecasts=saw,
        reviewer_was_model_developer=False,
        used_predefined_protocol=True,
    )


def test_blinded_future_cvli_can_label_an_outcome_without_causal_claim():
    from src.crtf.independent_episodes import adjudicate_blinded_cvli_outcome
    reviews=[outcome_review("reviewer_one"),outcome_review("reviewer_two")]
    label=adjudicate_blinded_cvli_outcome(
        reviews,locked_forecast_start="2027-02-01")
    assert label["blind_independent_model_adjudication"]
    assert not label["external_event_evidence_confirmed"]
    assert label["status"]=="BLIND_CVLI_OUTCOME_REFERENCE_NOT_EXTERNAL_CAUSAL_TRUTH"


@pytest.mark.parametrize("bad",("predictions_seen","same_reviewer",
                                "onset_disagrees","forecast_after_onset"))
def test_future_cvli_outcome_reference_fails_closed_on_unblinded_or_leaky(bad):
    from src.crtf.independent_episodes import adjudicate_blinded_cvli_outcome
    reviews=[outcome_review("one"),outcome_review("two")]
    date_locked="2027-02-01"
    if bad=="predictions_seen":
        reviews[1]=outcome_review("two",saw=True)
    elif bad=="same_reviewer":
        reviews[1]=outcome_review("one")
    elif bad=="onset_disagrees":
        reviews[1]=outcome_review("two",onset=date(2027,3,2))
    elif bad=="forecast_after_onset":
        date_locked="2027-03-10"
    with pytest.raises(ValueError):
        adjudicate_blinded_cvli_outcome(reviews,locked_forecast_start=date_locked)
