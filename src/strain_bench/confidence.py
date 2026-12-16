"""Does a cheap signal predict when a model is wrong?"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike
from scipy.stats import spearmanr


def ensemble_spread(member_energies: ArrayLike) -> np.ndarray:
    """Sample standard deviation across ensemble members, kcal/mol.

    ``member_energies`` has shape (members, conformers) and must already be
    relative to the reference geometry *within each member*. The spread of
    absolute energies is dominated by per-member offsets that cancel in strain.
    """
    values = np.asarray(member_energies, dtype=np.float64)
    if values.ndim != 2 or values.shape[0] < 2:
        raise ValueError("expected at least two members, shape (members, conformers)")
    return values.std(axis=0, ddof=1)


def rank_correlation(signal: ArrayLike, absolute_error: ArrayLike) -> float:
    """Spearman correlation between a confidence signal and absolute error."""
    return float(spearmanr(np.asarray(signal), np.asarray(absolute_error)).statistic)


def partial_rank_correlation(
    signal: ArrayLike, absolute_error: ArrayLike, control: ArrayLike
) -> float:
    """Rank correlation of signal and error with a third variable held fixed.

    Spread and error both grow with strain. Controlling for strain asks whether
    the signal knows anything beyond "this geometry is distorted".
    """
    r_se = rank_correlation(signal, absolute_error)
    r_sc = rank_correlation(signal, control)
    r_ec = rank_correlation(absolute_error, control)
    return float((r_se - r_sc * r_ec) / np.sqrt((1 - r_sc**2) * (1 - r_ec**2)))


@dataclass(frozen=True)
class Routing:
    """Outcome of sending the least certain conformers to a slow calculation."""

    threshold: float  #: spread above which a conformer is routed, kcal/mol
    fraction_routed: float
    mae_all: float  #: kcal/mol, nothing routed
    mae_kept: float  #: kcal/mol, on conformers still handled by the fast model
    mae_kept_random: float  #: kcal/mol, expected if the same number were routed at random
    mae_kept_oracle: float  #: kcal/mol, if the truly worst conformers were routed


def route(signal: ArrayLike, absolute_error: ArrayLike, fraction: float) -> Routing:
    """Route the ``fraction`` of conformers with the largest signal."""
    if not 0 < fraction < 1:
        raise ValueError("fraction must be between 0 and 1")
    spread = np.asarray(signal, dtype=np.float64)
    error = np.asarray(absolute_error, dtype=np.float64)
    n_routed = max(1, round(fraction * len(error)))
    order = np.argsort(-spread, kind="stable")
    kept = order[n_routed:]
    return Routing(
        threshold=float(spread[order[n_routed - 1]]),
        fraction_routed=n_routed / len(error),
        mae_all=float(error.mean()),
        mae_kept=float(error[kept].mean()),
        mae_kept_random=float(error.mean()),
        mae_kept_oracle=float(np.sort(error)[: len(error) - n_routed].mean()),
    )
