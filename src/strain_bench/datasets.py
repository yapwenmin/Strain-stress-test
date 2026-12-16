"""Dataset loaders. One function per dataset, one output type.

Both datasets carry DLPNO-CCSD(T)/CBS reference energies, so no conversion
between levels of theory happens anywhere in this package.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path

import numpy as np
from numpy.typing import NDArray
from rdkit import Chem
from rdkit.Chem import rdDetermineBonds

from strain_bench.energies import hartree_to_kcal, relative_energies

REFERENCE_LEVEL = "DLPNO-CCSD(T)/CBS"

WIGGLE150_NAMES = {"ado": "adenosine", "bpn": "benzylpenicillin", "efa": "efavirenz"}


@dataclass(frozen=True)
class MoleculeSet:
    """All geometries of one molecule, sharing atom order and topology."""

    dataset: str
    molecule: str  #: identifier, unique within the dataset
    smiles: str
    conformers: tuple[str, ...]
    topology: Chem.Mol  #: explicit hydrogens, atom order matches ``positions``
    positions: NDArray[np.float64]  #: (conformers, atoms, 3), Angstrom
    reference_energy: NDArray[np.float64]  #: kcal/mol, relative to ``reference_index``
    reference_index: int  #: the relaxed geometry
    torsion_atoms: tuple[int, int, int, int] | None = None  #: zero-based
    torsion_angle: NDArray[np.float64] | None = None  #: degrees

    def __post_init__(self) -> None:
        n_conf, n_atoms = len(self.conformers), self.topology.GetNumAtoms()
        if self.positions.shape != (n_conf, n_atoms, 3):
            raise ValueError(f"{self.molecule}: positions have shape {self.positions.shape}")
        if self.reference_energy.shape != (n_conf,):
            raise ValueError(f"{self.molecule}: one reference energy per conformer expected")
        if not np.isfinite(self.reference_energy).all():
            raise ValueError(f"{self.molecule}: missing reference energies")
        if self.reference_energy[self.reference_index] != 0 or self.reference_energy.min() < 0:
            raise ValueError(f"{self.molecule}: reference geometry is not the energy minimum")

    @cached_property
    def numbers(self) -> NDArray[np.int64]:
        """Atomic numbers."""
        return np.array([atom.GetAtomicNum() for atom in self.topology.GetAtoms()])

    def __len__(self) -> int:
        return len(self.conformers)


def _read_xyz_frames(path: Path) -> list[tuple[str, list[str], NDArray[np.float64]]]:
    """Read (comment, symbols, positions in Angstrom) for every frame of an xyz file."""
    lines = path.read_text().splitlines()
    frames, cursor = [], 0
    while cursor < len(lines) and lines[cursor].strip():
        n_atoms = int(lines[cursor])
        fields = [line.split() for line in lines[cursor + 2 : cursor + 2 + n_atoms]]
        if len(fields) != n_atoms:
            raise ValueError(f"{path.name}: truncated frame at line {cursor + 1}")
        frames.append(
            (
                lines[cursor + 1],
                [f[0] for f in fields],
                np.array([[float(v) for v in f[1:4]] for f in fields]),
            )
        )
        cursor += n_atoms + 2
    return frames


def _perceive_topology(symbols: list[str], positions: NDArray[np.float64]) -> Chem.Mol:
    """Bond orders of a neutral molecule from its relaxed geometry."""
    body = "\n".join(
        f"{s} {x:.6f} {y:.6f} {z:.6f}" for s, (x, y, z) in zip(symbols, positions, strict=True)
    )
    mol = Chem.MolFromXYZBlock(f"{len(symbols)}\n\n{body}")
    rdDetermineBonds.DetermineBonds(mol, charge=0)
    return mol


def load_wiggle150(raw_dir: Path) -> list[MoleculeSet]:
    """Wiggle150: 3 molecules, each one relaxed and 50 strained geometries.

    Energies in the file are absolute DLPNO-CCSD(T)/CBS values in kcal/mol. The
    ``_00`` geometry of each molecule is the relaxed reference.
    """
    grouped: dict[str, list[tuple[str, float, list[str], NDArray[np.float64]]]] = {}
    for comment, symbols, positions in _read_xyz_frames(raw_dir / "wiggle150_structures.xyz"):
        name, energy = comment.split()
        grouped.setdefault(name.split("_")[0], []).append((name, float(energy), symbols, positions))

    sets = []
    for code, frames in grouped.items():
        names = tuple(f[0] for f in frames)
        if any(f[2] != frames[0][2] for f in frames):
            raise ValueError(f"{code}: atom order differs between conformers")
        reference = names.index(f"{code}_00")
        topology = _perceive_topology(frames[reference][2], frames[reference][3])
        sets.append(
            MoleculeSet(
                dataset="wiggle150",
                molecule=WIGGLE150_NAMES[code],
                smiles=Chem.MolToSmiles(Chem.RemoveHs(topology)),
                conformers=names,
                topology=topology,
                positions=np.stack([f[3] for f in frames]),
                reference_energy=relative_energies([f[1] for f in frames], reference),
                reference_index=reference,
            )
        )
    return sets


def _extxyz_value(comment: str, key: str) -> str:
    """Read one unquoted key=value field from an extended xyz comment line."""
    for field in comment.split():
        if field.startswith(f"{key}="):
            return field.split("=", 1)[1]
    raise KeyError(f"{key} not found in extended xyz header")


def load_torsionnet500(raw_dir: Path) -> list[MoleculeSet]:
    """TorsionNet-500: 500 fragments, 24 geometries each at 15 degree spacing.

    Geometries and bond tables come from the original release (optimised at
    B3LYP/6-31G(d) with the torsion fixed). Energies are the later
    DLPNO-CCSD(T)/CBS single points, stored in Hartree.
    """
    supplier = Chem.SDMolSupplier(
        str(raw_dir / "torsionnet500_qm_opt_geometries.sdf"), removeHs=False
    )
    records: dict[str, dict[int, Chem.Mol]] = {}
    for mol in supplier:
        fragment = mol.GetProp("_Name").rsplit("_conf_", 1)[0]
        records.setdefault(fragment, {})[round(float(mol.GetProp("TORSION_ANGLE")))] = mol

    sets = []
    for fragment, by_angle in sorted(records.items()):
        angles = sorted(by_angle)
        first = by_angle[angles[0]]
        symbols = [atom.GetSymbol() for atom in first.GetAtoms()]
        energy_by_angle: dict[int, float] = {}
        path = raw_dir / "TorsionNet500" / f"Frag_{fragment.rsplit('_', 1)[1]}.xyz"
        for comment, xyz_symbols, positions in _read_xyz_frames(path):
            angle = round(float(_extxyz_value(comment, "torsion_angle")))
            expected = by_angle[angle].GetConformer().GetPositions()
            if xyz_symbols != symbols or np.abs(positions - expected).max() > 1e-3:
                raise ValueError(f"{fragment}: geometry at {angle} differs between releases")
            energy_by_angle[angle] = float(_extxyz_value(comment, "E_CCSDT"))
        energies = hartree_to_kcal([energy_by_angle[a] for a in angles])
        reference = int(energies.argmin())
        i, j, k, m = (int(v) - 1 for v in first.GetProp("TORSION_ATOMS_FRAGMENT").split())
        sets.append(
            MoleculeSet(
                dataset="torsionnet500",
                molecule=fragment,
                smiles=Chem.MolToSmiles(Chem.RemoveHs(first)),
                conformers=tuple(f"{fragment}_{a:+04d}" for a in angles),
                topology=Chem.Mol(first),
                positions=np.stack([by_angle[a].GetConformer().GetPositions() for a in angles]),
                reference_energy=relative_energies(energies, reference),
                reference_index=reference,
                torsion_atoms=(i, j, k, m),
                torsion_angle=np.array(angles, dtype=np.float64),
            )
        )
    return sets


LOADERS: dict[str, Callable[[Path], list[MoleculeSet]]] = {
    "wiggle150": load_wiggle150,
    "torsionnet500": load_torsionnet500,
}
