"""The gate: committed results must match the published numbers.

Until this passes, nothing else in the repository means anything.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from strain_bench import metrics, published

#: kcal/mol. The published energies are rounded to 1e-5 Hartree or better.
PER_CONFORMER_TOLERANCE = 0.01


@pytest.fixture(scope="module")
def results(benchmark_file: Path) -> pd.DataFrame:
    frame = pd.read_parquet(benchmark_file)
    return frame[~frame["is_reference"]]


@pytest.mark.parametrize("method", list(published.WIGGLE150))
def test_wiggle150_averages(results: pd.DataFrame, method: str) -> None:
    wiggle = results[results["dataset"] == "wiggle150"]
    ours = published.comparable_energy(wiggle, method)
    reference = wiggle[wiggle["method"] == method].set_index("conformer")["reference_energy"]
    mae, rmse = published.WIGGLE150[method]
    digits = 1 if mae >= 10 else 2
    assert len(ours) == 150
    assert round(metrics.mae(ours, reference), digits) == mae
    assert round(metrics.rmse(ours, reference), digits) == rmse


@pytest.mark.parametrize("method", list(published.WIGGLE150))
def test_wiggle150_every_conformer(results: pd.DataFrame, raw_dir: Path, method: str) -> None:
    ours = published.comparable_energy(results[results["dataset"] == "wiggle150"], method)
    theirs = published.wiggle150_energies(raw_dir)[method].loc[ours.index]
    assert np.abs(ours - theirs).max() < PER_CONFORMER_TOLERANCE
