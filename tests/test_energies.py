"""Unit conversion and relative energies, the likeliest place for a silent bug."""

from __future__ import annotations

import ase.units
import numpy as np
import pytest

from strain_bench.energies import (
    ev_to_kcal,
    hartree_to_kcal,
    kcal_to_ev,
    relative_energies,
)


def test_conversions_match_ase() -> None:
    assert hartree_to_kcal(1.0) == pytest.approx(
        ase.units.Hartree / (ase.units.kcal / ase.units.mol), rel=1e-6
    )
    assert ev_to_kcal(1.0) == pytest.approx(ase.units.mol / ase.units.kcal, rel=1e-6)


def test_ev_round_trip() -> None:
    values = np.array([-3.2, 0.0, 17.5])
    np.testing.assert_allclose(ev_to_kcal(kcal_to_ev(values)), values)


def test_reference_geometry_becomes_zero() -> None:
    result = relative_energies([-10.0, -12.0, -7.0], reference_index=1)
    np.testing.assert_allclose(result, [2.0, 0.0, 5.0])


def test_reference_is_the_named_geometry_not_the_lowest() -> None:
    # A method may place another geometry below the reference. That must show
    # up as a negative strain energy, not be shifted away.
    result = relative_energies([-10.0, -12.0, -7.0], reference_index=0)
    np.testing.assert_allclose(result, [0.0, -2.0, 3.0])


def test_offsets_cancel_per_member() -> None:
    members = np.array([[1.0, 2.0, 4.0], [101.0, 102.0, 104.0]])
    result = relative_energies(members, reference_index=0)
    np.testing.assert_allclose(result[0], result[1])


@pytest.mark.parametrize("index", [-1, 3])
def test_invalid_reference_is_rejected(index: int) -> None:
    with pytest.raises(IndexError):
        relative_energies([1.0, 2.0, 3.0], reference_index=index)
