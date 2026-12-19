"""Enterprise canonical reference and extension datasets (E02 additive layer)."""

from __future__ import annotations

import random
from datetime import UTC, datetime, timedelta

from airline_operations_intelligence.data_generation.airport_time import airport_timezone
from airline_operations_intelligence.data_generation.config import GenerationConfig
from airline_operations_intelligence.data_generation.models import Dataset, Record
from airline_operations_intelligence.data_generation.randomness import stable_id


def generate_enterprise_datasets(
    config: GenerationConfig,
    schedule: Dataset,
    demand: Dataset,
    delays: Dataset,
    rng: random.Random,
) -> list[Dataset]:
    """Generate interconnected enterprise datasets derived from the core schedule."""
    return [
        _reference_airports(config),
        _reference_routes(config),
        _reference_fleet(config),
        _reference_aircraft_types(config),
        _airport_gates(config, rng),
        _passenger_bookings(config, schedule, demand, rng),
        _fare_revenue(schedule, demand, rng),
        _crew_qualifications(config, rng),
        _maintenance_events(config, schedule, rng),
        _baggage_turnaround(schedule, rng),
        _fuel_and_emissions(config, schedule, rng),
        _operational_disruptions(schedule, delays, rng),
    ]


def _reference_airports(config: GenerationConfig) -> Dataset:
    records: list[Record] = []
    for airport in config.airports:
        code = str(airport["code"])
        tz = airport_timezone(config.airports, code)
        records.append(
            {
                "airport_code": code,
                "airport_name": str(airport["name"]),
                "region": str(airport["region"]),
                "timezone_iana": str(tz.key),
                "is_hub": code in {"LHR", "AMS", "DXB"},
                "schema_version": "e02.1",
            }
        )
    return _dataset("reference_airports.csv", "airport_code", records)


def _reference_routes(config: GenerationConfig) -> Dataset:
    records: list[Record] = [
        {
            "route_id": str(route["route_id"]),
            "origin_airport": str(route["origin"]),
            "destination_airport": str(route["destination"]),
            "scheduled_block_minutes": int(route["scheduled_block_minutes"]),
            "service_type": str(route.get("service_type", "scheduled")),
            "popularity_weight": float(route["popularity"]),
            "schema_version": "e02.1",
        }
        for route in config.routes
    ]
    return _dataset("reference_routes.csv", "route_id", records)


def _reference_fleet(config: GenerationConfig) -> Dataset:
    records: list[Record] = [
        {
            "aircraft_id": str(aircraft["aircraft_id"]),
            "aircraft_type": str(aircraft["aircraft_type"]),
            "base_airport": str(aircraft["base_airport"]),
            "in_service_flag": True,
            "schema_version": "e02.1",
        }
        for aircraft in config.fleet
    ]
    return _dataset("reference_fleet.csv", "aircraft_id", records)


def _reference_aircraft_types(config: GenerationConfig) -> Dataset:
    records: list[Record] = [
        {
            "aircraft_type": aircraft_type,
            "seat_capacity": int(metadata["seat_capacity"]),
            "schema_version": "e02.1",
        }
        for aircraft_type, metadata in sorted(config.aircraft_types.items())
    ]
    return _dataset("reference_aircraft_types.csv", "aircraft_type", records)


def _airport_gates(config: GenerationConfig, rng: random.Random) -> Dataset:
    records: list[Record] = []
    for airport in config.airports:
        code = str(airport["code"])
        for terminal in (1, 2, 3):
            for gate_index in range(1, 4 + (rng.randint(0, 2))):
                records.append(
                    {
                        "gate_id": f"{code}-T{terminal}-G{gate_index:02d}",
                        "airport_code": code,
                        "terminal": f"T{terminal}",
                        "gate_number": f"G{gate_index:02d}",
                        "contact_stand": gate_index % 2 == 0,
                        "schema_version": "e02.1",
                    }
                )
    return _dataset(
        "airport_gates.csv",
        "gate_id",
        records,
        foreign_keys={"airport_code": "reference_airports.airport_code"},
    )


def _passenger_bookings(
    config: GenerationConfig,
    schedule: Dataset,
    demand: Dataset,
    rng: random.Random,
) -> Dataset:
    latest_demand: dict[str, Record] = {}
    for row in demand.records:
        flight_id = str(row["flight_id"])
        if flight_id not in latest_demand or int(str(row["days_before_departure"])) < int(
            str(latest_demand[flight_id]["days_before_departure"])
        ):
            latest_demand[flight_id] = row
    records: list[Record] = []
    for flight in schedule.records:
        flight_id = str(flight["flight_id"])
        demand_row = latest_demand[flight_id]
        pax = int(str(demand_row["expected_final_passengers"]))
        lead_days = int(str(demand_row["days_before_departure"]))
        departure = datetime.fromisoformat(str(flight["scheduled_departure_utc"]).replace("Z", "+00:00"))
        booking_time = departure - timedelta(days=lead_days, hours=rng.randint(1, 20))
        records.append(
            {
                "booking_id": stable_id("BKG", flight_id, lead_days),
                "flight_id": flight_id,
                "pnr_locator": stable_id("PNR", flight_id)[:8].upper(),
                "booking_created_utc": booking_time.astimezone(UTC).isoformat().replace("+00:00", "Z"),
                "passenger_count": pax,
                "fare_class": rng.choice(["Y", "W", "J"]),
                "trip_type": rng.choice(["oneway", "return"]),
                "schema_version": "e02.1",
            }
        )
    return _dataset(
        "passenger_bookings.csv",
        "booking_id",
        records,
        foreign_keys={"flight_id": "flight_schedule.flight_id"},
    )


def _fare_revenue(schedule: Dataset, demand: Dataset, rng: random.Random) -> Dataset:
    latest = {str(row["flight_id"]): row for row in demand.records if int(str(row["days_before_departure"])) == 1}
    records: list[Record] = []
    for flight in schedule.records:
        flight_id = str(flight["flight_id"])
        row = latest.get(flight_id)
        if row is None:
            row = next(item for item in demand.records if str(item["flight_id"]) == flight_id)
        pax = int(str(row["expected_final_passengers"]))
        base_yield = rng.uniform(0.09, 0.16)
        revenue = round(pax * float(str(flight["seat_capacity"])) * base_yield, 2)
        ancillary = round(revenue * rng.uniform(0.04, 0.12), 2)
        records.append(
            {
                "flight_id": flight_id,
                "operating_date": str(flight["operating_date"]),
                "passenger_revenue_usd": revenue,
                "ancillary_revenue_usd": ancillary,
                "total_revenue_usd": round(revenue + ancillary, 2),
                "currency": "USD",
                "schema_version": "e02.1",
            }
        )
    return _dataset("fare_revenue.csv", "flight_id", records, foreign_keys={"flight_id": "flight_schedule.flight_id"})


def _crew_qualifications(config: GenerationConfig, rng: random.Random) -> Dataset:
    crew_types = ("captain", "first_officer", "purser", "cabin_crew")
    records: list[Record] = []
    for base in config.crew_bases:
        for idx in range(1, 6):
            crew_member_id = f"CRW-{base}-{idx:03d}"
            role = rng.choice(crew_types)
            records.append(
                {
                    "crew_member_id": crew_member_id,
                    "crew_base": base,
                    "role": role,
                    "aircraft_type_qualified": rng.choice(list(config.aircraft_types.keys())),
                    "duty_hours_limit": 900 if role in {"captain", "first_officer"} else 700,
                    "schema_version": "e02.1",
                }
            )
    return _dataset("crew_qualifications.csv", "crew_member_id", records)


def _maintenance_events(config: GenerationConfig, schedule: Dataset, rng: random.Random) -> Dataset:
    records: list[Record] = []
    for idx, aircraft in enumerate(config.fleet):
        aircraft_id = str(aircraft["aircraft_id"])
        aircraft_flights = [row for row in schedule.records if str(row["aircraft_id"]) == aircraft_id]
        if not aircraft_flights:
            continue
        anchor = datetime.fromisoformat(str(aircraft_flights[0]["scheduled_departure_utc"]).replace("Z", "+00:00"))
        if idx == 0 or rng.random() < 0.35:
            start = anchor + timedelta(days=rng.randint(2, 8), hours=rng.randint(2, 10))
            duration_hours = rng.randint(4, 14)
            records.append(
                {
                    "maintenance_event_id": stable_id("MX", aircraft_id, start.date().isoformat()),
                    "aircraft_id": aircraft_id,
                    "maintenance_type": rng.choice(["line_check", "a_check", "component_swap"]),
                    "event_start_utc": start.astimezone(UTC).isoformat().replace("+00:00", "Z"),
                    "event_end_utc": (start + timedelta(hours=duration_hours))
                    .astimezone(UTC)
                    .isoformat()
                    .replace("+00:00", "Z"),
                    "out_of_service": duration_hours >= 8,
                    "schema_version": "e02.1",
                }
            )
    return _dataset(
        "maintenance_events.csv",
        "maintenance_event_id",
        records,
        foreign_keys={"aircraft_id": "reference_fleet.aircraft_id"},
    )


def _baggage_turnaround(schedule: Dataset, rng: random.Random) -> Dataset:
    records: list[Record] = []
    for flight in schedule.records:
        arrival = datetime.fromisoformat(str(flight["scheduled_arrival_utc"]).replace("Z", "+00:00"))
        records.append(
            {
                "baggage_event_id": stable_id("BAG", str(flight["flight_id"])),
                "flight_id": str(flight["flight_id"]),
                "airport_code": str(flight["destination_airport"]),
                "first_bag_minutes": rng.randint(8, 22),
                "last_bag_minutes": rng.randint(23, 45),
                "mishandled_bag_count": 1 if rng.random() < 0.02 else 0,
                "event_anchor_utc": arrival.astimezone(UTC).isoformat().replace("+00:00", "Z"),
                "schema_version": "e02.1",
            }
        )
    return Dataset(
        filename="baggage_turnaround.jsonl",
        file_format="jsonl",
        grain="one row per arrival baggage process",
        primary_key="baggage_event_id",
        foreign_keys={
            "flight_id": "flight_schedule.flight_id",
            "airport_code": "reference_airports.airport_code",
        },
        records=records,
        time_field="event_anchor_utc",
    )


def _fuel_and_emissions(config: GenerationConfig, schedule: Dataset, rng: random.Random) -> Dataset:
    records: list[Record] = []
    for flight in schedule.records:
        aircraft_type = str(flight["aircraft_type"])
        block = int(str(flight["scheduled_block_minutes"]))
        burn_rate = 9.5 if aircraft_type in {"B787-9"} else 5.2
        fuel_kg = round(block * burn_rate * rng.uniform(0.92, 1.05), 1)
        co2_kg = round(fuel_kg * 3.16, 1)
        records.append(
            {
                "flight_id": str(flight["flight_id"]),
                "fuel_burn_kg": fuel_kg,
                "co2_emissions_kg": co2_kg,
                "fuel_cost_usd": round(fuel_kg * rng.uniform(0.75, 0.95), 2),
                "schema_version": "e02.1",
            }
        )
    return _dataset(
        "fuel_and_emissions.csv",
        "flight_id",
        records,
        foreign_keys={"flight_id": "flight_schedule.flight_id"},
    )


def _operational_disruptions(schedule: Dataset, delays: Dataset, rng: random.Random) -> Dataset:
    delay_by_flight = {str(row["flight_id"]): row for row in delays.records}
    records: list[Record] = []
    for flight in schedule.records:
        flight_id = str(flight["flight_id"])
        delay = delay_by_flight[flight_id]
        if bool(delay["cancelled_flag"]):
            disruption_type = "cancellation"
        elif int(str(delay["departure_delay_minutes"])) >= 60:
            disruption_type = "major_delay"
        elif int(str(delay["departure_delay_minutes"])) >= 15:
            disruption_type = "delay"
        else:
            disruption_type = "none"
        if disruption_type == "none" and rng.random() > 0.12:
            continue
        records.append(
            {
                "disruption_event_id": stable_id("DSP", flight_id),
                "flight_id": flight_id,
                "operating_date": str(flight["operating_date"]),
                "disruption_type": disruption_type,
                "primary_cause": str(delay["primary_delay_cause"]),
                "passenger_impact_score": rng.randint(10, 95) if disruption_type != "none" else 0,
                "schema_version": "e02.1",
            }
        )
    return _dataset(
        "operational_disruptions.csv",
        "disruption_event_id",
        records,
        foreign_keys={"flight_id": "flight_schedule.flight_id"},
    )


def _dataset(
    filename: str,
    primary_key: str,
    records: list[Record],
    *,
    foreign_keys: dict[str, str] | None = None,
) -> Dataset:
    return Dataset(
        filename=filename,
        file_format="csv",
        grain=f"enterprise extension dataset {filename}",
        primary_key=primary_key,
        foreign_keys=foreign_keys or {},
        records=records,
        time_field=None,
    )
