"""Configuration contract for ARTE product training."""

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class ARTEConfig:
    """Frozen product configuration for one ARTE training run.

    Defaults mirror the current qualification line where possible. The trainer
    stores the full configuration in every geometry snapshot so no geometry can
    exist without provenance.
    """

    k: int = 35
    critical_threshold: float = 0.75
    development_start_year: int = 2022
    development_end_year: int = 2024
    evaluation_year: int = 2025
    seed: int = 42
    kmeans_n_init: int = 20
    annealing_iterations: int = 500
    temperature_initial: float = 0.012
    temperature_final: float = 0.0005
    displacement_initial_km: float = 1.20
    displacement_final_km: float = 0.15
    weight_discrimination: float = 0.45
    weight_inertia: float = 0.25
    weight_stability: float = 0.30
    weight_temporal_mean: float = 0.60
    weight_temporal_floor: float = 0.40
    weight_support: float = 0.08
    weight_temporal_objective: float = 0.92
    largest_region_penalty: float = 0.25
    largest_region_soft_limit: float = 0.10
    minimum_region_events: int = 15

    def __post_init__(self):
        if self.k < 2:
            raise ValueError("k must be >= 2")
        if not 0.0 < self.critical_threshold <= 1.0:
            raise ValueError("critical_threshold must be in (0, 1]")
        if self.development_start_year > self.development_end_year:
            raise ValueError("development_start_year must be <= development_end_year")
        if self.evaluation_year <= self.development_end_year:
            raise ValueError("evaluation_year must be strictly after development years")
        if self.annealing_iterations < 1:
            raise ValueError("annealing_iterations must be >= 1")
        if self.temperature_initial <= 0 or self.temperature_final <= 0:
            raise ValueError("annealing temperatures must be positive")
        if self.displacement_initial_km <= 0 or self.displacement_final_km <= 0:
            raise ValueError("displacements must be positive")

    def to_dict(self) -> dict:
        return asdict(self)
