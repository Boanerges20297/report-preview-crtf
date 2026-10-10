"""Core domain objects for the CRTF product layer."""

from dataclasses import dataclass
from enum import Enum


class RegimeState(str, Enum):
    """Four-state territorial regime contract used by CRTF."""

    BASELINE = "baseline"          # (0, 0)
    HEATING = "heating"            # (0, 1)
    CONSOLIDATED = "consolidated"  # (1, 1)
    COOLING = "cooling"            # (1, 0)

    @classmethod
    def from_criticality(cls, previous_critical: bool, current_critical: bool) -> "RegimeState":
        mapping = {
            (False, False): cls.BASELINE,
            (False, True): cls.HEATING,
            (True, True): cls.CONSOLIDATED,
            (True, False): cls.COOLING,
        }
        return mapping[(bool(previous_critical), bool(current_critical))]


@dataclass(frozen=True)
class TerritoryState:
    """Observable CRTF state for one territory in one evaluation window."""

    territory_id: str
    previous_rank: float
    current_rank: float
    threshold: float
    previous_critical: bool
    current_critical: bool
    state: RegimeState

    def to_dict(self) -> dict:
        return {
            "territory_id": self.territory_id,
            "previous_rank": self.previous_rank,
            "current_rank": self.current_rank,
            "threshold": self.threshold,
            "previous_critical": self.previous_critical,
            "current_critical": self.current_critical,
            "state": self.state.value,
        }
