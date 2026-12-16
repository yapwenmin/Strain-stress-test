"""Internal coordinates, distortion classes and per-atom strain estimates.

Each internal coordinate is compared with its value in the relaxed reference
geometry and the deviation is turned into an approximate energy with one
generic force constant per coordinate type. That puts bond, angle and dihedral
changes on a common scale, so "which kind of distortion dominates" has a
definite answer. The estimate is a ruler for geometry, not an energy method: it
ignores nonbonded contacts and is never used as a benchmark entry.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray
from rdkit import Chem

FloatArray = NDArray[np.float64]

CLASSES: tuple[str, ...] = ("bond", "angle", "dihedral", "ring")
CLASS_LABELS: dict[str, str] = {
    "bond": "Bond stretch",
    "angle": "Angle bend",
    "dihedral": "Dihedral rotation",
    "ring": "Ring deformation",
}

# Generic constants of the size used by classical force fields.
# Bonds: E = k dr^2, k in kcal/mol/A^2.
BOND_K_HYDROGEN = 340.0
BOND_K_BY_ORDER = {1.0: 310.0, 1.5: 450.0, 2.0: 570.0, 3.0: 1000.0}
# Angles: E = k dtheta^2, k in kcal/mol/rad^2.
ANGLE_K_HYDROGEN = 40.0
ANGLE_K_HEAVY = 63.0
# Dihedrals: E = V/2 (1 - cos(n dphi)), V in kcal/mol per rotatable bond.
TORSION_AROMATIC = (28.0, 2)
TORSION_DOUBLE = (45.0, 2)
TORSION_AMIDE = (20.0, 2)
TORSION_CONJUGATED = (5.0, 2)
TORSION_SINGLE = (3.0, 3)
#: A dihedral is undefined when three of its atoms are collinear.
LINEAR_ANGLE_DEGREES = 170.0


@dataclass(frozen=True)
class Coordinate:
    """One internal coordinate of the molecular graph."""

    atoms: tuple[int, ...]
    cls: str  #: one of ``CLASSES``
    constant: float  #: force constant or barrier, see module constants
    periodicity: int = 0  #: zero for bonds and angles


def _torsion_parameters(bond: Chem.Bond) -> tuple[float, int]:
    """Barrier (kcal/mol) and periodicity for rotation about one bond."""
    if bond.GetIsAromatic():
        return TORSION_AROMATIC
    if bond.GetBondType() == Chem.BondType.DOUBLE:
        return TORSION_DOUBLE
    begin, end = bond.GetBeginAtom(), bond.GetEndAtom()
    for nitrogen, carbon in ((begin, end), (end, begin)):
        if nitrogen.GetAtomicNum() == 7 and carbon.GetAtomicNum() == 6:
            for other in carbon.GetBonds():
                partner = other.GetOtherAtom(carbon).GetAtomicNum()
                if other.GetBondType() == Chem.BondType.DOUBLE and partner in (8, 16):
                    return TORSION_AMIDE
    sp2 = Chem.HybridizationType.SP2
    if begin.GetHybridization() == sp2 and end.GetHybridization() == sp2:
        return TORSION_CONJUGATED
    return TORSION_SINGLE


def enumerate_coordinates(mol: Chem.Mol) -> list[Coordinate]:
    """All bonds, angles and proper dihedrals of the molecular graph.

    An angle belongs to the ring class when its three atoms share a ring. A
    dihedral belongs to the ring class when its central bond is in a ring,
    because turning about a ring bond puckers the ring instead of rotating a
    substituent.
    """
    mol = Chem.Mol(mol)
    Chem.SanitizeMol(mol)
    rings = [frozenset(ring) for ring in mol.GetRingInfo().AtomRings()]
    coordinates = []

    for bond in mol.GetBonds():
        i, j = bond.GetBeginAtomIdx(), bond.GetEndAtomIdx()
        has_h = 1 in (bond.GetBeginAtom().GetAtomicNum(), bond.GetEndAtom().GetAtomicNum())
        k = BOND_K_HYDROGEN if has_h else BOND_K_BY_ORDER[bond.GetBondTypeAsDouble()]
        coordinates.append(Coordinate((i, j), "bond", k))

    for centre in mol.GetAtoms():
        neighbours = sorted(atom.GetIdx() for atom in centre.GetNeighbors())
        for position, i in enumerate(neighbours):
            for j in neighbours[position + 1 :]:
                atoms = (i, centre.GetIdx(), j)
                has_h = any(mol.GetAtomWithIdx(a).GetAtomicNum() == 1 for a in (i, j))
                in_ring = any(ring.issuperset(atoms) for ring in rings)
                coordinates.append(
                    Coordinate(
                        atoms,
                        "ring" if in_ring else "angle",
                        ANGLE_K_HYDROGEN if has_h else ANGLE_K_HEAVY,
                    )
                )

    for bond in mol.GetBonds():
        j, k_atom = bond.GetBeginAtom(), bond.GetEndAtom()
        ends = [
            (a.GetIdx(), b.GetIdx())
            for a in j.GetNeighbors()
            for b in k_atom.GetNeighbors()
            if a.GetIdx() != k_atom.GetIdx()
            and b.GetIdx() != j.GetIdx()
            and a.GetIdx() != b.GetIdx()
        ]
        if not ends:
            continue
        barrier, periodicity = _torsion_parameters(bond)
        cls = "ring" if bond.IsInRing() else "dihedral"
        for a, b in ends:
            coordinates.append(
                Coordinate(
                    (a, j.GetIdx(), k_atom.GetIdx(), b), cls, barrier / len(ends), periodicity
                )
            )
    return coordinates


def distances(positions: FloatArray, atoms: NDArray[np.int64]) -> FloatArray:
    """Bond lengths in Angstrom, shape (conformers, bonds)."""
    return np.linalg.norm(positions[:, atoms[:, 0]] - positions[:, atoms[:, 1]], axis=-1)


def angles(positions: FloatArray, atoms: NDArray[np.int64]) -> FloatArray:
    """Bond angles in radians, shape (conformers, angles)."""
    u = positions[:, atoms[:, 0]] - positions[:, atoms[:, 1]]
    v = positions[:, atoms[:, 2]] - positions[:, atoms[:, 1]]
    cosine = (u * v).sum(-1) / (np.linalg.norm(u, axis=-1) * np.linalg.norm(v, axis=-1))
    return np.arccos(np.clip(cosine, -1.0, 1.0))


def dihedrals(positions: FloatArray, atoms: NDArray[np.int64]) -> FloatArray:
    """Dihedral angles in radians in (-pi, pi], IUPAC sign, shape (conformers, dihedrals)."""
    p = [positions[:, atoms[:, column]] for column in range(4)]
    b0, b1, b2 = p[0] - p[1], p[2] - p[1], p[3] - p[2]
    axis = b1 / np.linalg.norm(b1, axis=-1, keepdims=True)
    v = b0 - (b0 * axis).sum(-1, keepdims=True) * axis
    w = b2 - (b2 * axis).sum(-1, keepdims=True) * axis
    return np.arctan2((np.cross(axis, v) * w).sum(-1), (v * w).sum(-1))


@dataclass(frozen=True)
class StrainEstimate:
    """Geometric strain estimates for every conformer of one molecule, kcal/mol."""

    by_class: FloatArray  #: (conformers, len(CLASSES))
    by_atom: FloatArray  #: (conformers, atoms)

    @property
    def dominant(self) -> list[str]:
        """Name of the class with the largest estimated strain per conformer."""
        return [CLASSES[index] for index in self.by_class.argmax(axis=1)]


def _coordinate_energies(
    positions: FloatArray, reference: FloatArray, group: list[Coordinate]
) -> FloatArray:
    """Estimated energy of every coordinate in a group of equal length, kcal/mol."""
    atoms = np.array([c.atoms for c in group])
    constant = np.array([c.constant for c in group])
    if atoms.shape[1] == 2:
        return constant * (distances(positions, atoms) - distances(reference, atoms)) ** 2
    if atoms.shape[1] == 3:
        return constant * (angles(positions, atoms) - angles(reference, atoms)) ** 2
    periodicity = np.array([c.periodicity for c in group])
    delta = dihedrals(positions, atoms) - dihedrals(reference, atoms)
    energy = constant / 2 * (1 - np.cos(periodicity * delta))
    limit = np.radians(LINEAR_ANGLE_DEGREES)
    for frame in (positions, reference):
        for columns in ([0, 1, 2], [1, 2, 3]):
            energy = np.where(angles(frame, atoms[:, columns]) > limit, 0.0, energy)
    return energy


def estimate_strain(mol: Chem.Mol, positions: FloatArray, reference_index: int) -> StrainEstimate:
    """Compare every conformer with the relaxed reference geometry.

    Parameters
    ----------
    mol
        Topology with explicit hydrogens in the atom order of ``positions``.
    positions
        Coordinates in Angstrom, shape (conformers, atoms, 3).
    reference_index
        Index of the relaxed geometry.
    """
    n_conformers, n_atoms, _ = positions.shape
    reference = positions[[reference_index]]
    by_class = np.zeros((n_conformers, len(CLASSES)))
    by_atom = np.zeros((n_conformers, n_atoms))
    coordinates = enumerate_coordinates(mol)
    for size in (2, 3, 4):
        group = [c for c in coordinates if len(c.atoms) == size]
        if not group:
            continue
        energy = _coordinate_energies(positions, reference, group)
        for index, coordinate in enumerate(group):
            by_class[:, CLASSES.index(coordinate.cls)] += energy[:, index]
            for atom in coordinate.atoms:
                by_atom[:, atom] += energy[:, index] / size
    return StrainEstimate(by_class=by_class, by_atom=by_atom)
