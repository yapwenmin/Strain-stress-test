"""Internal coordinates and distortion classification."""

from __future__ import annotations

import numpy as np
import pytest
from ase import Atoms
from rdkit import Chem
from rdkit.Chem import AllChem, rdMolTransforms

from strain_bench.geometry import (
    CLASSES,
    angles,
    dihedrals,
    distances,
    enumerate_coordinates,
    estimate_strain,
)


def embed(smiles: str) -> tuple[Chem.Mol, np.ndarray]:
    mol = Chem.AddHs(Chem.MolFromSmiles(smiles))
    AllChem.EmbedMolecule(mol, randomSeed=7)
    AllChem.MMFFOptimizeMolecule(mol)
    return mol, mol.GetConformer().GetPositions()


def dominant(mol: Chem.Mol, relaxed: np.ndarray, distorted: np.ndarray) -> str:
    return estimate_strain(mol, np.stack([relaxed, distorted]), 0).dominant[1]


def moved(mol: Chem.Mol) -> np.ndarray:
    return mol.GetConformer().GetPositions().copy()


def test_coordinates_match_ase() -> None:
    _, positions = embed("CC(=O)NC1CCCCC1Cl")
    atoms = Atoms("X" * len(positions), positions)
    frame = positions[None]
    assert distances(frame, np.array([[0, 1]]))[0, 0] == pytest.approx(atoms.get_distance(0, 1))
    assert np.degrees(angles(frame, np.array([[0, 1, 3]])))[0, 0] == pytest.approx(
        atoms.get_angle(0, 1, 3)
    )
    ours = np.degrees(dihedrals(frame, np.array([[0, 1, 3, 4]])))[0, 0]
    assert ours % 360 == pytest.approx(atoms.get_dihedral(0, 1, 3, 4) % 360)


def test_every_coordinate_of_ethane_is_found() -> None:
    mol, _ = embed("CC")
    sizes = [len(c.atoms) for c in enumerate_coordinates(mol)]
    assert (sizes.count(2), sizes.count(3), sizes.count(4)) == (7, 12, 9)


def test_bond_stretch() -> None:
    mol, relaxed = embed("CCCC")
    rdMolTransforms.SetBondLength(mol.GetConformer(), 1, 2, 1.80)
    assert dominant(mol, relaxed, moved(mol)) == "bond"


def test_angle_bend() -> None:
    mol, relaxed = embed("CCC")
    rdMolTransforms.SetAngleDeg(mol.GetConformer(), 0, 1, 2, 140.0)
    assert dominant(mol, relaxed, moved(mol)) == "angle"


def test_substituent_rotation_is_a_dihedral() -> None:
    mol, relaxed = embed("c1ccccc1-c1ccccc1")
    bond = next(
        b
        for b in mol.GetBonds()
        if not b.IsInRing() and b.GetBeginAtom().GetIsAromatic() and b.GetEndAtom().GetIsAromatic()
    )
    j, k = bond.GetBeginAtom(), bond.GetEndAtom()
    i = next(a.GetIdx() for a in j.GetNeighbors() if a.GetIdx() != k.GetIdx())
    m = next(a.GetIdx() for a in k.GetNeighbors() if a.GetIdx() != j.GetIdx())
    conf = mol.GetConformer()
    start = rdMolTransforms.GetDihedralDeg(conf, i, j.GetIdx(), k.GetIdx(), m)
    rdMolTransforms.SetDihedralDeg(conf, i, j.GetIdx(), k.GetIdx(), m, start + 45)
    assert dominant(mol, relaxed, moved(mol)) == "dihedral"


def test_ring_pucker_is_not_a_dihedral() -> None:
    # Folding a benzene ring changes dihedral angles, but it is a ring deformation.
    mol, relaxed = embed("c1ccccc1")
    folded = relaxed.copy()
    centre = relaxed[:6].mean(axis=0)
    normal = np.cross(relaxed[0] - centre, relaxed[1] - centre)
    normal /= np.linalg.norm(normal)
    for atom in (0, 3):
        hydrogen = next(
            n.GetIdx() for n in mol.GetAtomWithIdx(atom).GetNeighbors() if n.GetAtomicNum() == 1
        )
        folded[[atom, hydrogen]] += 0.35 * normal
    assert dominant(mol, relaxed, folded) == "ring"


def test_symmetric_methyl_rotation_costs_nothing() -> None:
    mol, relaxed = embed("CC")
    conf = mol.GetConformer()
    start = rdMolTransforms.GetDihedralDeg(conf, 2, 0, 1, 5)
    rdMolTransforms.SetDihedralDeg(conf, 2, 0, 1, 5, start + 120)
    estimate = estimate_strain(mol, np.stack([relaxed, moved(mol)]), 0)
    assert estimate.by_class[1].sum() == pytest.approx(0, abs=0.1)


def test_rigid_motion_costs_nothing_and_atoms_sum_to_total() -> None:
    mol, relaxed = embed("CC(=O)Nc1ccccc1")
    rotation, _ = np.linalg.qr(np.random.default_rng(3).normal(size=(3, 3)))
    rotation *= np.sign(np.linalg.det(rotation))
    noisy = relaxed + np.random.default_rng(4).normal(scale=0.05, size=relaxed.shape)
    estimate = estimate_strain(mol, np.stack([relaxed, relaxed @ rotation.T + 5, noisy]), 0)
    np.testing.assert_allclose(estimate.by_class[:2], 0, atol=1e-8)
    np.testing.assert_allclose(estimate.by_atom.sum(1), estimate.by_class.sum(1))
    assert estimate.by_class.shape == (3, len(CLASSES))
