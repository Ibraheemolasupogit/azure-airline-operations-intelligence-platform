# E02 — Enterprise aviation data model and realistic data generation

**Closeout verdict (19 December 2026):** **GO** — targeted closeout items A–F addressed; quality gates
green. **Tracked evidence:** tables in this milestone; regenerate detail via scripts under `scripts/`
(local JSON under `reports/` is gitignored).

**Baseline:** `6e7c2b7`; builds on E01 schedule remediation.

## A. Fleet sizing and 504-flight restoration

Experiment: **36 flights/day × 14 days = 504 requested**, seed **42**, origin-local operating windows,
rotation continuity, deterministic route enumeration (all outbound routes evaluated per aircraft).

Regenerate full metrics: `python scripts/e02_fleet_sizing_experiment.py` (writes gitignored
`reports/e02-fleet-sizing-experiment.json`). **Committed aggregate (2026-12-19):**

| Fleet | Long-haul share | Scheduled | Unscheduled | Fulfilment | Utilisation* | Rotation | Runtime |
| ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| 6 | 0.17 | 381 | 123 | 75.6% | 0.73 | OK | 0.02s |
| 8 | 0.15 | 460 | 44 | 91.3% | 0.70 | OK | 0.02s |
| 10 | 0.15 | 501 | 3 | 99.4% | 0.60 | OK | 0.03s |
| **12** | **0.15** | **504** | **0** | **100%** | **0.51** | **OK** | **0.03s** |
| 14+ | 0.12–0.14 | 504 | 0 | 100% | 0.27–0.42 | OK | ≤0.05s |

\*Mean block-time to active-span ratio per aircraft (experiment metric).

**Interpretation**

- **6 aircraft (E01 baseline):** insufficient **fleet capacity** (~24% shortfall) plus **network /
  rotation** coupling; not fixable by date relabelling.
- **10 aircraft:** residual shortfall (3 legs) from **heuristic / network** edge cases before full
  route enumeration; resolved at **12** with same heuristic after E02 closeout scheduler fix.
- **Development configuration (restored):** `flights_per_day: 36`, **12 aircraft** documented in
  `configs/data_generation.yaml` (quantified doubling from six units, not silent inflation).

## B. Temporal correctness

- `operating_date` = **origin-local scheduled departure date** (FS-011).
- `utc_departure_date` may differ legitimately; tests in `tests/unit/test_e02_temporal_semantics.py`
  (midnight, DST window, overnight long-haul, IDL AKL–HNL, multi-day rotations, UTC vs local).

## C. Delay generation integrity

Removed the interim **20% on-time band** (artifact for ML only; not a scenario assumption). Model
now uses weather, airport congestion, aircraft health, crew risk, and reactionary drivers only:

- Environmental scores scaled consistently (crew impact divided like aircraft health);
- **Reactionary decay** when ground time ≥ 90 minutes;
- Capped reactionary propagation (`arrival_delay // 8`, max 18);
- CI profile applies `operational_scale=0.35` so the small 24-flight smoke set is not dominated
  by the same cumulative drivers as the 504-flight development workload (not label manipulation).

ML threshold for CI aligns with development: `delay_threshold_minutes: 15` in
`configs/delay_prediction_ci.yaml` (operational definition of delay, not a test-only label).

Deterministic class counts (504-flight development profile, threshold 15 minutes, non-cancelled):

| Seed | Delayed ≥15m | On-time &lt;15m | Cancelled |
| ---: | ---: | ---: | ---: |
| 42 | 426 | 78 | 0 |
| 7 | 503 | 1 | 0 |
| 99 | 499 | 5 | 0 |
| 2025 | 484 | 20 | 0 |

Seed 7 is a **high-disruption weather regime** (most legs still delayed); both classes remain
present. Regression: `tests/unit/test_e02_delay_class_distribution.py` (delay history + M5 feature
table).

## D. Enterprise scalability (19 December 2026 execution)

Smoke: `configs/data_generation_enterprise.yaml` (unchanged). Bounded scaling
(`scripts/e02_scaling_benchmark.py`):

| Target | Scheduled | Total records | Gen (s) | Val (s) | Peak mem (MB) | Output (MB) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1,000 | 994 | 13,932 | 1.52 | 1.19 | 27 | 2.2 |
| 5,000 | 4,998 | 69,516 | 21.4 | 5.90 | 133 | 10.6 |
| 10,000 | 9,996 | 138,763 | 76.9 | 11.9 | 266 | 21.1 |

Not production-scale; synthetic benchmark only.

## E. Contracts and regression coverage

- Core contract v1.1: `docs/data-contracts/flight-schedule-v1.1.md`; dictionary `schema_version: 1.1`.
- Validation regressions: `tests/unit/test_e02_validation_regressions.py` (SCS-001, FR-002 negatives).
- Enterprise integration: `tests/integration/test_e02_enterprise_generation.py`.

## F. Quality gates (19 December 2026)

- `make quality PYTHON=.venv/bin/python` — pass
- `make development-pipeline` — pass (**504** `fact_flight_operations`, **12** `dim_aircraft`)
- `git diff --check` — pass
- **144** pytest tests (post-closeout count)

After bounded benchmarks, remove `data/raw/e02-scale-*` (or `make clean`) before portfolio readiness.

## Scheduling realism (E01 → E02 closeout)

| Measure | E01 dev (6 aircraft) | E02 closeout (12 aircraft) |
| --- | ---: | ---: |
| Mislabelled UTC vs `operating_date` | 456 / 504 | **0** (explicit `utc_departure_date`) |
| FS-010 quarantines | 0 | 0 |
| 504-flight fulfilment | spill / misdated | **504 scheduled** |

## Remaining limitations (explicit)

- Scheduler remains a **deterministic heuristic** (no MIP/CP solver); fleet-sizing experiment
  separates capacity shortfall from network imbalance and enumeration limits.
- Some development seeds (e.g. **7**) yield **severe delay regimes**; that is driver-driven, not a
  fixed on-time ratio.
- Scaling benchmarks are **synthetic smoke** only; enterprise YAML profile unchanged as smoke config.
- Generated benchmark directories must not remain in the working tree for portfolio readiness.

## References

- [Canonical model](../architecture/enterprise-aviation-canonical-model.md)
- [ADR](../architecture/decisions/adr-e02-scheduling-operating-date-semantics.md)
- [Data profiles](../operations/e02-data-profiles.md)
- [Risk register](../portfolio/enterprise-expansion-risk-register.md)