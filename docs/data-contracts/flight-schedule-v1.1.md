# Flight schedule data contract v1.1 (E02 additive)

## Scope

Extends Milestone 2 `flight_schedule.csv` without renaming existing columns. Generation manifest
remains schema version `1.0`; field dictionary uses `1.1` to reflect additive semantics.

## Required columns (new in v1.1)

| Column | Type | Semantics |
| --- | --- | --- |
| `utc_departure_date` | ISO date | Calendar date of `scheduled_departure_utc` in UTC |
| `scheduled_departure_local` | ISO-8601 with offset | Origin-airport local scheduled departure |
| `scheduled_arrival_local` | ISO-8601 with offset | Destination-airport local scheduled arrival |
| `origin_timezone` | IANA string | Origin airport timezone |
| `destination_timezone` | IANA string | Destination airport timezone |
| `requested_operating_date` | ISO date | Marketing / capacity accounting day for the request |

## `operating_date` (revised semantics)

**Origin-local calendar date** of the scheduled departure instant. May differ from
`utc_departure_date` legitimately (overnight, IDL, DST). Validation rule FS-011 enforces alignment
with `scheduled_departure_utc` and `origin_timezone`.

## Additional required dataset

`schedule_capacity_summary.csv` — one row per requested operating day with requested / scheduled /
unscheduled counts (SCS-001).

## Enterprise extensions

Optional when `generation.enterprise_extensions: true`; contracts in
`validation/schemas.py` with `schema_version: e02.1` on each enterprise file.