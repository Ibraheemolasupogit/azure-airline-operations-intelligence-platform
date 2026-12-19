from __future__ import annotations

import csv
from pathlib import Path

import pytest

from airline_operations_intelligence.data_generation.config import load_generation_config, with_overrides
from airline_operations_intelligence.data_generation.orchestrator import generate_data
from airline_operations_intelligence.delay_prediction.config import load_delay_prediction_config
from airline_operations_intelligence.delay_prediction.discovery import discover_delay_prediction_source
from airline_operations_intelligence.delay_prediction.features import build_model_table
from airline_operations_intelligence.validation.config import load_validation_config
from airline_operations_intelligence.validation.config import with_overrides as val_overrides
from airline_operations_intelligence.validation.pipeline import validate_data


def _delay_history_counts(delays: list[dict[str, str]]) -> tuple[int, int, int]:
    delayed = 0
    on_time = 0
    cancelled = 0
    for row in delays:
        if row["cancelled_flag"] in {"True", "true", "1"}:
            cancelled += 1
            continue
        minutes = int(row["departure_delay_minutes"])
        if minutes >= 15:
            delayed += 1
        else:
            on_time += 1
    return delayed, on_time, cancelled


def test_delay_history_and_ml_partitions_retain_both_classes_across_seeds(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.chdir(tmp_path)
    repo = Path(__file__).resolve().parents[2]
    for seed in (42, 7, 99, 2025):
        config = with_overrides(
            load_generation_config(repo / "configs/data_generation.yaml"),
            seed=seed,
            output_root=Path("data/raw"),
            overwrite=True,
        )
        generation = generate_data(config, run_id=f"delay-seed-{seed}")
        delays = list(csv.DictReader((generation.run_dir / "delay_history.csv").open(encoding="utf-8")))
        delayed, on_time, _ = _delay_history_counts(delays)
        assert delayed >= 1
        assert on_time >= 1
        assert delayed + on_time == len(delays) - sum(
            1 for row in delays if row["cancelled_flag"] in {"True", "true", "1"}
        )

        validation = validate_data(
            source_run_dir=generation.run_dir,
            config=val_overrides(load_validation_config(repo / "configs/validation.yaml"), overwrite=True),
            validation_run_id=f"delay-seed-{seed}",
        )
        ml_config = load_delay_prediction_config(repo / "configs/delay_prediction.yaml")
        source = discover_delay_prediction_source(validation.report_dir, ml_config)
        rows, _ = build_model_table(source, ml_config)
        ml_delayed = sum(row.target for row in rows)
        ml_on_time = len(rows) - ml_delayed
        assert ml_delayed >= 1
        assert ml_on_time >= 1
