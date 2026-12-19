from __future__ import annotations

import importlib.util
from pathlib import Path


def test_excluded_paths_skip_dependency_environments_but_detect_repo_owned_secrets(
    tmp_path: Path,
) -> None:
    boundaries = _boundaries_module()

    (tmp_path / ".venv" / "lib").mkdir(parents=True)
    (tmp_path / ".venv" / "lib" / "cacert.pem").write_text("pem", encoding="utf-8")
    (tmp_path / "infra").mkdir()
    (tmp_path / "infra" / "leaked.pem").write_text("pem", encoding="utf-8")
    (tmp_path / ".env").write_text("SECRET=x", encoding="utf-8")

    assert boundaries.is_excluded_scan_path(tmp_path / ".venv/lib/cacert.pem", tmp_path)
    assert not boundaries.is_excluded_scan_path(tmp_path / "infra/leaked.pem", tmp_path)

    pem_hits = {path.relative_to(tmp_path).as_posix() for path in boundaries.iter_scannable_rglob(tmp_path, "*.pem")}
    env_hits = {path.relative_to(tmp_path).as_posix() for path in boundaries.iter_scannable_rglob(tmp_path, ".env")}

    assert pem_hits == {"infra/leaked.pem"}
    assert env_hits == {".env"}


def test_portfolio_secret_scan_respects_scan_boundaries(tmp_path: Path) -> None:
    portfolio = _portfolio_validator_module()
    (tmp_path / ".venv").mkdir()
    (tmp_path / ".venv" / ".env").write_text("ignored", encoding="utf-8")
    (tmp_path / ".env").write_text("present", encoding="utf-8")

    failures: list[str] = []
    portfolio._validate_secret_like_files(tmp_path, failures)

    assert failures == ["secret or environment-specific file present: .env"]


def test_azure_validator_passes_with_project_venv_present() -> None:
    root = _repo_root()
    venv = root / ".venv"
    venv.mkdir(exist_ok=True)
    (venv / "lib" / "dummy").mkdir(parents=True, exist_ok=True)
    (venv / "lib" / "dummy" / "cacert.pem").write_text("not-a-repo-secret", encoding="utf-8")

    try:
        assert _azure_validator_module().validate(root) == []
    finally:
        (venv / "lib" / "dummy" / "cacert.pem").unlink(missing_ok=True)


def _boundaries_module():
    return _load_module("validation_scan_boundaries", _repo_root() / "scripts/validation_scan_boundaries.py")


def _azure_validator_module():
    return _load_module("validate_azure_architecture", _repo_root() / "scripts/validate_azure_architecture.py")


def _portfolio_validator_module():
    return _load_module("validate_portfolio_readiness", _repo_root() / "scripts/validate_portfolio_readiness.py")


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]
