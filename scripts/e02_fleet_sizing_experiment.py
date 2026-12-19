#!/usr/bin/env python3
# ruff: noqa: E402
"""Bounded E02 fleet-sizing experiment for 36 flights/day × 14 days (504 requested)."""

from __future__ import annotations

import json
import sys
import time
from collections import defaultdict
from datetime import datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from airline_operations_intelligence.data_generation.config import load_generation_config, with_overrides
from airline_operations_intelligence.data_generation.randomness import make_rng
from airline_operations_intelligence.data_generation.schedule import (
    MIN_TURNAROUND_MINUTES,
    generate_schedule,
)

BASE_FLEET_TEMPLATE: list[tuple[str, str, str]] = [
    ("A320", "LHR"),
    ("A320", "AMS"),
    ("A321", "LHR"),
    ("B737-800", "MAN"),
    ("B787-9", "LHR"),
    ("E190", "AMS"),
]


def build_fleet(count: int, *, long_haul_share: float = 0.15) -> list[dict[str, object]]:
    """Deterministically build a fleet of `count` aircraft across bases."""
    fleet: list[dict[str, object]] = []
    bases = ("LHR", "AMS", "MAN")
    narrow_types = ("A320", "A321", "B737-800", "E190")
    long_haul_slots = max(1, int(round(count * long_haul_share))) if count >= 4 else 0
    for idx in range(count):
        base = bases[idx % len(bases)]
        if idx < long_haul_slots:
            aircraft_type = "B787-9"
        else:
            aircraft_type = narrow_types[idx % len(narrow_types)]
        fleet.append(
            {
                "aircraft_id": f"SYN-SIZE-{idx + 1:03d}",
                "aircraft_type": aircraft_type,
                "base_airport": base,
            }
        )
    return fleet


def analyse_schedule(result, fleet_size: int) -> dict[str, object]:
    records = result.dataset.records
    requested = sum(int(row["flights_requested"]) for row in result.capacity_summary.records)
    scheduled = len(records)
    unscheduled = requested - scheduled
    rotations_ok = True
    turnaround_ok = True
    by_aircraft: dict[str, list] = defaultdict(list)
    for row in records:
        by_aircraft[str(row["aircraft_id"])].append(row)

    block_minutes_total = 0
    available_span_minutes = 0
    for _aircraft_id, rows in by_aircraft.items():
        ordered = sorted(rows, key=lambda item: str(item["scheduled_departure_utc"]))
        previous_destination: str | None = None
        previous_arrival: datetime | None = None
        for row in ordered:
            if previous_destination is not None and str(row["origin_airport"]) != previous_destination:
                rotations_ok = False
            departure = datetime.fromisoformat(str(row["scheduled_departure_utc"]).replace("Z", "+00:00"))
            arrival = datetime.fromisoformat(str(row["scheduled_arrival_utc"]).replace("Z", "+00:00"))
            if previous_arrival is not None:
                turnaround = (departure - previous_arrival).total_seconds() / 60
                if turnaround < MIN_TURNAROUND_MINUTES - 1:
                    turnaround_ok = False
            block_minutes_total += int(str(row["scheduled_block_minutes"]))
            previous_arrival = arrival
            previous_destination = str(row["destination_airport"])
        if ordered:
            first = datetime.fromisoformat(str(ordered[0]["scheduled_departure_utc"]).replace("Z", "+00:00"))
            last = datetime.fromisoformat(str(ordered[-1]["scheduled_arrival_utc"]).replace("Z", "+00:00"))
            available_span_minutes += max(1, (last - first).total_seconds() / 60)

    utilisation = block_minutes_total / max(1, available_span_minutes)
    locations_at_end: dict[str, int] = defaultdict(int)
    for rows in by_aircraft.values():
        if rows:
            locations_at_end[str(rows[-1]["destination_airport"])] += 1

    return {
        "fleet_size": fleet_size,
        "requested": requested,
        "scheduled": scheduled,
        "unscheduled": unscheduled,
        "fulfilment_rate": round(scheduled / requested, 4) if requested else 0.0,
        "rotation_continuity": rotations_ok,
        "turnaround_compliance": turnaround_ok,
        "mean_aircraft_utilisation_ratio": round(utilisation, 4),
        "aircraft_with_assignments": len(by_aircraft),
        "end_of_horizon_location_counts": dict(sorted(locations_at_end.items())),
    }


def run_experiment(fleet_size: int, *, long_haul_share: float = 0.15) -> dict[str, object]:
    config = load_generation_config(REPO_ROOT / "configs/data_generation.yaml")
    fleet = build_fleet(fleet_size, long_haul_share=long_haul_share)
    overridden = with_overrides(
        config,
        flights_per_day=36,
        number_of_days=14,
        fleet=fleet,
    )
    started = time.perf_counter()
    result = generate_schedule(overridden, make_rng(42, f"fleet-size-{fleet_size}"))
    runtime_s = round(time.perf_counter() - started, 4)
    metrics = analyse_schedule(result, fleet_size)
    metrics["runtime_seconds"] = runtime_s
    metrics["long_haul_share"] = long_haul_share
    metrics["fleet_composition"] = {
        aircraft_type: sum(1 for aircraft in fleet if aircraft["aircraft_type"] == aircraft_type)
        for aircraft_type in sorted({str(a["aircraft_type"]) for a in fleet})
    }
    metrics["network_note"] = (
        "No positioning flights; aircraft at airports without outbound routes in route map "
        "remain unschedulable until a return leg exists (network constraint)."
    )
    return metrics


def main() -> int:
    scenarios: list[tuple[int, float]] = [
        (6, 0.17),
        (8, 0.15),
        (10, 0.15),
        (12, 0.15),
        (14, 0.14),
        (16, 0.13),
        (18, 0.12),
        (20, 0.12),
        (24, 0.10),
        (12, 0.25),
    ]
    results = [run_experiment(size, long_haul_share=share) for size, share in scenarios]
    report_path = REPO_ROOT / "reports" / "e02-fleet-sizing-experiment.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(results, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    for row in results:
        print(
            f"fleet={row['fleet_size']:2d} lh_share={row['long_haul_share']:.2f} "
            f"scheduled={row['scheduled']:3d}/{row['requested']} "
            f"fulfilment={row['fulfilment_rate']:.2%} "
            f"util={row['mean_aircraft_utilisation_ratio']:.2f} "
            f"rot={row['rotation_continuity']} ta={row['turnaround_compliance']} "
            f"t={row['runtime_seconds']}s"
        )
    print(f"Wrote {report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
