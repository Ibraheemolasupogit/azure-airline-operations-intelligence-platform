from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pytest

from airline_operations_intelligence.data_generation.config import load_generation_config, with_overrides
from airline_operations_intelligence.data_generation.models import Dataset
from airline_operations_intelligence.data_generation.randomness import make_rng
from airline_operations_intelligence.data_generation.schedule import generate_schedule
from airline_operations_intelligence.validation.config import load_validation_config
from airline_operations_intelligence.validation.config import with_overrides as with_validation_overrides
from airline_operations_intelligence.validation.pipeline import validate_data


def test_development_schedule_avoids_aircraft_overlaps() -> None:
    config = load_generation_config("configs/data_generation.yaml")
    result = generate_schedule(config, make_rng(config.settings.seed, "development-schedule"))

    _assert_capacity_reconciles(config, result)
    _assert_no_aircraft_overlap(result.dataset)


def test_schedule_is_reproducible_for_development_profile() -> None:
    config = load_generation_config("configs/data_generation.yaml")
    first = generate_schedule(config, make_rng(config.settings.seed, "development-schedule"))
    second = generate_schedule(config, make_rng(config.settings.seed, "development-schedule"))

    assert first.dataset.records == second.dataset.records
    assert first.warnings == second.warnings


def test_insufficient_fleet_capacity_is_reported_explicitly() -> None:
    config = load_generation_config("configs/data_generation_ci.yaml")
    constrained = with_overrides(
        config,
        number_of_days=1,
        flights_per_day=30,
        fleet=[{"aircraft_id": "SYN-A320-001", "aircraft_type": "A320", "base_airport": "LHR"}],
        operating_window_hours=24,
    )
    result = generate_schedule(constrained, make_rng(constrained.settings.seed, "capacity-test"))

    assert len(result.dataset.records) < constrained.settings.flights_per_day
    assert any("Insufficient fleet or network capacity" in warning for warning in result.warnings)
    _assert_no_aircraft_overlap(result.dataset)


def test_ci_profile_schedule_remains_compatible() -> None:
    config = load_generation_config("configs/data_generation_ci.yaml")
    result = generate_schedule(config, make_rng(config.settings.seed, "ci-schedule"))

    assert not result.warnings
    _assert_capacity_reconciles(config, result)
    _assert_no_aircraft_overlap(result.dataset)


def test_development_profile_generation_and_validation_pass(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    config = load_generation_config(_repo_root() / "configs/data_generation.yaml")
    validation_config = load_validation_config(_repo_root() / "configs/validation.yaml")

    from airline_operations_intelligence.data_generation.orchestrator import generate_data

    generation = generate_data(
        with_overrides(config, output_root=Path("data/raw"), overwrite=True),
        run_id="development-regression",
    )
    validation = validate_data(
        source_run_dir=generation.run_dir,
        config=with_validation_overrides(validation_config, overwrite=True),
        validation_run_id="development-regression",
    )

    assert validation.overall_status == "passed"
    assert validation.row_counts["flight_schedule.csv"]["quarantined"] == 0


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _assert_capacity_reconciles(config, result) -> None:
    requested = config.settings.number_of_days * config.settings.flights_per_day
    scheduled = len(result.dataset.records)
    unscheduled = sum(int(row["flights_unscheduled"]) for row in result.capacity_summary.records)
    assert scheduled + unscheduled == requested


def _assert_no_aircraft_overlap(schedule: Dataset) -> None:
    by_aircraft: dict[str, list[dict[str, object]]] = {}
    for row in schedule.records:
        by_aircraft.setdefault(str(row["aircraft_id"]), []).append(row)
    for aircraft_rows in by_aircraft.values():
        previous_arrival: datetime | None = None
        for row in sorted(aircraft_rows, key=lambda item: str(item["scheduled_departure_utc"])):
            departure = datetime.fromisoformat(str(row["scheduled_departure_utc"]).replace("Z", "+00:00"))
            arrival = datetime.fromisoformat(str(row["scheduled_arrival_utc"]).replace("Z", "+00:00"))
            if previous_arrival is not None:
                assert departure >= previous_arrival
            previous_arrival = arrival
