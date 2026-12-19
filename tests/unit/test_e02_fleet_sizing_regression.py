from __future__ import annotations

from airline_operations_intelligence.data_generation.config import load_generation_config
from airline_operations_intelligence.data_generation.randomness import make_rng
from airline_operations_intelligence.data_generation.schedule import generate_schedule


def test_development_profile_schedules_full_504_flight_demand() -> None:
    config = load_generation_config("configs/data_generation.yaml")
    assert config.settings.flights_per_day == 36
    assert len(config.fleet) == 12
    result = generate_schedule(config, make_rng(42, "fleet-regression"))
    requested = config.settings.number_of_days * config.settings.flights_per_day
    assert len(result.dataset.records) == requested
    assert sum(int(row["flights_unscheduled"]) for row in result.capacity_summary.records) == 0
