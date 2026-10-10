"""Territorial representation contract for CRTF.

The academic object G: Omega -> {1, ..., K} is represented in the product by
an explicit mapping from an event/point identifier to a territory identifier.
The first product slice keeps the contract deliberately simple and auditable.
"""

from dataclasses import dataclass
from typing import Mapping


@dataclass(frozen=True)
class TerritoryRepresentation:
    """Explicit territorial representation used by CRTF computations."""

    name: str
    assignments: Mapping[str, str]

    @property
    def territory_ids(self) -> tuple[str, ...]:
        return tuple(sorted(set(self.assignments.values())))

    @property
    def k(self) -> int:
        return len(self.territory_ids)

    def territory_for(self, point_id: str) -> str:
        try:
            return self.assignments[str(point_id)]
        except KeyError as exc:
            raise KeyError(f"Point '{point_id}' is not assigned in representation '{self.name}'.") from exc

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "k": self.k,
            "territory_ids": list(self.territory_ids),
        }
