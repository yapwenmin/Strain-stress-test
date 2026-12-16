"""Geometry handling for the demo."""

from __future__ import annotations

import numpy as np
from rdkit import Chem
from scipy.spatial.transform import Rotation

from strain_bench.export import align, larger_side


def test_larger_side_of_a_chain_bond() -> None:
    chain = Chem.MolFromSmiles("CCOCCC")
    assert larger_side(chain, 1, 2) == [2, 3, 4, 5]


def test_align_removes_tumbling_but_keeps_shape() -> None:
    rng = np.random.default_rng(0)
    shape = rng.normal(size=(8, 3))
    turns = Rotation.random(5, random_state=1)
    shifts = rng.normal(size=(5, 1, 3))
    tumbled = np.stack([turn.apply(shape) for turn in turns]) + shifts
    tumbled[3, 7] += 0.5
    aligned = align(tumbled, list(range(7)), 0)
    assert np.allclose(aligned[:, :7], tumbled[0, :7])
    before = np.linalg.norm(tumbled[3, 7] - tumbled[3, :7], axis=1)
    after = np.linalg.norm(aligned[3, 7] - aligned[3, :7], axis=1)
    assert np.allclose(before, after)
