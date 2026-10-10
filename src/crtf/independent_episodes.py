"""CRTF R6.11 — independent context/episode adjudication contract.

The scientific endpoint 'CVLI regime transition' needs an external,
reproducible reference. Existing CRTF detections, GLR threshold
crossings or outcomes defined using same CVLI cannot stand in for
independent ground truth. Keep 2027 holdout unopened.

This module validates DOCUMENTED EXTERNAL CONTEXT episodes only.
Even two corroborated context documents DO NOT certify a CVLI regime
without further independently specified endpoint adjudication.
It stores no victim identity, area ranking or exact location.
"""
from __future__ import annotations
from datetime import datetime,date
from dataclasses import dataclass
from hashlib import sha256
from urllib.parse import urlparse
from pathlib import Path
import json

KINDS=frozenset({
  "contemporaneous_administrative_report",
  "independent_field_review",
  "publicly_audited_documentary_report",
})
DECISIONS=frozenset({"supports","disputes","inconclusive"})
BLOCKED_RELATED_SOURCE_KEYS=frozenset({
  "crtf","model_output","R6.2","R6.6","R6.7",
  "cvli_heuristic_growth","cvp_predictor","simulated",
})

@dataclass(frozen=True)
class ExternalEvidence:
    evidence_id:str
    source_uri:str
    origin_institution_id:str
    publication_date:date
    event_date_start:date
    event_date_end_exclusive:date
    type_of_evidence:str
    independent_of_crtf_models:bool
    relates_to_cvli_count_used_as_target:bool
    verified_publication:bool

    def validate(self):
        if not self.evidence_id.strip():
            raise ValueError("Evidence requires a stable ID")
        u=urlparse(self.source_uri)
        if u.scheme!="https" or not u.netloc:
            raise ValueError("Evidence needs retrievable https provenance")
        if (not self.origin_institution_id.strip() or
            self.type_of_evidence not in KINDS or
            self.event_date_end_exclusive<=self.event_date_start or
            self.publication_date<self.event_date_start or
            not self.independent_of_crtf_models or
            not self.verified_publication):
            raise ValueError("Evidence has weak provenance, type, or event dates")
        if self.relates_to_cvli_count_used_as_target:
            raise ValueError("Do not label independent events with target leakage")
        if any(block in self.evidence_id.casefold()
               for block in ("model_output","synthetic","cvp_feature")):
            raise ValueError("Model-generated evidence is not independent")
        return True


@dataclass(frozen=True)
class IndependentReview:
    reviewer_key:str
    decision:str
    documented_before_review:bool
    saw_crtf_predictions:bool
    reviewer_independent_of_model_development:bool

    def validate(self):
        if (not self.reviewer_key or self.decision not in DECISIONS or
            not self.documented_before_review or
            self.saw_crtf_predictions or
            not self.reviewer_independent_of_model_development):
            raise ValueError("Human adjudication must be blind to model outputs")
        return True


@dataclass(frozen=True)
class ContextEpisode:
    episode_id:str
    geography_version_id:str
    scope_code:str
    start:date
    end_exclusive:date
    evidence_ids:tuple[str,...]
    reviews:tuple[IndependentReview,...]
    # If a valid origin-specific crosswalk isn't available,
    # a context episode cannot be evaluated as geospatial truth.
    geometry_mapping_documented:bool

    def audit(self,evidences):
        if (not self.episode_id or
            self.end_exclusive<=self.start or
            not self.geography_version_id or
            not self.scope_code):
            raise ValueError("Ill-defined context episode")
        if not self.geometry_mapping_documented:
            raise ValueError("No safe spatial equivalence of episode geography")
        found=[]
        for k in self.evidence_ids:
            if k not in evidences:
                raise ValueError("Missing external evidence")
            src=evidences[k]
            src.validate()
            if src.event_date_end_exclusive<=self.start or src.event_date_start>=self.end_exclusive:
                raise ValueError("External evidence does not overlap episode period")
            found.append(src)
        if len(set(x.origin_institution_id for x in found))<2:
            raise ValueError("Two independent original sources required")
        if len(self.reviews)<2:
            raise ValueError("Two independent reviewers required")
        for review in self.reviews:review.validate()
        if len({r.reviewer_key for r in self.reviews})<2:
            raise ValueError("Duplicate reviewer")
        if any(r.decision!="supports" for r in self.reviews):
            raise ValueError("Disagreement or inconclusive review: no automatic certification")
        return {
           "episode_id":self.episode_id,
           "status":"ADJUDICATED_EXTERNAL_CONTEXT_ONLY",
           "cvli_regime_confirmed":False,
           "has_independent_target_verification":False,
           "causal_explanation_claimed":False,
        }


def new_empty_ledger():
    """No synthetic confirmations or seeded historical truth labels."""
    return {
        "schema":"crtf-r611-independent-external-context-ledger-v1",
        "status":"NO_INDEPENDENT_REAL_CVLI_REGIME_GROUND_TRUTH",
        "policy_version":"r611-v1-preliminary",
        "spatial_basis":"bairros_121_official_2019 plus dated AIS crosswalk only if verified",
        "episodes":[],
        "confirmed_cvli_regime_episodes":0,
        "externally_adjudicated_context_episodes":0,
        "legacy_r66_candidate_not_a_label":True,
        "r67_strong_serial_null_retained_candidates":0,
        "no_true_onset_durations_yet":True,
        "requires_independent_source_for_real_change_regime":True,
        "model_emitted_candidates_or_heuristics_cannot_be_evidence":True,
        "two_blind_independent_reviewers_required":True,
        "2027_prospective_holdout_not_opened":True,
    }


def validate_ledger(ledger):
    if ledger.get("schema")!="crtf-r611-independent-external-context-ledger-v1":
        raise ValueError("Unrecognized ledger")
    if not isinstance(ledger.get("episodes"),list):
        raise ValueError("Episodes must be a structured list")
    if ledger.get("status")=="NO_INDEPENDENT_REAL_CVLI_REGIME_GROUND_TRUTH":
        if ledger.get("episodes") or ledger.get("confirmed_cvli_regime_episodes")!=0:
            raise ValueError("False confirmation in an empty ledger")
    if ledger.get("confirmed_cvli_regime_episodes",0)>len(ledger["episodes"]):
        raise ValueError("Count of confirmed regimes exceeds evidence")
    if any(item.get("cvli_regime_confirmed") for item in ledger["episodes"]
           if isinstance(item,dict)):
        raise ValueError("Human context evidence does not prove CVLI regime")
    return True


def local_freeze_manifest(*,protocol_id="R611_PROSPECTIVE_V0",root=None):
    """Pre-specification draft only; Git commit is not external timestamp.

    No data about the future evaluation cohort are read here.
    """
    protocol={
       "protocol_id":protocol_id,
       "type":"PREPARATORY_PROTOCOL_NOT_PREREGISTERED_EXTERNALLY",
       "target":"independently adjudicated sustained CVLI-regime transitions",
       "geographic_unit":"official versioned bairros 121 or dated geometry crosswalk",
       "requires_external_spatial_truth_not_model_cvli_proxy":True,
       "forecast_horizon_days":[14,30,60],
       "prediction_made_as_of_start_of_future_window":True,
       "primary_ranking_metric":"PR-AUC of independently annotated future onsets if positives exist",
       "co_primary_quality_metrics":["recall_within_window","false_alerts_per_territory_year",
              "lead_days_with_confidence_interval","abstention_coverage"],
       "secondary_count_forecast_metric":"Poisson_deviance_compared_on_same_cutoffs",
       "baseline":"historical-CVLI-only temporal baseline, no CVP",
       "comparators":["CVP city","CVP own-area","CVP neighbors"],
       "predeclared_primary_exposure_window_days":30,
       "no_posthoc_selection_from_2024_2025":True,
       "needs_external_authoritative_truth":True,
       "needs_date_versioned_AIS_crosswalk":True,
       "critical_release_gates":["two_blind_reviewers","independent_sources",
              "outcome_label_provenance","no_temporal_leakage",
              "spatial_equivalence","multiplicity_control","prospective_external_holdout"],
       "2024_2025_inspected_not_confirmatory":True,
       "2026_administrative_geography_not_automatically_comparable":True,
       "2027_blind_holdout_not_accessed":True,
       "release_blocked":True,
    }
    serialized=json.dumps(protocol,ensure_ascii=False,sort_keys=True,separators=(",",":"))
    return {"protocol":protocol,"fingerprint_sha256":sha256(serialized.encode("utf8")).hexdigest(),
            "fingerprint_method":"UTF-8 canonical sorted JSON, not an external timestamp"}


@dataclass(frozen=True)
class BlindOutcomeAdjudication:
    """Outcome-based review, independently conducted from CRTF predictions.

    Evaluating future CVLI with future CVLI is normal in a forecast;
    it is NOT an exogenous cause or independent statistical sample.
    """
    reviewer_key:str
    outcome_source_sha256:str
    onset:date
    end_exclusive:date
    saw_model_forecasts:bool
    reviewer_was_model_developer:bool
    used_predefined_protocol:bool

    def validate(self):
        if (not self.reviewer_key or len(self.outcome_source_sha256)!=64 or
            self.end_exclusive<=self.onset or
            self.saw_model_forecasts or
            self.reviewer_was_model_developer or
            not self.used_predefined_protocol):
            raise ValueError("Outcome review not blind, dated, or authenticated")
        return True


def adjudicate_blinded_cvli_outcome(reviews,*,locked_forecast_start):
    """A MODEL-INDEPENDENT LABEL, not EXTERNAL/CAUSAL regime truth.

    Reviewers use outcome records only, with a predeclared reference
    rule; their independent agreement cannot certify a mechanism
    or eliminate retrospective selection of the source period.
    """
    if len(reviews)<2:
        raise ValueError("Two blind outcome readers required")
    for review in reviews:
        review.validate()
    if len({r.reviewer_key for r in reviews})!=len(reviews):
        raise ValueError("Duplicate reviewer")
    if len({r.outcome_source_sha256 for r in reviews})!=1:
        raise ValueError("No consistent exact CVLI outcome source snapshot")
    if len({(r.onset,r.end_exclusive) for r in reviews})!=1:
        raise ValueError("Conflicting onset/end adjudications")
    forecast_start=date.fromisoformat(locked_forecast_start) if isinstance(
        locked_forecast_start,str) else locked_forecast_start
    if reviews[0].onset<forecast_start:
        raise ValueError("Cannot retro-label past event as future predicted onset")
    return {
       "status":"BLIND_CVLI_OUTCOME_REFERENCE_NOT_EXTERNAL_CAUSAL_TRUTH",
       "blind_independent_model_adjudication":True,
       "external_event_evidence_confirmed":False,
       "does_not_validate_faction_mechanism":True,
       "documented_regime_requires_separate_construct_validity_review":True,
    }
