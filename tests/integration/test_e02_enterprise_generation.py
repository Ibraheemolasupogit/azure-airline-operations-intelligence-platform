from __future__ import annotations

from pathlib import Path

import pytest

from airline_operations_intelligence.data_generation.config import load_generation_config, with_overrides
from airline_operations_intelligence.data_generation.orchestrator import generate_data
from airline_operations_intelligence.validation.config import load_validation_config
from airline_operations_intelligence.validation.config import with_overrides as validation_overrides
from airline_operations_intelligence.validation.pipeline import validate_data
from airline_operations_intelligence.validation.schemas import OPTIONAL_ENTERPRISE_DATASET_NAMES


def test_enterprise_profile_generation_and_validation(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    repo = Path(__file__).resolve().parents[2]
    config = load_generation_config(repo / "configs/data_generation_enterprise.yaml")
    validation_config = load_validation_config(repo / "configs/validation.yaml")

    generation = generate_data(
        with_overrides(config, output_root=Path("data/raw"), overwrite=True),
        run_id="enterprise-integration",
    )
    for filename in OPTIONAL_ENTERPRISE_DATASET_NAMES:
        assert (generation.run_dir / filename).exists(), filename

    validation = validate_data(
        source_run_dir=generation.run_dir,
        config=validation_overrides(validation_config, overwrite=True),
        validation_run_id="enterprise-integration",
    )
    assert validation.overall_status == "passed"
