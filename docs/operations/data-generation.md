# Data Generation

Milestone 2 provides a local, deterministic synthetic aviation data generator.

## Configurations

- `configs/data_generation.yaml`: development profile.
- `configs/data_generation_ci.yaml`: small CI profile used by tests and the quality gate.

Configuration values are validated for dates, positive counts, probabilities, duplicate airport
codes, duplicate aircraft IDs, route airport references, supported aircraft types, seating
capacity, sensor ranges, and output-root boundaries.

### Aircraft scheduling (E02)

Flight times use **global per-aircraft availability** (FS-010), **origin-local operating windows**
(airport IANA timezones), and **rotation continuity** (each leg departs from the prior arrival
airport). `operating_date` is the origin-local departure date; `utc_departure_date` and
`requested_operating_date` are explicit for analytics and capacity accounting. Unschedulable demand
is summarised in `schedule_capacity_summary.csv`. Set `generation.enterprise_extensions: true` for
additive enterprise datasets (development and enterprise profiles).

### Delay outcomes (E02 closeout)

`delay_history.csv` derives departure delay from synthetic weather, airport events, aircraft
health, crew risk, and reactionary propagation from prior legs (with ground-time reset ≥ 90 minutes).
There is **no** deterministic on-time quota. The CI profile dampens driver amplification via
`operational_scale` so monitoring and delay-prediction smoke tests retain both delay classes without
changing evaluation partitions.

## Generate Data

```bash
python3 -m airline_operations_intelligence.cli generate-data \
  --config configs/data_generation.yaml
```

Useful overrides:

```bash
python3 -m airline_operations_intelligence.cli generate-data \
  --config configs/data_generation_ci.yaml \
  --run-id ci-example \
  --seed 99 \
  --overwrite
```

`--output-root` may override the configured output root, but it must remain under `data/raw`.
Existing run directories are rejected unless `--overwrite` is supplied. Overwrite replaces the
complete run directory instead of mixing old and new files.

## Describe A Completed Run

```bash
python3 -m airline_operations_intelligence.cli describe-generation \
  --run-dir data/raw/<run_id>
```

This command reads `generation-manifest.json` and does not regenerate data.

## Output Structure

```text
data/raw/<run_id>/
├── flight_schedule.csv
├── passenger_demand.csv
├── weather_events.csv
├── aircraft_health.jsonl
├── crew_operations.csv
├── delay_history.csv
├── airport_events.jsonl
├── generation-manifest.json
├── data-dictionary.json
└── generation-summary.md
```

Normal generated runs are ignored by git.

## Quality Commands

```bash
make test-data-generation
make generate-data-ci
make quality
```

The full quality gate includes deterministic CI-profile generation.

## Known Limitations

Generation invariants are intentionally lightweight and are not a replacement for Milestone 3
governed ingestion and validation. The data is realistic enough for platform development but does
not represent certified aviation thresholds, real operating procedures, or legal compliance.
