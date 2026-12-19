"""Synthetic flight schedule generation with timezone-aware operating-day semantics."""

from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta

from airline_operations_intelligence.data_generation.airport_time import (
    DAY_START_HOUR_LOCAL,
    airport_timezone,
    format_local_timestamp,
    local_operating_window_utc,
    origin_local_departure_date,
)
from airline_operations_intelligence.data_generation.config import GenerationConfig
from airline_operations_intelligence.data_generation.models import Dataset, Record

MIN_TURNAROUND_MINUTES = 45
MAX_TURNAROUND_MINUTES = 65
MAX_DEPARTURE_JITTER_MINUTES = 18


@dataclass
class _AircraftState:
    location_airport: str
    available_utc: datetime


@dataclass(frozen=True)
class ScheduleGenerationResult:
    """Generated schedule content plus explicit scheduling evidence."""

    dataset: Dataset
    capacity_summary: Dataset
    warnings: tuple[str, ...] = ()


def generate_schedule(config: GenerationConfig, rng: random.Random) -> ScheduleGenerationResult:
    """Generate flight legs with rotation continuity and origin-local operating dates."""
    records: list[Record] = []
    capacity_rows: list[Record] = []
    warnings: list[str] = []
    routes_by_origin: dict[str, list[dict[str, object]]] = {}
    for route in config.routes:
        origin = str(route["origin"])
        routes_by_origin.setdefault(origin, []).append(route)

    fleet = sorted(config.fleet, key=lambda aircraft: str(aircraft["aircraft_id"]))
    horizon_start = datetime.combine(config.settings.start_date, time(hour=DAY_START_HOUR_LOCAL), tzinfo=UTC)
    aircraft_state: dict[str, _AircraftState] = {
        str(aircraft["aircraft_id"]): _AircraftState(
            location_airport=str(aircraft["base_airport"]),
            available_utc=horizon_start + timedelta(minutes=(idx * 7) % 50),
        )
        for idx, aircraft in enumerate(fleet)
    }
    if not fleet:
        warnings.append("Fleet is empty; no flights were scheduled.")
        empty = _empty_dataset()
        return ScheduleGenerationResult(
            dataset=empty,
            capacity_summary=_capacity_dataset(capacity_rows),
            warnings=tuple(warnings),
        )

    sequence = 0
    total_requested = 0
    total_scheduled = 0
    total_unscheduled = 0
    window_hours = config.settings.operating_window_hours

    for day_offset in range(config.settings.number_of_days):
        operating_date = config.settings.start_date + timedelta(days=day_offset)
        scheduled_today = 0
        unscheduled_today = 0
        requested_today = config.settings.flights_per_day
        total_requested += requested_today

        for _ in range(requested_today):
            candidate = _best_feasible_assignment(
                config=config,
                fleet=fleet,
                aircraft_state=aircraft_state,
                routes_by_origin=routes_by_origin,
                operating_date=operating_date,
                window_hours=window_hours,
                rng=rng,
            )
            if candidate is None:
                unscheduled_today += 1
                total_unscheduled += 1
                continue

            sequence += 1
            scheduled_today += 1
            total_scheduled += 1
            aircraft_id, route, scheduled_departure, block_minutes = candidate
            aircraft = config.fleet_map[aircraft_id]
            destination = str(route["destination"])
            origin = str(route["origin"])
            origin_tz = airport_timezone(config.airports, origin)
            destination_tz = airport_timezone(config.airports, destination)
            scheduled_arrival = scheduled_departure + timedelta(minutes=block_minutes)
            turnaround = MIN_TURNAROUND_MINUTES + rng.randint(0, MAX_TURNAROUND_MINUTES - MIN_TURNAROUND_MINUTES)
            aircraft_state[aircraft_id] = _AircraftState(
                location_airport=destination,
                available_utc=scheduled_arrival + timedelta(minutes=turnaround),
            )
            local_operating_date = origin_local_departure_date(scheduled_departure, origin_tz)
            aircraft_type = str(aircraft["aircraft_type"])
            type_metadata = config.aircraft_types[aircraft_type]
            records.append(
                {
                    "flight_id": f"FLT-{operating_date:%Y%m%d}-{sequence:05d}",
                    "flight_number": f"{config.carriers[0]}{1000 + sequence % 8000}",
                    "operating_date": local_operating_date.isoformat(),
                    "utc_departure_date": scheduled_departure.astimezone(UTC).date().isoformat(),
                    "scheduled_departure_utc": scheduled_departure.astimezone(UTC).isoformat().replace("+00:00", "Z"),
                    "scheduled_arrival_utc": scheduled_arrival.astimezone(UTC).isoformat().replace("+00:00", "Z"),
                    "scheduled_departure_local": format_local_timestamp(scheduled_departure, origin_tz),
                    "scheduled_arrival_local": format_local_timestamp(scheduled_arrival, destination_tz),
                    "origin_timezone": str(origin_tz.key),
                    "destination_timezone": str(destination_tz.key),
                    "origin_airport": origin,
                    "destination_airport": destination,
                    "route_id": str(route["route_id"]),
                    "aircraft_id": aircraft_id,
                    "aircraft_type": aircraft_type,
                    "seat_capacity": int(type_metadata["seat_capacity"]),
                    "scheduled_block_minutes": block_minutes,
                    "departure_terminal": f"T{1 + sequence % 3}",
                    "arrival_terminal": f"T{1 + (sequence + 1) % 3}",
                    "service_type": str(route.get("service_type", "scheduled")),
                    "schedule_status": "scheduled",
                    "requested_operating_date": operating_date.isoformat(),
                }
            )
            if local_operating_date != operating_date:
                warnings.append(
                    f"Internal consistency: flight {sequence} requested for {operating_date} "
                    f"but origin-local operating date is {local_operating_date}."
                )

        if unscheduled_today:
            warnings.append(
                f"Insufficient fleet or network capacity on {operating_date.isoformat()}: "
                f"could not schedule {unscheduled_today} of {requested_today} requested flights "
                "within origin-local operating windows without overlapping aircraft assignments "
                "or violating aircraft location continuity."
            )
        capacity_rows.append(
            {
                "operating_date": operating_date.isoformat(),
                "flights_requested": requested_today,
                "flights_scheduled": scheduled_today,
                "flights_unscheduled": unscheduled_today,
                "fleet_size": len(fleet),
                "operating_window_hours": window_hours if window_hours is not None else 24,
            }
        )

    if total_unscheduled:
        warnings.insert(
            0,
            f"Schedule capacity summary: {total_scheduled} scheduled, {total_unscheduled} unscheduled, "
            f"{total_requested} requested across {config.settings.number_of_days} operating days.",
        )

    return ScheduleGenerationResult(
        dataset=_dataset_from_records(records),
        capacity_summary=_capacity_dataset(capacity_rows),
        warnings=tuple(warnings),
    )


def _best_feasible_assignment(
    *,
    config: GenerationConfig,
    fleet: list[dict[str, object]],
    aircraft_state: dict[str, _AircraftState],
    routes_by_origin: dict[str, list[dict[str, object]]],
    operating_date: date,
    window_hours: int | None,
    rng: random.Random,
) -> tuple[str, dict[str, object], datetime, int] | None:
    """Pick the earliest feasible aircraft, route, and departure for one flight request."""
    best: tuple[datetime, str, dict[str, object], int] | None = None
    for aircraft in fleet:
        aircraft_id = str(aircraft["aircraft_id"])
        state = aircraft_state[aircraft_id]
        origin_routes = routes_by_origin.get(state.location_airport, [])
        if not origin_routes:
            continue
        for route in sorted(origin_routes, key=lambda item: str(item["route_id"])):
            origin_tz = airport_timezone(config.airports, str(route["origin"]))
            window_start, window_end = local_operating_window_utc(
                operating_date,
                origin_tz,
                day_start_hour=DAY_START_HOUR_LOCAL,
                window_hours=window_hours,
            )
            feasible_departure = max(state.available_utc, window_start)
            if feasible_departure >= window_end:
                continue
            jitter = timedelta(minutes=rng.randint(0, MAX_DEPARTURE_JITTER_MINUTES))
            candidate_departure = feasible_departure + jitter
            if candidate_departure >= window_end:
                continue
            if origin_local_departure_date(candidate_departure, origin_tz) != operating_date:
                continue
            block_minutes = int(str(route["scheduled_block_minutes"])) + rng.randint(-8, 12)
            route_id = str(route["route_id"])
            if best is None or candidate_departure < best[0]:
                best = (candidate_departure, aircraft_id, route, block_minutes)
            elif candidate_departure == best[0] and (aircraft_id, route_id) < (best[1], str(best[2]["route_id"])):
                best = (candidate_departure, aircraft_id, route, block_minutes)
    if best is None:
        return None
    departure, aircraft_id, route, block_minutes = best
    return aircraft_id, route, departure, block_minutes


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


def _capacity_dataset(records: list[Record]) -> Dataset:
    return Dataset(
        filename="schedule_capacity_summary.csv",
        file_format="csv",
        grain="one row per requested operating day",
        primary_key="operating_date",
        foreign_keys={},
        records=records,
        time_field="operating_date",
    )


def _empty_dataset() -> Dataset:
    return _dataset_from_records([])
