"""Shared paths and fixtures."""

from __future__ import annotations

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def raw_dir() -> Path:
    """Directory with the downloaded datasets, or skip if they are absent."""
    path = ROOT / "data" / "raw"
    if not (path / "wiggle150_structures.xyz").exists():
        pytest.skip("raw data missing, run scripts/01_fetch_data.py")
    return path


@pytest.fixture(scope="session")
def benchmark_file() -> Path:
    """The committed results file."""
    path = ROOT / "results" / "benchmark.parquet"
    if not path.exists():
        pytest.skip("results missing, run scripts/02_run_benchmark.py")
    return path
