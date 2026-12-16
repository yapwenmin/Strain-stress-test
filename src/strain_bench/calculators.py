"""ASE calculator factory, one entry per method.

Every method is reached through the same ASE interface, so the benchmark loop
has no special cases. Heavy packages are imported inside the factories because
each ML potential lives in its own environment.

Ensemble methods additionally put ``member_energies`` (eV) in ``results``.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from importlib import metadata, resources
from pathlib import Path
from typing import Any

import numpy as np
from ase import Atoms
from ase.calculators.calculator import Calculator, all_changes
from rdkit import Chem
from rdkit.Chem import rdForceFieldHelpers
from rdkit.Geometry import Point3D

from strain_bench.energies import hartree_to_ev, kcal_to_ev


@dataclass(frozen=True)
class Method:
    """Static description of one method, shared with the figures and the web app."""

    key: str
    label: str
    kind: str
    env: str  #: environment the method runs in
    package: str  #: distribution whose version is recorded
    licence: str
    colour: str
    colour_dark: str
    dash: tuple[int, ...]
    marker: str


def load_methods() -> dict[str, Method]:
    """Read ``methods.json``, the only place colours and labels are defined."""
    raw = json.loads(resources.files("strain_bench").joinpath("methods.json").read_text("utf-8"))
    return {key: Method(key=key, **{**v, "dash": tuple(v["dash"])}) for key, v in raw.items()}


METHODS = load_methods()


@dataclass
class LoadedMethod:
    """A method ready to run in the current process."""

    version: str  #: package version and model name
    weights_sha256: str  #: hash of the weight files, empty for parametric methods
    for_molecule: Callable[[Chem.Mol], Calculator]


class RDKitForceField(Calculator):
    """MMFF94 or UFF through RDKit. Needs the molecular graph as well as the geometry."""

    implemented_properties = ["energy"]  # noqa: RUF012

    def __init__(self, topology: Chem.Mol, variant: str) -> None:
        super().__init__()
        self._mol = Chem.Mol(topology)
        Chem.SanitizeMol(self._mol)
        if self._mol.GetNumConformers() == 0:
            self._mol.AddConformer(Chem.Conformer(self._mol.GetNumAtoms()))
        self._variant = variant
        self._mmff = None
        if variant == "MMFF94":
            self._mmff = rdForceFieldHelpers.MMFFGetMoleculeProperties(self._mol, "MMFF94")
            if self._mmff is None:
                raise ValueError("MMFF94 has no parameters for this molecule")
        elif not rdForceFieldHelpers.UFFHasAllMoleculeParams(self._mol):
            raise ValueError("UFF has no parameters for this molecule")

    def calculate(
        self,
        atoms: Atoms | None = None,
        properties: Sequence[str] = ("energy",),
        system_changes: Sequence[str] = tuple(all_changes),
    ) -> None:
        """Energy in eV at the current positions."""
        super().calculate(atoms, list(properties), list(system_changes))
        conformer = self._mol.GetConformer()
        for index, (x, y, z) in enumerate(self.atoms.get_positions()):
            conformer.SetAtomPosition(index, Point3D(float(x), float(y), float(z)))
        # No nonbonded cutoff: the default 100 A limit exceeds every molecule here.
        if self._mmff is not None:
            field = rdForceFieldHelpers.MMFFGetMoleculeForceField(
                self._mol, self._mmff, ignoreInterfragInteractions=False
            )
        else:
            field = rdForceFieldHelpers.UFFGetMoleculeForceField(
                self._mol, vdwThresh=100.0, ignoreInterfragInteractions=False
            )
        self.results["energy"] = float(kcal_to_ev(field.CalcEnergy()))


class EnsembleCalculator(Calculator):
    """Average of several calculators, keeping the individual energies."""

    implemented_properties = ["energy"]  # noqa: RUF012

    def __init__(self, members: Sequence[Calculator]) -> None:
        super().__init__()
        self._members = list(members)

    def calculate(
        self,
        atoms: Atoms | None = None,
        properties: Sequence[str] = ("energy",),
        system_changes: Sequence[str] = tuple(all_changes),
    ) -> None:
        """Mean energy in eV; per-member energies go to ``member_energies``."""
        super().calculate(atoms, list(properties), list(system_changes))
        energies = np.array([float(m.get_potential_energy(self.atoms)) for m in self._members])
        self.results["energy"] = float(energies.mean())
        self.results["member_energies"] = energies


def sha256_of(paths: Sequence[Path]) -> str:
    """Combined SHA-256 of one or more weight files, in the given order."""
    digest = hashlib.sha256()
    for path in paths:
        digest.update(path.read_bytes())
    return digest.hexdigest()


def _load_rdkit(variant: str) -> LoadedMethod:
    return LoadedMethod(
        version=f"rdkit {metadata.version('rdkit')} / {variant}",
        weights_sha256="",
        for_molecule=lambda mol: RDKitForceField(mol, variant),
    )


def _load_gfn2() -> LoadedMethod:
    from tblite.ase import TBLite

    return LoadedMethod(
        version=f"tblite {metadata.version('tblite')} / GFN2-xTB",
        weights_sha256="",
        # A fresh calculator per molecule; no density is carried between molecules.
        for_molecule=lambda mol: TBLite(method="GFN2-xTB", verbosity=0),
    )


AIMNET2_MEMBERS = tuple(f"aimnet2-wb97m-d3_{index}" for index in range(4))


def _load_aimnet2() -> LoadedMethod:
    from aimnet.calculators import AIMNet2ASE, AIMNet2Calculator
    from aimnet.calculators.model_registry import get_model_path

    paths = [Path(get_model_path(name)) for name in AIMNET2_MEMBERS]
    calculator = EnsembleCalculator(
        [AIMNet2ASE(AIMNet2Calculator(str(p), device="cpu"), charge=0, mult=1) for p in paths]
    )
    return LoadedMethod(
        version=f"aimnet {metadata.version('aimnet')} / aimnet2-wb97m-d3 (4 members)",
        weights_sha256=sha256_of(paths),
        for_molecule=lambda mol: calculator,
    )


def sha256_of_state(state: Mapping[str, Any]) -> str:
    """SHA-256 over every tensor of a PyTorch state dict, in name order."""
    digest = hashlib.sha256()
    for name in sorted(state):
        if hasattr(state[name], "numpy"):
            digest.update(name.encode())
            digest.update(state[name].detach().cpu().contiguous().numpy().tobytes())
    return digest.hexdigest()


class ANI2xCalculator(Calculator):
    """ANI-2x in one batched pass, keeping the energies of its eight networks."""

    implemented_properties = ["energy"]  # noqa: RUF012

    def __init__(self, model: Any) -> None:
        super().__init__()
        self._model = model

    def calculate(
        self,
        atoms: Atoms | None = None,
        properties: Sequence[str] = ("energy",),
        system_changes: Sequence[str] = tuple(all_changes),
    ) -> None:
        """Mean energy in eV; per-network energies go to ``member_energies``."""
        import torch

        super().calculate(atoms, list(properties), list(system_changes))
        species = torch.tensor(self.atoms.numbers, dtype=torch.long).unsqueeze(0)
        positions = torch.tensor(self.atoms.positions, dtype=torch.float64).unsqueeze(0)
        with torch.no_grad():
            output = self._model((species, positions), ensemble_values=True)
        energies = hartree_to_ev(output.energies.numpy().reshape(-1))
        self.results["energy"] = float(energies.mean())
        self.results["member_energies"] = energies


def _load_ani2x() -> LoadedMethod:
    import torch
    import torchani

    model = torchani.models.ANI2x(dtype=torch.float64)
    calculator = ANI2xCalculator(model)
    return LoadedMethod(
        version=f"torchani {metadata.version('torchani')} / ANI-2x (8 members)",
        weights_sha256=sha256_of_state(model.state_dict()),
        for_molecule=lambda mol: calculator,
    )


def _load_mace_off23() -> LoadedMethod:
    from mace.calculators import mace_off

    calculator = mace_off(model="medium", device="cpu", default_dtype="float64")
    return LoadedMethod(
        version=f"mace-torch {metadata.version('mace-torch')} / MACE-OFF23 medium",
        weights_sha256=sha256_of_state(calculator.models[0].state_dict()),
        for_molecule=lambda mol: calculator,
    )


def load_method(key: str) -> LoadedMethod:
    """Load one method in the current environment."""
    loaders: dict[str, Callable[[], LoadedMethod]] = {
        "aimnet2": _load_aimnet2,
        "mace-off23": _load_mace_off23,
        "ani2x": _load_ani2x,
        "gfn2-xtb": _load_gfn2,
        "mmff94": lambda: _load_rdkit("MMFF94"),
        "uff": lambda: _load_rdkit("UFF"),
    }
    return loaders[key]()


def run_ase(calculator: Calculator, atoms: Atoms) -> tuple[float, Any]:
    """Energy (eV) and, for ensembles, the member energies (eV)."""
    calculator.calculate(atoms, ["energy"], all_changes)
    return float(calculator.results["energy"]), calculator.results.get("member_energies")
