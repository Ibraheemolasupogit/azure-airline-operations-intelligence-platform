"""Narrow exclusions for static repository security scans.

Scans must skip local dependency environments and tool caches while continuing to
inspect repository-owned source, docs, infrastructure references, and workflows.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

EXCLUDED_PATH_PARTS = frozenset(
    {
        ".git",
        ".mypy_cache",
        ".pytest_cache",
        ".ruff_cache",
        ".venv",
        "__pycache__",
        "build",
        "dist",
        "node_modules",
        "venv",
    }
)


def is_excluded_scan_path(path: Path, root: Path) -> bool:
    """Return True when a path should not be treated as repository-owned scan surface."""
    try:
        relative = path.relative_to(root)
    except ValueError:
        return True
    for part in relative.parts:
        if part in EXCLUDED_PATH_PARTS:
            return True
        if part.endswith(".egg-info"):
            return True
    return False


def iter_scannable_rglob(root: Path, pattern: str) -> Iterator[Path]:
    """Yield files matching pattern, excluding dependency environments and caches."""
    for path in root.rglob(pattern):
        if path.is_file() and not is_excluded_scan_path(path, root):
            yield path
