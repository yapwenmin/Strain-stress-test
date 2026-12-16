"""Unit conversion and relative-energy handling.

Every energy that leaves this module is in kcal/mol and relative to a named
reference geometry of the same molecule. Absolute energies are not comparable
across methods, so they are never reported.
"""

from __future__ import annotations

import numpy as np
from numpy.typing import ArrayLike, NDArray

#: CODATA 2018 conversion factors.
KCAL_PER_MOL_PER_HARTREE = 627.5094740631
EV_PER_HARTREE = 27.211386245988
KCAL_PER_MOL_PER_EV = KCAL_PER_MOL_PER_HARTREE / EV_PER_HARTREE

FloatArray = NDArray[np.float64]


def hartree_to_kcal(energy: ArrayLike) -> FloatArray:
    """Convert Hartree to kcal/mol."""
    return np.asarray(energy, dtype=np.float64) * KCAL_PER_MOL_PER_HARTREE


def hartree_to_ev(energy: ArrayLike) -> FloatArray:
    """Convert Hartree to eV."""
    return np.asarray(energy, dtype=np.float64) * EV_PER_HARTREE


def ev_to_kcal(energy: ArrayLike) -> FloatArray:
    """Convert eV to kcal/mol."""
    return np.asarray(energy, dtype=np.float64) * KCAL_PER_MOL_PER_EV


def kcal_to_ev(energy: ArrayLike) -> FloatArray:
    """Convert kcal/mol to eV."""
    return np.asarray(energy, dtype=np.float64) / KCAL_PER_MOL_PER_EV


def relative_energies(energies: ArrayLike, reference_index: int) -> FloatArray:
    """Subtract the energy of one geometry from every geometry of a molecule.

    The same ``reference_index`` must be used for the method and for the
    reference data. Letting each method pick its own minimum instead hides
    errors in the location of the minimum and shifts every other error.

    Parameters
    ----------
    energies
        Energies of one molecule, any unit, conformers along the last axis.
    reference_index
        Position of the relaxed reference geometry along the last axis.

    Returns
    -------
    FloatArray
        Relative energies in the unit of ``energies``.
    """
    values = np.asarray(energies, dtype=np.float64)
    n_conformers = values.shape[-1]
    if not 0 <= reference_index < n_conformers:
        raise IndexError(f"reference index {reference_index} outside 0..{n_conformers - 1}")
    return values - values[..., [reference_index]]
