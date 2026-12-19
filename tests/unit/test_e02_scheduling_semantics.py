from __future__ import annotations

from datetime import datetime

from airline_operations_intelligence.data_generation.config import load_generation_config
from airline_operations_intelligence.data_generation.randomness import make_rng
from airline_operations_intelligence.data_generation.schedule import generate_schedule


def test_operating_date_matches_origin_local_departure_for_development() -> None:
    config = load_generation_config("configs/data_generation.yaml")
    result = generate_schedule(config, make_rng(config.settings.seed, "e02-semantics"))

    mismatches = 0
    for row in result.dataset.records:
        departure = datetime.fromisoformat(str(row["scheduled_departure_utc"]).replace("Z", "+00:00"))
        if departure.date().isoformat() != str(row["utc_departure_date"]):
            mismatches += 1
        if str(row["operating_date"]) != str(row["requested_operating_date"]):
            mismatches += 1

    assert mismatches == 0
    scheduled = len(result.dataset.records)
    requested = config.settings.number_of_days * config.settings.flights_per_day
    assert scheduled == requested, "Development profile should schedule full 504-flight demand with sized fleet"
    capacity = result.capacity_summary.records
    assert sum(int(row["flights_scheduled"]) for row in capacity) == scheduled
    assert sum(int(row["flights_requested"]) for row in capacity) == requested
    assert sum(int(row["flights_unscheduled"]) for row in capacity) == requested - scheduled


def test_ci_profile_has_zero_capacity_shortfall() -> None:
    config = load_generation_config("configs/data_generation_ci.yaml")
    result = generate_schedule(config, make_rng(config.settings.seed, "e02-ci"))

    assert not any("Insufficient" in warning for warning in result.warnings)
    assert len(result.dataset.records) == config.settings.number_of_days * config.settings.flights_per_day
