"""Error metrics. Energies are relative and in kcal/mol, angles in degrees."""

from __future__ import annotations

import numpy as np
from numpy.typing import ArrayLike
from scipy.stats import spearmanr


def _paired(predicted: ArrayLike, reference: ArrayLike) -> tuple[np.ndarray, np.ndarray]:
    pred = np.asarray(predicted, dtype=np.float64)
    ref = np.asarray(reference, dtype=np.float64)
    if pred.shape != ref.shape:
        raise ValueError(f"shape mismatch: {pred.shape} and {ref.shape}")
    if pred.size == 0:
        raise ValueError("no conformers")
    return pred, ref


def mae(predicted: ArrayLike, reference: ArrayLike) -> float:
    """Mean absolute error, kcal/mol."""
    pred, ref = _paired(predicted, reference)
    return float(np.abs(pred - ref).mean())


def rmse(predicted: ArrayLike, reference: ArrayLike) -> float:
    """Root mean square error, kcal/mol."""
    pred, ref = _paired(predicted, reference)
    return float(np.sqrt(((pred - ref) ** 2).mean()))


def bias(predicted: ArrayLike, reference: ArrayLike) -> float:
    """Mean signed error, kcal/mol. Negative means strain is underestimated."""
    pred, ref = _paired(predicted, reference)
    return float((pred - ref).mean())


def spearman(predicted: ArrayLike, reference: ArrayLike) -> float:
    """Spearman rank correlation, dimensionless. NaN for constant input."""
    pred, ref = _paired(predicted, reference)
    if pred.size < 3 or np.ptp(pred) == 0 or np.ptp(ref) == 0:
        return float("nan")
    return float(spearmanr(pred, ref).statistic)


def barrier_height(profile: ArrayLike) -> float:
    """Highest minus lowest energy along one torsion scan, kcal/mol."""
    return float(np.ptp(np.asarray(profile, dtype=np.float64)))


def barrier_error(predicted: ArrayLike, reference: ArrayLike) -> float:
    """Signed error in barrier height for one torsion scan, kcal/mol."""
    pred, ref = _paired(predicted, reference)
    return barrier_height(pred) - barrier_height(ref)


def angular_distance(a: ArrayLike, b: ArrayLike, period: float = 360.0) -> np.ndarray:
    """Smallest separation between two angles, degrees."""
    diff = np.abs(np.asarray(a, dtype=np.float64) - np.asarray(b, dtype=np.float64)) % period
    return np.minimum(diff, period - diff)


def minimum_location_error(
    angles: ArrayLike,
    predicted: ArrayLike,
    reference: ArrayLike,
    degeneracy: float = 0.1,
) -> float:
    """Distance from the predicted minimum to the nearest true minimum, degrees.

    Symmetric torsions have several equivalent minima, so every reference point
    within ``degeneracy`` kcal/mol of the lowest one counts as a true minimum.
    """
    pred, ref = _paired(predicted, reference)
    theta = np.asarray(angles, dtype=np.float64)
    true_minima = theta[ref <= ref.min() + degeneracy]
    return float(angular_distance(theta[int(pred.argmin())], true_minima).min())
