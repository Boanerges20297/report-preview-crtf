"""Multi-period research checks. No real records are sent or written."""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from scripts.avaliar_ga_walkforward import (
    CALENDAR,CHECKPOINTS,SEEDS,SOURCE,study,common_target_checkpoint,
)
from scripts.sspds.neighborhoods import official_bairros


def test_only_complete_quadrimesters_used():
    assert [x[0] for x in CALENDAR]==["2025B1","2025B2","2025B3","2026B1"]
    assert CHECKPOINTS==(14,30,60)
    assert SEEDS==(7,19,42)
    assert len({(s,e) for _,s,e in CALENDAR})==4


def test_common_future_target_identical_despite_different_geometries():
    names,ids,polygons,_=official_bairros()
    pts=np.array([list(s.representative_point().coords)[0] for s in polygons])
    # Synthetic incidents only, no original crime entries.
    data=pd.DataFrame([
        {"event_time":pd.Timestamp("2025-01-07"),
         "lon":pts[0,0],"lat":pts[0,1],"official_bairro":names[0]},
        {"event_time":pd.Timestamp("2025-01-22"),
         "lon":pts[1,0],"lat":pts[1,1],"official_bairro":names[1]},
        {"event_time":pd.Timestamp("2025-02-15"),
         "lon":pts[2,0],"lat":pts[2,1],"official_bairro":names[2]},
        {"event_time":pd.Timestamp("2025-04-11"),
         "lon":pts[2,0],"lat":pts[2,1],"official_bairro":names[2]},
    ])
    c1=pts[:35].copy()
    c2=pts[5:40].copy()
    a=common_target_checkpoint(data,names,pts,c1,"2025-01-01","2025-04-30",14)
    b=common_target_checkpoint(data,names,pts,c2,"2025-01-01","2025-04-30",14)
    assert a["future_events_total"]==b["future_events_total"]==3
    assert a["future_positive_bairros"]==b["future_positive_bairros"]==2
    assert a["observed_events_to_checkpoint"]==b["observed_events_to_checkpoint"]==1
    assert a["top_bairros_count"]==b["top_bairros_count"]==25
    assert a["prior90_bairro_volume"]==b["prior90_bairro_volume"]


@pytest.mark.skipif(not SOURCE.is_file(),reason="Sensitive local SSPDS source not mounted")
def test_replay_seed42_is_deterministic_and_does_not_mutate_inputs(tmp_path):
    input_hash=sha256(SOURCE.read_bytes()).hexdigest()
    target=tmp_path/"notwritten.json"
    first=study(seeds=(42,),save=False,output=target)
    again=study(seeds=(42,),save=False,output=target)
    assert first==again
    assert not target.exists()
    assert sha256(SOURCE.read_bytes()).hexdigest()==input_hash
    assert len(first["rows"])==4
    assert len(first["rows"][0]["checkpoint_results"])==3
    for r,(_,start,end) in zip(first["rows"],CALENDAR):
        assert pd.Timestamp(r["cutoff"]) < pd.Timestamp(start)
        for c in r["checkpoint_results"]:
            assert c["fixed"]["capture_future_events_top20pct"] is not None
            assert c["adaptive"]["capture_future_events_top20pct"] is not None
            assert c["future_cvli"]>=0


@pytest.mark.skipif(not SOURCE.is_file(),reason="Sensitive local SSPDS source not mounted")
def test_conservative_threshold_can_abstain_without_hindsight():
    result=study(seeds=(42,),ga_threshold=.03,save=False)
    assert result["summaries_by_seed"]["42"]["abstentions"]==4
    assert result["summaries_by_seed"]["42"]["proposed_updates_accepted"]==0
    assert result["summaries_by_seed"]["42"]["mean_capture_at20_fixed"]==result[
        "summaries_by_seed"]["42"]["mean_capture_at20_adaptive"]
