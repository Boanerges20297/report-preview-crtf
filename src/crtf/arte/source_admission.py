"""Fail-closed provenance labels before ARTE fit or live geometry synchronization.

The normal official SSPDS-provenanced staging CSV has no explicit level
column yet. This safety check rejects files that *do* carry an explicit
noncanonical/unknown level; it is not a universal source authenticator.
A research candidate with matched public aggregate counts is NOT by itself
an individually verified SSPDS source.
"""
from __future__ import annotations

import pandas as pd


CANONICAL_PROVENANCE = frozenset({"SSPDS_JSON_VERIFIED"})


def assert_eligible_geo_source(frame: pd.DataFrame) -> None:
    """Refuse labeled noncanonical or mixed-provenance sources.

    Omission of the column is accepted for existing verified pipeline
    compatibility but MUST NOT be interpreted as proof of provenance.
    """
    if "nivel_proveniencia" not in frame:
        return
    labels = frame["nivel_proveniencia"].astype("string").str.strip()
    if labels.isna().any() or not labels.isin(CANONICAL_PROVENANCE).all():
        raise ValueError(
            "ARTE source has unverified or mixed nivel_proveniencia; "
            "an aggregate-reconciled 2022 candidate is research-only, "
            "not eligible for canonical geometry/prediction."
        )
