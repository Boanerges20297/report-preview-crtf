"""State derivation engine for the CRTF product layer.

Product contract v1:
counts -> relative percentile rank -> criticality -> regime state.

The percentile implementation mirrors an average-tie percentile rank:
rank(value) / N, where tied observations share the average ordinal rank.
This keeps the product behavior explicit and independently testable.
"""

from collections import defaultdict
from typing import Mapping

from .domain import RegimeState, TerritoryState


class StateEngine:
    """Derive CRTF territorial states from relative ranks or raw counts."""

    def __init__(self, critical_threshold: float = 0.75):
        threshold = float(critical_threshold)
        if not 0.0 < threshold <= 1.0:
            raise ValueError("critical_threshold must be in (0, 1].")
        self.critical_threshold = threshold

    @staticmethod
    def _validate_rank(rank: float, field_name: str) -> float:
        value = float(rank)
        if not 0.0 <= value <= 1.0:
            raise ValueError(f"{field_name} must be between 0 and 1.")
        return value

    def state_from_ranks(
        self,
        territory_id: str,
        previous_rank: float,
        current_rank: float,
    ) -> TerritoryState:
        """Derive one territorial state from two observable percentile ranks."""

        previous_rank = self._validate_rank(previous_rank, "previous_rank")
        current_rank = self._validate_rank(current_rank, "current_rank")

        previous_critical = previous_rank >= self.critical_threshold
        current_critical = current_rank >= self.critical_threshold
        state = RegimeState.from_criticality(previous_critical, current_critical)

        return TerritoryState(
            territory_id=str(territory_id),
            previous_rank=previous_rank,
            current_rank=current_rank,
            threshold=self.critical_threshold,
            previous_critical=previous_critical,
            current_critical=current_critical,
            state=state,
        )

    @staticmethod
    def percentile_ranks(values: Mapping[str, float]) -> dict[str, float]:
        """Return average-tie percentile ranks in the interval (0, 1]."""

        if not values:
            return {}

        normalized = {str(key): float(value) for key, value in values.items()}
        grouped: dict[float, list[str]] = defaultdict(list)
        for key, value in normalized.items():
            grouped[value].append(key)

        n = len(normalized)
        result: dict[str, float] = {}
        ordinal_start = 1

        for value in sorted(grouped):
            keys = grouped[value]
            ordinal_end = ordinal_start + len(keys) - 1
            average_ordinal = (ordinal_start + ordinal_end) / 2.0
            percentile = average_ordinal / n
            for key in keys:
                result[key] = percentile
            ordinal_start = ordinal_end + 1

        return result

    def states_from_counts(
        self,
        previous_counts: Mapping[str, float],
        current_counts: Mapping[str, float],
    ) -> list[TerritoryState]:
        """Derive CRTF states for all territories shared by two periods.

        The territorial universe must be identical in both periods. Silent
        dropping of territories is forbidden because it would change the
        relative ranks and therefore the state definition.
        """

        previous_ids = {str(key) for key in previous_counts}
        current_ids = {str(key) for key in current_counts}
        if previous_ids != current_ids:
            missing_current = sorted(previous_ids - current_ids)
            missing_previous = sorted(current_ids - previous_ids)
            raise ValueError(
                "Territory sets must match between periods. "
                f"missing_current={missing_current}; missing_previous={missing_previous}"
            )

        previous_ranks = self.percentile_ranks(previous_counts)
        current_ranks = self.percentile_ranks(current_counts)

        return [
            self.state_from_ranks(
                territory_id=territory_id,
                previous_rank=previous_ranks[territory_id],
                current_rank=current_ranks[territory_id],
            )
            for territory_id in sorted(previous_ids)
        ]
