"""Loader schema, so an upstream format change fails loudly."""

from __future__ import annotations

from pathlib import Path

import numpy as np

from strain_bench.datasets import load_torsionnet500, load_wiggle150

IN_SCOPE = {1, 6, 7, 8, 9, 16, 17}


def test_wiggle150_schema(raw_dir: Path) -> None:
    sets = load_wiggle150(raw_dir)
    assert [s.molecule for s in sets] == ["adenosine", "benzylpenicillin", "efavirenz"]
    for molecule in sets:
        assert len(molecule) == 51
        assert molecule.conformers[molecule.reference_index].endswith("_00")
        assert set(molecule.numbers) <= IN_SCOPE
    assert max(s.reference_energy.max() for s in sets) < 200


def test_torsionnet500_schema(raw_dir: Path) -> None:
    sets = load_torsionnet500(raw_dir)
    assert len(sets) == 500
    for molecule in sets:
        assert molecule.torsion_angle is not None
        np.testing.assert_array_equal(molecule.torsion_angle, np.arange(-165, 181, 15))
        assert set(molecule.numbers) <= IN_SCOPE
        assert molecule.reference_energy.max() < 30
