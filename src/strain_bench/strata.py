"""Strain bins and stratified summaries."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import pandas as pd

from strain_bench import metrics

#: Upper edges in kcal/mol. The four lowest bins cover torsion scans and the
#: range seen in bound ligands. Wiggle150 sits almost entirely above
#: 50 kcal/mol, so a single "above 30" bin would not resolve it.
BIN_EDGES: tuple[float, ...] = (0.0, 5.0, 15.0, 30.0, 75.0, 100.0, 125.0, np.inf)
BIN_LABELS: tuple[str, ...] = (
    "0-5",
    "5-15",
    "15-30",
    "30-75",
    "75-100",
    "100-125",
    ">125",
)

#: Cells with fewer conformers are reported but flagged as thin.
THIN_CELL = 10


def strain_bin(reference_energy: pd.Series) -> pd.Series:
    """Assign each relative reference energy (kcal/mol) to a half-open bin [lo, hi)."""
    if (reference_energy < 0).any():
        raise ValueError("relative reference energies must be non-negative")
    binned = pd.cut(reference_energy, bins=list(BIN_EDGES), labels=list(BIN_LABELS), right=False)
    return binned


def summarise(frame: pd.DataFrame, by: Sequence[str]) -> pd.DataFrame:
    """Core metrics for every group in ``by``.

    ``frame`` needs ``energy`` and ``reference_energy`` in kcal/mol. The result
    has one row per group with the number of conformers behind it.
    """
    rows = []
    for key, group in frame.groupby(list(by), observed=True, sort=True):
        pred, ref = group["energy"].to_numpy(), group["reference_energy"].to_numpy()
        rows.append(
            dict(zip(by, key, strict=True))
            | {
                "n": len(group),
                "n_molecules": group["molecule"].nunique(),
                "mean_strain": float(ref.mean()),
                "mae": metrics.mae(pred, ref),
                "rmse": metrics.rmse(pred, ref),
                "bias": metrics.bias(pred, ref),
                "spearman": metrics.spearman(pred, ref),
                "thin": len(group) < THIN_CELL,
            }
        )
    return pd.DataFrame(rows)


def cluster_bootstrap_mae(
    frame: pd.DataFrame, n_resamples: int = 1000, seed: int = 0
) -> tuple[float, float]:
    """95% interval for the MAE, kcal/mol, resampling whole molecules.

    Conformers of one molecule are correlated, so resampling conformers would
    give intervals that are too narrow. With fewer than five molecules there is
    nothing meaningful to resample and conformers are used instead.
    """
    rng = np.random.default_rng(seed)
    error = (frame["energy"] - frame["reference_energy"]).abs()
    if frame["molecule"].nunique() >= 5:
        grouped = error.groupby(frame["molecule"])
        total, count = grouped.sum().to_numpy(), grouped.count().to_numpy()
    else:
        total, count = error.to_numpy(), np.ones(len(error))
    pick = rng.integers(0, len(total), size=(n_resamples, len(total)))
    means = total[pick].sum(axis=1) / count[pick].sum(axis=1)
    low, high = np.percentile(means, [2.5, 97.5])
    return float(low), float(high)
