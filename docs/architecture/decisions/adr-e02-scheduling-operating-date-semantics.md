# ADR — E02 scheduling and operating-date semantics

## Status

Accepted (E02).

## Context

E01 removed FS-010 overlap quarantines by allowing departures to spill across UTC calendar days
while retaining a marketing `operating_date`. Development-profile runs showed **456 / 504** flights
where UTC departure date ≠ `operating_date` (90.5%), undermining same-day operational analytics.

## Decision

1. **`operating_date`** is the **origin-local calendar date** of `scheduled_departure_utc` (IANA
   timezone per airport).
2. Add explicit **`utc_departure_date`** and **`requested_operating_date`** for UTC analytics and
   capacity accounting.
3. Schedule only within **origin-local operating windows** (default 24 hours from 05:00 local);
   enforce rotation continuity (departure airport equals prior arrival airport).
4. Record unschedulable demand in **`schedule_capacity_summary.csv`** instead of relabelling dates
   or weakening validation.
5. Size the development fleet explicitly (12 aircraft for 504 legs at 36/day) using bounded
   fleet-sizing experiments; document capacity shortfalls when demand exceeds feasible rotations.
6. Enumerate **all** outbound routes per aircraft when scoring feasibility (deterministic tie-break),
   reducing scheduler-heuristic false unschedules vs random route sampling.

## Consequences

- M1–M12 consumers of `operating_date` now receive origin-local semantics (documented; additive
  columns preserve UTC joins).
- Lower requested flight counts or explicit unscheduled counts replace silent calendar spill.
- FS-011–FS-014 validation rules enforce temporal and rotation coherence.