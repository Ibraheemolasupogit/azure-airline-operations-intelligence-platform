#!/usr/bin/env python3
# ruff: noqa: E402
"""Bounded E02 enterprise generation scaling measurements."""

from __future__ import annotations

import json
import sys
import time
import tracemalloc
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from e02_fleet_sizing_experiment import build_fleet

from airline_operations_intelligence.data_generation.config import load_generation_config, with_overrides
from airline_operations_intelligence.data_generation.orchestrator import generate_data
from airline_operations_intelligence.validation.config import load_validation_config
from airline_operations_intelligence.validation.config import with_overrides as val_overrides
from airline_operations_intelligence.validation.pipeline import validate_data


def _dir_size_bytes(path: Path) -> int:
    if not path.exists():
        return 0
    return sum(file.stat().st_size for file in path.rglob("*") if file.is_file())


def run_target(target_flights: int) -> dict[str, object]:
    """Approximate `target_flights` scheduled legs with 14 operating days."""
    flights_per_day = max(8, target_flights // 14)
    fleet_size = max(12, int(round(flights_per_day / 3)))
    config = load_generation_config(REPO_ROOT / "configs/data_generation_enterprise.yaml")
    fleet = build_fleet(fleet_size, long_haul_share=0.12)
    overridden = with_overrides(
        config,
        number_of_days=14,
        flights_per_day=flights_per_day,
        fleet=fleet,
        overwrite=True,
        output_root=Path("data/raw"),
    )
    run_id = f"e02-scale-{target_flights}"
    tracemalloc.start()
    gen_started = time.perf_counter()
    try:
        generation = generate_data(overridden, run_id=run_id)
    except Exception as exc:  # noqa: BLE001
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        return {
            "target_flights": target_flights,
            "status": "generation_failed",
            "error": str(exc),
            "peak_memory_mb": round(peak / (1024 * 1024), 2),
        }
    gen_seconds = time.perf_counter() - gen_started
    scheduled = generation.row_counts.get("flight_schedule.csv", 0)
    total_rows = sum(generation.row_counts.values())
    val_config = val_overrides(load_validation_config(REPO_ROOT / "configs/validation.yaml"), overwrite=True)
    val_started = time.perf_counter()
    validation = validate_data(
        source_run_dir=generation.run_dir,
        config=val_config,
        validation_run_id=run_id,
    )
    val_seconds = time.perf_counter() - val_started
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    output_bytes = _dir_size_bytes(generation.run_dir)
    peak_mb = peak / (1024 * 1024)
    status = "completed"
    if peak_mb > 1024 or gen_seconds + val_seconds > 120:
        status = "completed_over_budget"
    return {
        "target_flights": target_flights,
        "status": status,
        "flights_per_day": flights_per_day,
        "fleet_size": fleet_size,
        "scheduled_flights": scheduled,
        "total_generated_records": total_rows,
        "generation_seconds": round(gen_seconds, 3),
        "validation_seconds": round(val_seconds, 3),
        "peak_memory_mb": round(peak_mb, 2),
        "output_size_mb": round(output_bytes / (1024 * 1024), 2),
        "validation_status": validation.overall_status,
    }


def main() -> int:
    targets = (1_000, 5_000, 10_000)
    results = []
    for target in targets:
        row = run_target(target)
        results.append(row)
        print(json.dumps(row, sort_keys=True))
        if row.get("status") == "generation_failed":
            break
        if row.get("peak_memory_mb", 0) > 1024:
            print("Stopping: peak memory exceeded 1 GB budget.")
            break
        if float(row.get("generation_seconds", 0)) + float(row.get("validation_seconds", 0)) > 120:
            print("Stopping: runtime exceeded 120s budget.")
            break
    report = REPO_ROOT / "reports" / "e02-scaling-benchmark.json"
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(json.dumps(results, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Wrote {report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
