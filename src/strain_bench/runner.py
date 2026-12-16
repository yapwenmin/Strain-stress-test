"""Evaluate one method on one dataset and record where the numbers came from."""

from __future__ import annotations

import os
import platform
import time
from collections.abc import Sequence

import numpy as np
import pandas as pd
from ase import Atoms

from strain_bench.calculators import LoadedMethod, run_ase
from strain_bench.confidence import ensemble_spread
from strain_bench.datasets import REFERENCE_LEVEL, MoleculeSet
from strain_bench.energies import ev_to_kcal, relative_energies


def hardware_description() -> str:
    """CPU name and logical core count, recorded next to every timing."""
    name = platform.processor()
    if platform.system() == "Windows":
        import winreg

        key = r"HARDWARE\DESCRIPTION\System\CentralProcessor\0"
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key) as handle:
            name = str(winreg.QueryValueEx(handle, "ProcessorNameString")[0]).strip()
    elif platform.system() == "Linux":
        with open("/proc/cpuinfo", encoding="utf-8") as handle:
            models = [line.split(":", 1)[1].strip() for line in handle if "model name" in line]
        name = models[0] if models else name
    return f"{name}, {os.cpu_count()} logical cores, {platform.system()}"


def evaluate_molecule(method: LoadedMethod, molecule: MoleculeSet) -> pd.DataFrame:
    """Single-point energies for every conformer, relative to the reference geometry.

    Energies and spreads are in kcal/mol, times in milliseconds. A method
    without parameters for the molecule yields NaN energies.
    """
    n = len(molecule)
    frame = pd.DataFrame(
        {
            "dataset": molecule.dataset,
            "molecule": molecule.molecule,
            "conformer": molecule.conformers,
            "energy": np.nan,
            "spread": np.nan,
            "time_ms": np.nan,
            "member_energies": None,
        }
    )
    try:
        calculator = method.for_molecule(molecule.topology)
    except ValueError:
        return frame

    total, elapsed = np.empty(n), np.empty(n)
    members: list[np.ndarray] = []
    # One untimed call, so allocation and graph building do not count.
    run_ase(calculator, Atoms(molecule.numbers, molecule.positions[0]))
    for index, positions in enumerate(molecule.positions):
        atoms = Atoms(molecule.numbers, positions)
        start = time.perf_counter()
        total[index], member = run_ase(calculator, atoms)
        elapsed[index] = (time.perf_counter() - start) * 1000
        if member is not None:
            members.append(member)

    frame["energy"] = relative_energies(ev_to_kcal(total), molecule.reference_index)
    frame["time_ms"] = elapsed
    if members:
        relative = relative_energies(
            ev_to_kcal(np.stack(members, axis=1)), molecule.reference_index
        )
        frame["spread"] = ensemble_spread(relative)
        frame["member_energies"] = list(relative.T)
    return frame


def evaluate(key: str, method: LoadedMethod, molecules: Sequence[MoleculeSet]) -> pd.DataFrame:
    """Run one method over a dataset and attach provenance columns."""
    frames = []
    for count, molecule in enumerate(molecules, start=1):
        frames.append(evaluate_molecule(method, molecule))
        if count % 25 == 0 or count == len(molecules):
            print(f"{key}: {count}/{len(molecules)} molecules", flush=True)
    return pd.concat(frames, ignore_index=True).assign(
        method=key,
        method_version=method.version,
        weights_sha256=method.weights_sha256,
        hardware=hardware_description(),
        reference_level=REFERENCE_LEVEL,
    )
