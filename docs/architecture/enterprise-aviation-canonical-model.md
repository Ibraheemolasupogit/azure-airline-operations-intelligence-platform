# Enterprise aviation canonical data model (E02)

Synthetic, portfolio-scale model for subsequent engineering and analytics. **Not** certified airline
or production scheduling data.

## Schema version

`e02.1` on enterprise extension datasets; core M2 datasets remain manifest schema `1.0` with additive
columns on `flight_schedule.csv`.

## Core operational entities (M1–M2, extended)

| Entity | Dataset | Grain | Primary key |
| --- | --- | --- | --- |
| Flight leg (scheduled) | `flight_schedule.csv` | One row per scheduled leg | `flight_id` |
| Operating-day capacity | `schedule_capacity_summary.csv` | One row per requested operating day | `operating_date` |
| Passenger demand curve | `passenger_demand.csv` | Flight × observation date | `flight_id`, `observation_date` |
| Delay / cancellation outcome | `delay_history.csv` | One row per flight | `flight_id` |
| Crew assignment | `crew_operations.csv` | One row per flight | `crew_assignment_id` |
| Aircraft telemetry | `aircraft_health.jsonl` | One row per flight snapshot | `telemetry_id` |
| Weather | `weather_events.csv` | Airport weather interval | `weather_event_id` |
| Airport disruption | `airport_events.jsonl` | Airport operational event | `airport_event_id` |

## Enterprise reference and commercial extensions (optional flag)

| Domain | Dataset | Notes |
| --- | --- | --- |
| Airports | `reference_airports.csv` | IANA timezone, hub flag |
| Routes | `reference_routes.csv` | Block time, popularity |
| Fleet | `reference_fleet.csv` | Base airport, in-service |
| Aircraft types | `reference_aircraft_types.csv` | Seat capacity |
| Gates / stands | `airport_gates.csv` | Terminal, contact stand |
| Bookings | `passenger_bookings.csv` | Linked to demand lead time |
| Revenue | `fare_revenue.csv` | Reconciled passenger + ancillary |
| Crew qualifications | `crew_qualifications.csv` | Type rating, duty limits |
| Maintenance | `maintenance_events.csv` | Out-of-service windows |
| Baggage | `baggage_turnaround.jsonl` | Arrival baggage SLA |
| Fuel / emissions | `fuel_and_emissions.csv` | CO₂ derived from fuel burn |
| Disruptions | `operational_disruptions.csv` | Correlated with delay history |

## Temporal semantics

- Timestamps suffixed `_utc` are UTC with `Z` serialization.
- `operating_date` and local schedule fields use **origin/destination IANA timezones**.
- Enterprise booking timestamps respect **no future-information** relative to linked departure.

## Compatibility

- CI profile: core datasets + `schedule_capacity_summary.csv`; `enterprise_extensions: false`.
- Development / enterprise profiles: additional datasets when `enterprise_extensions: true`.
- Validation validates only datasets present in the generation manifest.