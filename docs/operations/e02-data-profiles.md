# E02 data profiles

| Profile | Config | Enterprise extensions | Typical scale (this repo) |
| --- | --- | --- | --- |
| CI | `configs/data_generation_ci.yaml` | off | 3 days × 8 flights/day, 3 aircraft, short-haul |
| Development | `configs/data_generation.yaml` | on | 14 days × 36 flights/day, **12 aircraft**, 504 scheduled legs |
| Enterprise scale | `configs/data_generation_enterprise.yaml` | on | 21 days × 18 flights/day, 8 aircraft (benchmark) |

## CI

- Bounded for `make quality` and GitHub Actions.
- Deterministic seed `7`; all requested CI flights schedulable with zero capacity shortfall.

## Development

- Restored **36 flights/day** (504 legs) with **12 aircraft** after bounded fleet-sizing (see E02
  milestone §A). Six aircraft achieve only **~76%** fulfilment under origin-local windows.
- `schedule_capacity_summary.csv` always emitted.

## Enterprise benchmark

```bash
make generate-data-enterprise validate-data-enterprise PYTHON=.venv/bin/python
```

Smoke profile (19 December 2026): 21-day / 8-aircraft enterprise YAML — validation **~0.4s**,
peak RSS **~45 MB**.

Scaling experiments (same date): `python scripts/e02_scaling_benchmark.py` — see E02 milestone §D.