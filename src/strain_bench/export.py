"""Write the JSON the web app reads: one file per molecule and one index.

The web app interpolates and draws. Everything chemical is decided here.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from rdkit import Chem
from rdkit.Chem import rdDepictor, rdMolDescriptors

from strain_bench import metrics
from strain_bench.calculators import METHODS
from strain_bench.datasets import REFERENCE_LEVEL, MoleculeSet
from strain_bench.geometry import estimate_strain


@dataclass(frozen=True)
class Pick:
    """One molecule shown in the demo and the rule that selected it."""

    molecule: str
    group: str  #: "typical" or "hard"
    reason: str


def select_molecules(frame: pd.DataFrame, order: list[str], n_typical: int = 6) -> list[Pick]:
    """Choose demo molecules by rule, so nothing is hand-picked.

    Typical molecules are those closest to the median scan error (averaged over
    the ranks each method gives them). Hard cases are, for every method, the
    scan with the largest barrier error.
    """
    scans = frame[frame["dataset"] == "torsionnet500"]
    per_scan = scans.pivot_table(
        index="molecule", columns="method", values="abs_error", aggfunc="mean"
    )[order]
    distance = (per_scan.rank(pct=True) - 0.5).abs().max(axis=1).sort_values(kind="stable")
    picks = [
        Pick(name, "typical", "Close to the median error for every method")
        for name in distance.index[:n_typical]
    ]
    taken = {p.molecule for p in picks}
    for key in order:
        part = scans[scans["method"] == key]
        errors = {
            str(name): abs(
                metrics.barrier_error(
                    np.append(scan["energy"], 0.0), np.append(scan["reference_energy"], 0.0)
                )
            )
            for name, scan in part.groupby("molecule")
        }
        ranked = sorted(errors, key=lambda name: -errors[name])
        worst = next(name for name in ranked if name not in taken)
        taken.add(worst)
        place = "Largest" if worst == ranked[0] else "Next largest"
        picks.append(Pick(worst, "hard", f"{place} barrier error for {METHODS[key].label}"))
    return picks


def _rounded(values: np.ndarray, digits: int) -> list[Any]:
    return (np.round(values, digits) + 0.0).tolist()


def larger_side(topology: Chem.Mol, begin: int, end: int) -> list[int]:
    """Atoms on the larger side of a bond; all reachable atoms if it is in a ring."""
    sides = []
    for start, blocked in ((begin, end), (end, begin)):
        seen, queue = {start}, [start]
        while queue:
            current = queue.pop()
            for neighbour in topology.GetAtomWithIdx(current).GetNeighbors():
                index = neighbour.GetIdx()
                if index not in seen and (current, index) != (start, blocked):
                    seen.add(index)
                    queue.append(index)
        sides.append(sorted(seen))
    return max(sides, key=len)


def align(positions: np.ndarray, atoms: list[int], reference: int) -> np.ndarray:
    """Superpose every geometry on one of them, using the given atoms.

    The source geometries tumble freely between angles. Energies do not depend
    on that, but an animation must show the bond turning, not the molecule.
    """
    target = positions[reference][atoms]
    centre = target.mean(axis=0)
    out = np.empty_like(positions)
    for i, geometry in enumerate(positions):
        part = geometry[atoms]
        u, _, vt = np.linalg.svd((part - part.mean(axis=0)).T @ (target - centre))
        flip = np.diag([1.0, 1.0, np.sign(np.linalg.det(u @ vt))])
        out[i] = (geometry - part.mean(axis=0)) @ (u @ flip @ vt) + centre
    return out


def molecule_payload(
    molecule: MoleculeSet, energies: pd.DataFrame, order: list[str]
) -> dict[str, Any]:
    """Geometries, energies (kcal/mol) and per-atom strain for one torsion scan.

    The scan is periodic, so the 180 degree point is repeated at -180.
    """
    if molecule.torsion_angle is None or molecule.torsion_atoms is None:
        raise ValueError(f"{molecule.molecule} has no torsion scan")
    wrap = np.concatenate([[len(molecule) - 1], np.arange(len(molecule))])
    angles = molecule.torsion_angle[wrap].copy()
    angles[0] -= 360
    strain = estimate_strain(molecule.topology, molecule.positions, molecule.reference_index)
    fixed = larger_side(molecule.topology, *molecule.torsion_atoms[1:3])
    aligned = align(molecule.positions, fixed, molecule.reference_index)
    centred = aligned - aligned.mean(axis=(0, 1))
    wide = energies.pivot(index="conformer", columns="method", values="energy")
    wide = wide.loc[list(molecule.conformers)]
    # Aromatic bonds become alternating single and double bonds, so they can be drawn.
    drawn = Chem.Mol(molecule.topology)
    Chem.Kekulize(drawn, clearAromaticFlags=True)
    return {
        "id": molecule.molecule,
        "smiles": molecule.smiles,
        "elements": [atom.GetSymbol() for atom in molecule.topology.GetAtoms()],
        "bonds": [
            [b.GetBeginAtomIdx(), b.GetEndAtomIdx(), int(b.GetBondTypeAsDouble())]
            for b in drawn.GetBonds()
        ],
        "torsion": list(molecule.torsion_atoms),
        "angles": _rounded(angles, 0),
        "positions": _rounded(centred[wrap].reshape(len(wrap), -1), 3),
        "reference": _rounded(molecule.reference_energy[wrap], 3),
        "methods": {key: _rounded(wide[key].to_numpy()[wrap], 3) for key in order},
        "atomStrain": _rounded(strain.by_atom[wrap], 2),
    }


def depiction(molecule: MoleculeSet) -> dict[str, Any]:
    """Flat 2D drawing of the heavy atoms for the molecule picker."""
    flat = Chem.RemoveHs(molecule.topology)
    Chem.Kekulize(flat)
    rdDepictor.Compute2DCoords(flat, canonOrient=True)
    return {
        "atoms": [atom.GetSymbol() for atom in flat.GetAtoms()],
        "xy": _rounded(flat.GetConformer().GetPositions()[:, :2], 2),
        "bonds": [
            [b.GetBeginAtomIdx(), b.GetEndAtomIdx(), int(b.GetBondTypeAsDouble())]
            for b in flat.GetBonds()
        ],
        "formula": rdMolDescriptors.CalcMolFormula(molecule.topology),
    }


def write_json(path: Path, payload: Any) -> None:
    """Compact JSON with a trailing newline; NaN is an error."""
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, separators=(",", ":"), allow_nan=False)
    path.write_text(text + "\n", encoding="utf-8", newline="\n")


def export_web(
    frame: pd.DataFrame,
    raw: pd.DataFrame,
    by_bin: pd.DataFrame,
    overall: pd.DataFrame,
    molecules: list[MoleculeSet],
    order: list[str],
    output: Path,
) -> int:
    """Write index.json and one file per selected molecule; return how many.

    ``frame`` excludes reference geometries, ``raw`` is the complete results
    file. Stale molecule files are removed first.
    """
    by_name = {m.molecule: m for m in molecules}
    picks = select_molecules(frame, order)
    for stale in output.glob("fragment_*.json"):
        stale.unlink()
    for pick in picks:
        rows = raw[(raw["dataset"] == "torsionnet500") & (raw["molecule"] == pick.molecule)]
        payload = molecule_payload(by_name[pick.molecule], rows, order)
        write_json(output / f"{pick.molecule}.json", payload)
    strain = frame.groupby("dataset")["reference_energy"]
    index = {
        "referenceLevel": REFERENCE_LEVEL,
        "methods": [
            {
                "key": key,
                "label": METHODS[key].label,
                "kind": METHODS[key].kind,
                "colour": METHODS[key].colour,
                "colourDark": METHODS[key].colour_dark,
                "dash": list(METHODS[key].dash),
            }
            for key in order
        ],
        "molecules": [
            vars(p)
            | {"smiles": by_name[p.molecule].smiles, "drawing": depiction(by_name[p.molecule])}
            for p in picks
        ],
        "trustMap": [
            {
                "dataset": row.dataset,
                "method": row.method,
                "bin": row.bin,
                "n": int(row.n),
                "strain": round(row.mean_strain, 2),
                "mae": round(row.mae, 3),
            }
            for row in by_bin[~by_bin["thin"]].itertuples()
        ],
        "gap": [
            round(float(strain.max()["torsionnet500"]), 1),
            round(
                float(
                    frame.loc[
                        (frame["dataset"] == "wiggle150") & (frame["reference_energy"] > 5),
                        "reference_energy",
                    ].min()
                ),
                1,
            ),
        ],
        "overall": [
            {
                "dataset": row.dataset,
                "method": row.method,
                "n": int(row.n),
                "mae": round(row.mae, 3),
                "timeMs": round(row.time_ms, 3),
            }
            for row in overall.itertuples()
        ],
    }
    write_json(output / "index.json", index)
    return len(picks)
