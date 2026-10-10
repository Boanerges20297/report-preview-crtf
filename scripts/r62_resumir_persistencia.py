"""Aggregate-only evidence persistence: distinguish repeated flags from unique breaks."""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

PATH=Path(__file__).resolve().parents[1]/"data/runtime/research/r62_observed_break_trend.json"


def analyze(doc):
    timeline=doc["monthly_diagnostics"]
    episodes=[]
    all_events=[]
    for idx,month in enumerate(timeline):
        for row in month["candidate_change_details"]:
            all_events.append((idx,month["as_of_exclusive"],row["territory_id"],
                               row["direction"],row["bh_qvalue"]))
    grouped=defaultdict(list)
    for idx,date,territory,direction,q in all_events:
        grouped[(territory,direction)].append((idx,date,q))
    for (territory,direction),observations in grouped.items():
        current=[]
        for item in observations:
            if current and item[0]>current[-1][0]+1:
                episodes.append((territory,direction,current))
                current=[]
            current.append(item)
        if current:
            episodes.append((territory,direction,current))
    persistent=[e for e in episodes if len(e[2])>=2]
    return {
        "total_cutoffs":len(timeline),
        "total_candidate_flags":len(all_events),
        "unique_territory_direction_episodes":len(episodes),
        "episodes_with_same_direction_in_consecutive_months":len(persistent),
        "episode_lengths":[len(x[2]) for x in episodes],
        "repeated_sequences":[{
            "anonymized_territory":x[0],
            "direction":x[1],
            "from":x[2][0][1],
            "to":x[2][-1][1],
            "months":len(x[2]),
            "worst_bh_qvalue":max(item[2] for item in x[2]),
        } for x in persistent],
        "unique_months_with_any_screen":sum(bool(x["status_counts"].get("upward_trend_screen",0) or x["status_counts"].get("downward_trend_screen",0)) for x in timeline),
    }


if __name__=="__main__":
    document=json.loads(PATH.read_text(encoding="utf8"))
    print(json.dumps(analyze(document),ensure_ascii=False,indent=2))
