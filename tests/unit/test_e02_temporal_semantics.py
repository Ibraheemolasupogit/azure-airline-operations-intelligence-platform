from __future__ import annotations

from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

from airline_operations_intelligence.data_generation.airport_time import (
    local_operating_window_utc,
    origin_local_departure_date,
)
from airline_operations_intelligence.data_generation.config import load_generation_config, parse_generation_config
from airline_operations_intelligence.data_generation.randomness import make_rng
from airline_operations_intelligence.data_generation.schedule import generate_schedule


def test_operating_date_is_origin_local_departure_not_utc_calendar_day() -> None:
    config = load_generation_config("configs/data_generation.yaml")
    schedule = generate_schedule(config, make_rng(42, "temporal-origin-local")).dataset

    utc_diff_allowed = 0
    for row in schedule.records:
        departure = datetime.fromisoformat(str(row["scheduled_departure_utc"]).replace("Z", "+00:00"))
        origin_tz = ZoneInfo(str(row["origin_timezone"]))
        local_date = origin_local_departure_date(departure, origin_tz)
        assert str(row["operating_date"]) == local_date.isoformat()
        assert str(row["utc_departure_date"]) == departure.date().isoformat()
        if str(row["operating_date"]) != str(row["utc_departure_date"]):
            utc_diff_allowed += 1

    if utc_diff_allowed == 0:
        # Evening departures from US hubs and long-haul UTC offsets may still align on this seed;
        # IDL and overnight cases are covered by dedicated scenarios below.
        assert any(str(row["origin_airport"]) in {"JFK", "DXB", "LHR"} for row in schedule.records)


def test_overnight_long_haul_may_span_destination_local_midnight() -> None:
    config = load_generation_config("configs/data_generation.yaml")
    schedule = generate_schedule(config, make_rng(42, "temporal-overnight")).dataset
    long_haul = [row for row in schedule.records if int(str(row["scheduled_block_minutes"])) >= 400]
    assert long_haul, "Expected at least one long-haul leg in the development network"
    for row in long_haul:
        departure = datetime.fromisoformat(str(row["scheduled_departure_utc"]).replace("Z", "+00:00"))
        arrival = datetime.fromisoformat(str(row["scheduled_arrival_utc"]).replace("Z", "+00:00"))
        assert arrival > departure
        destination_tz = ZoneInfo(str(row["destination_timezone"]))
        assert arrival.astimezone(destination_tz).date() >= departure.astimezone(destination_tz).date()


def test_dst_spring_forward_operating_window_is_half_open() -> None:
    london = ZoneInfo("Europe/London")
    operating_date = date(2025, 3, 30)
    start_utc, end_utc = local_operating_window_utc(operating_date, london, window_hours=24)
    assert end_utc > start_utc
    assert (end_utc - start_utc).total_seconds() == 24 * 3600
    inside = datetime(2025, 3, 30, 12, 0, tzinfo=london).astimezone(UTC)
    assert start_utc <= inside < end_utc


def test_utc_departure_date_may_differ_from_origin_operating_date() -> None:
    departure = datetime(2025, 1, 2, 2, 30, tzinfo=ZoneInfo("Pacific/Auckland"))
    operating = origin_local_departure_date(departure, ZoneInfo("Pacific/Auckland"))
    assert operating.isoformat() == "2025-01-02"
    assert departure.astimezone(UTC).date().isoformat() == "2025-01-01"
    assert operating.isoformat() != departure.astimezone(UTC).date().isoformat()


def test_international_date_line_route_operating_date_from_origin_local() -> None:
    raw = {
        "generation": {
            "profile": "temporal-test",
            "seed": 11,
            "start_date": "2025-06-15",
            "number_of_days": 1,
            "flights_per_day": 1,
            "output_root": "data/raw",
            "overwrite": False,
            "anomaly_rate": 0.0,
            "demand_observation_days": [7],
            "max_overbooking_ratio": 1.05,
            "enterprise_extensions": False,
        },
        "reference": {
            "airports": [
                {"code": "AKL", "name": "Synthetic Auckland", "region": "NZ", "timezone": "Pacific/Auckland"},
                {"code": "HNL", "name": "Synthetic Honolulu", "region": "US", "timezone": "Pacific/Honolulu"},
            ],
            "routes": [
                {
                    "route_id": "AKL-HNL",
                    "origin": "AKL",
                    "destination": "HNL",
                    "scheduled_block_minutes": 540,
                    "popularity": 1.0,
                    "service_type": "scheduled",
                },
                {
                    "route_id": "HNL-AKL",
                    "origin": "HNL",
                    "destination": "AKL",
                    "scheduled_block_minutes": 550,
                    "popularity": 1.0,
                    "service_type": "scheduled",
                },
            ],
            "aircraft_types": {"A320": {"seat_capacity": 180}},
            "fleet": [{"aircraft_id": "SYN-IDL-001", "aircraft_type": "A320", "base_airport": "AKL"}],
            "carriers": ["AO"],
            "crew_bases": ["AKL"],
            "weather_event_probabilities": {"clear_wind": 1.0},
            "airport_event_probabilities": {"runway_restriction": 0.0},
            "demand_seasonality": {"06": 1.0},
            "delay_cause_probabilities": {"weather": 1.0},
            "sensor_ranges": {
                "A320": {
                    "engine_1_vibration": [0.2, 1.0],
                    "engine_2_vibration": [0.2, 1.0],
                    "engine_1_temperature_c": [540, 560],
                    "engine_2_temperature_c": [540, 560],
                    "hydraulic_pressure_psi": [2850, 2900],
                    "oil_pressure_psi": [42, 45],
                    "fuel_flow_kg_h": [1700, 1800],
                    "brake_temperature_c": [80, 90],
                }
            },
            "maintenance_risk": {
                "vibration_weight": 1.0,
                "temperature_weight": 1.0,
                "pressure_weight": 1.0,
                "utilisation_weight": 1.0,
            },
        },
    }
    config = parse_generation_config(raw)
    result = generate_schedule(config, make_rng(11, "idl"))
    assert result.dataset.records
    row = result.dataset.records[0]
    departure = datetime.fromisoformat(str(row["scheduled_departure_utc"]).replace("Z", "+00:00"))
    akl = ZoneInfo("Pacific/Auckland")
    assert str(row["operating_date"]) == origin_local_departure_date(departure, akl).isoformat()


def test_rotation_spans_operating_days_without_relabelling_operating_date() -> None:
    config = load_generation_config("configs/data_generation.yaml")
    schedule = generate_schedule(config, make_rng(42, "temporal-rotation")).dataset
    by_aircraft: dict[str, list] = {}
    for row in schedule.records:
        by_aircraft.setdefault(str(row["aircraft_id"]), []).append(row)
    multi_day = next(rows for rows in by_aircraft.values() if len(rows) >= 3)
    dates = {str(row["operating_date"]) for row in multi_day}
    assert len(dates) >= 2
    ordered = sorted(multi_day, key=lambda item: str(item["scheduled_departure_utc"]))
    for index in range(1, len(ordered)):
        assert str(ordered[index]["origin_airport"]) == str(ordered[index - 1]["destination_airport"])
