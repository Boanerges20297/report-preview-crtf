"""R6.2 persistence is descriptive across repeated cutoffs, not proof."""
from scripts.r62_resumir_persistencia import analyze


def test_repeated_same_direction_consecutive_cutoffs_count_once():
    doc={"monthly_diagnostics":[
        {"as_of_exclusive":"2025-01-01",
         "candidate_change_details":[
             {"territory_id":"A01","direction":"candidate_upward_regime_break","bh_qvalue":.01}]},
        {"as_of_exclusive":"2025-02-01",
         "candidate_change_details":[
             {"territory_id":"A01","direction":"candidate_upward_regime_break","bh_qvalue":.04},
             {"territory_id":"A02","direction":"candidate_downward_regime_break","bh_qvalue":.09}]},
        {"as_of_exclusive":"2025-03-01",
         "candidate_change_details":[]},
        {"as_of_exclusive":"2025-04-01",
         "candidate_change_details":[
             {"territory_id":"A01","direction":"candidate_upward_regime_break","bh_qvalue":.02}]},
    ]}
    for month in doc["monthly_diagnostics"]:
        month["status_counts"]={}
    out=analyze(doc)
    assert out["total_candidate_flags"]==4
    assert out["unique_territory_direction_episodes"]==3
    assert out["episodes_with_same_direction_in_consecutive_months"]==1
    assert out["episode_lengths"]==[2,1,1]
    assert out["repeated_sequences"][0]["months"]==2


def test_opposite_direction_is_not_same_regime_episode():
    doc={"monthly_diagnostics":[
        {"as_of_exclusive":"2025-01-01","status_counts":{},
         "candidate_change_details":[
             {"territory_id":"A01","direction":"candidate_upward_regime_break","bh_qvalue":.04}]},
        {"as_of_exclusive":"2025-02-01","status_counts":{},
         "candidate_change_details":[
             {"territory_id":"A01","direction":"candidate_downward_regime_break","bh_qvalue":.05}]},
    ]}
    out=analyze(doc)
    assert out["episodes_with_same_direction_in_consecutive_months"]==0
    assert out["unique_territory_direction_episodes"]==2
