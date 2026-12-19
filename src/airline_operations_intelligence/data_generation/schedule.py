"""Synthetic flight schedule generation."""

from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import UTC, datetime, time, timedelta

from airline_operations_intelligence.data_generation.config import GenerationConfig
from airline_operations_intelligence.data_generation.models import Dataset, Record

DAY_START_HOUR = 5
MIN_TURNAROUND_MINUTES = 45
MAX_TURNAROUND_MINUTES = 65
MAX_DEPARTURE_JITTER_MINUTES = 18


@dataclass(frozen=True)
class ScheduleGenerationResult:
    """Generated schedule content plus explicit scheduling evidence."""

    dataset: Dataset
    warnings: tuple[str, ...]


def generate_schedule(config: GenerationConfig, rng: random.Random) -> ScheduleGenerationResult:
    """Generate one scheduled flight leg per row with non-overlapping aircraft assignments."""
    records: list[Record] = []
    warnings: list[str] = []
    route_pool = _weighted_routes(config)
    fleet = sorted(config.fleet, key=lambda aircraft: str(aircraft["aircraft_id"]))
    horizon_start = datetime.combine(config.settings.start_date, time(hour=DAY_START_HOUR), tzinfo=UTC)
    aircraft_available = {
        str(aircraft["aircraft_id"]): horizon_start + timedelta(minutes=(idx * 7) % 50)
        for idx, aircraft in enumerate(fleet)
    }
    if not fleet:
        warnings.append("Fleet is empty; no flights were scheduled.")
        return ScheduleGenerationResult(dataset=_empty_dataset(), warnings=tuple(warnings))

    sequence = 0
    for day_offset in range(config.settings.number_of_days):
        operating_date = config.settings.start_date + timedelta(days=day_offset)
        day_anchor = datetime.combine(operating_date, time(hour=DAY_START_HOUR), tzinfo=UTC)
        window_hours = config.settings.operating_window_hours
        day_deadline = day_anchor + timedelta(hours=window_hours) if window_hours is not None else None
        scheduled_today = 0
        while scheduled_today < config.settings.flights_per_day:
            aircraft_id, feasible_departure = _select_aircraft(fleet, aircraft_available, day_anchor)
            if day_deadline is not None and feasible_departure >= day_deadline:
                unscheduled = config.settings.flights_per_day - scheduled_today
                warnings.append(
                    "Insufficient fleet capacity on "
                    f"{operating_date.isoformat()}: could not schedule {unscheduled} of "
                    f"{config.settings.flights_per_day} requested flights within the "
                    f"{window_hours}-hour operating window "
                    "without overlapping aircraft assignments."
                )
                break

            sequence += 1
            scheduled_today += 1
            aircraft = config.fleet_map[aircraft_id]
            route = rng.choice(route_pool)
            aircraft_type = str(aircraft["aircraft_type"])
            block_minutes = int(str(route["scheduled_block_minutes"])) + rng.randint(-8, 12)
            scheduled_departure = feasible_departure + timedelta(minutes=rng.randint(0, MAX_DEPARTURE_JITTER_MINUTES))
            scheduled_arrival = scheduled_departure + timedelta(minutes=block_minutes)
            aircraft_available[aircraft_id] = scheduled_arrival + timedelta(
                minutes=MIN_TURNAROUND_MINUTES + rng.randint(0, MAX_TURNAROUND_MINUTES - MIN_TURNAROUND_MINUTES)
            )
            type_metadata = config.aircraft_types[aircraft_type]
            records.append(
                {
                    "flight_id": f"FLT-{operating_date:%Y%m%d}-{sequence:05d}",
                    "flight_number": f"{config.carriers[0]}{1000 + sequence % 8000}",
                    "operating_date": operating_date.isoformat(),
                    "scheduled_departure_utc": scheduled_departure.isoformat().replace("+00:00", "Z"),
                    "scheduled_arrival_utc": scheduled_arrival.isoformat().replace("+00:00", "Z"),
                    "origin_airport": str(route["origin"]),
                    "destination_airport": str(route["destination"]),
                    "route_id": str(route["route_id"]),
                    "aircraft_id": aircraft_id,
                    "aircraft_type": aircraft_type,
                    "seat_capacity": int(type_metadata["seat_capacity"]),
                    "scheduled_block_minutes": block_minutes,
                    "departure_terminal": f"T{1 + sequence % 3}",
                    "arrival_terminal": f"T{1 + (sequence + 1) % 3}",
                    "service_type": str(route.get("service_type", "scheduled")),
                    "schedule_status": "scheduled",
                }
            )

    return ScheduleGenerationResult(dataset=_dataset_from_records(records), warnings=tuple(warnings))


def _select_aircraft(
    fleet: list[dict[str, object]],
    aircraft_available: dict[str, datetime],
    day_anchor: datetime,
) -> tuple[str, datetime]:
    """Pick the fleet member that can depart earliest on the operating day."""
    best_aircraft_id = ""
    best_departure: datetime | None = None
    for aircraft in fleet:
        aircraft_id = str(aircraft["aircraft_id"])
        feasible = max(aircraft_available[aircraft_id], day_anchor)
        if best_departure is None or feasible < best_departure:
            best_departure = feasible
            best_aircraft_id = aircraft_id
        elif feasible == best_departure and aircraft_id < best_aircraft_id:
            best_aircraft_id = aircraft_id
    if best_departure is None:
        raise ValueError("Fleet must not be empty when selecting aircraft.")
    return best_aircraft_id, best_departure


def _weighted_routes(config: GenerationConfig) -> list[dict[str, object]]:
    routes: list[dict[str, object]] = []
    for route in config.routes:
        popularity = max(1, int(float(route["popularity"]) * 10))
        routes.extend([route] * popularity)
    return routes


def _dataset_from_records(records: list[Record]) -> Dataset:
    return Dataset(
        filename="flight_schedule.csv",
        file_format="csv",
        grain="one row per scheduled flight leg",
        primary_key="flight_id",
        foreign_keys={
            "origin_airport": "airports.code",
            "destination_airport": "airports.code",
            "aircraft_id": "fleet.aircraft_id",
            "route_id": "routes.route_id",
        },
        records=records,
        time_field="scheduled_departure_utc",
    )


def _empty_dataset() -> Dataset:
    return _dataset_from_records([])
