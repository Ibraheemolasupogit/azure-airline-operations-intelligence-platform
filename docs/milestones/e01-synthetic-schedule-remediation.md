# E01 — Synthetic Schedule Remediation

## Objective

Remediate development-profile validation failures on rule **FS-010** (*aircraft flights do not overlap*)
while preserving strict governed validation and the completed M1–M12 baseline.

## Root cause

The synthetic schedule generator reset each aircraft’s availability at the start of every
`operating_date` to an early-morning timestamp. Flights from the prior operating day could still
be in progress (including long-haul block times crossing calendar days). The next operating day
then scheduled new departures **before** those in-flight arrivals, producing overlapping
assignments. Governed validation correctly quarantined **147 / 504** `flight_schedule.csv` rows
under the development profile.

CI-sized runs rarely exposed the defect because shorter horizons, fewer flights per day, and a
smaller route mix reduced midnight-crossing interactions.

## Implemented solution

1. **Global aircraft availability** — availability timestamps carry across operating days; they
   advance only after each scheduled arrival plus deterministic turnaround.
2. **Earliest-feasible assignment** — for each requested flight, assign the fleet member that can
   depart earliest (tie-break on `aircraft_id`) so scheduling is deterministic and overlap-free
   under FS-010 semantics.
3. **Operating-window capacity policy** — optional `generation.operating_window_hours` controls
   when the generator stops placing flights on an operating day and records an explicit manifest
   warning. Development uses `null` (unbounded spill across calendar days). Bounded windows
   support capacity shortfall demonstrations without weakening validation rules.
4. **Generation-time FS-010 mirror** — `check_generation_invariants` now checks aircraft
   non-overlap at generation time.
5. **Regression coverage** — `tests/unit/test_schedule_generation.py` and
   `make validate-data-dev` in `make quality`.

## Validation evidence

| Profile | Before E01 | After E01 |
| --- | --- | --- |
| Development `validate-data` | `failed` — 147 FS-010 quarantines | `passed` — 0 quarantines |
| CI `make quality` | pass | pass |
| Full development pipeline (`make development-pipeline`) | not routinely run | pass (manual / local evidence) |

## Design trade-offs

- **Unbounded operating window (development)** — allows long-haul-heavy schedules to complete
  `flights_per_day` without inventing extra aircraft. Some departures occur on a later calendar
  day than the marketing `operating_date`; this is documented and still FS-010 compliant.
- **Bounded windows** — when set, the generator may schedule fewer than `flights_per_day` rows and
  surface warnings; validation still applies full strictness to whatever is generated.
- **Manifest warnings** — scheduling capacity messages are appended to generation manifest
  warnings; they are not substitutes for Milestone 3 validation.

## Remaining limitations

- Generation invariants remain lightweight relative to full validation.
- Operating-window shortfalls reduce flight counts; downstream analytics expect consistent
  flight sets — callers should read manifest warnings when using bounded windows.
- No change to FS-010 validation logic or quarantine thresholds.

## E01 closeout (final)

### Static scan boundaries and `.venv`

`scripts/validation_scan_boundaries.py` narrows `rglob` scans to **repository-owned** paths by
excluding `.venv`, `venv`, `__pycache__`, `.mypy_cache`, `.pytest_cache`, `.ruff_cache`, `build`,
`dist`, `node_modules`, and `*.egg-info`. Azure architecture and portfolio readiness validators
use these boundaries for secret-like file detection; workflow/Makefile/doc scans are unchanged.

Regression: `tests/unit/test_validation_scan_boundaries.py` proves dependency `.pem` / `.env`
files under `.venv` are ignored while repo-owned `.env` and `infra/*.pem` remain detectable.

**Quality gate with project `.venv` present:** `make quality PYTHON=.venv/bin/python` passes.

### Delay prediction partition count (CI)

Train partition size **14 → 13** after the scheduler fix because **chronological ordering** of
the 24 CI flights shifted by `scheduled_departure_utc` (same split formula in
`chronological_split`). Integration test asserts monotonic `partition_boundaries` and unchanged
leakage manifest checks; unit leakage tests unchanged.

### `operating_date` vs departure calendar day (development) — deferred to E02

Quantified on `configs/data_generation.yaml` (seed 42, 504 flights):

| Measure | Value |
| --- | ---: |
| Flights where UTC departure date ≠ `operating_date` | **456 (90.5%)** |
| Operating days with ≥1 spill | **14 / 14** |
| Maximum calendar-day spill | **5 days** after `operating_date` |

**Implications:** BI joins on calendar date, same-day airport resource views, and “operating day”
KPIs may mis-attribute activity until semantics are aligned. **E02** should address scheduling or
modelling policy (not E01 scope).

## Local commands

```bash
python3 -m venv .venv
source .venv/bin/activate
make install
make test-schedule-generation
make validate-data-dev
make development-pipeline
make quality PYTHON=.venv/bin/python
```