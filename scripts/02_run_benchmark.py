"""Step 2: run every method on every dataset.

Each ML potential runs in its own environment (see ``requirements/``). This
script starts one worker per method with the interpreter found in
``.envs/<env>``, then merges the partial results into
``results/benchmark.parquet``. Finished parts are reused unless ``--force``.
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from strain_bench.calculators import METHODS, LoadedMethod, load_method  # noqa: E402
from strain_bench.datasets import LOADERS, MoleculeSet  # noqa: E402
from strain_bench.geometry import CLASSES, estimate_strain  # noqa: E402
from strain_bench.runner import evaluate  # noqa: E402

#: Molecules per checkpoint.
CHUNK = 25


def interpreter(env: str) -> str:
    """Python executable of one method environment, or the current one if absent."""
    candidates = (
        ROOT / ".envs" / env / "Scripts" / "python.exe",
        ROOT / ".envs" / env / "python.exe",
        ROOT / ".envs" / env / "bin" / "python",
    )
    return next((str(path) for path in candidates if path.exists()), sys.executable)


def part_path(processed: Path, dataset: str, method: str) -> Path:
    """Location of the partial result for one dataset and method."""
    return processed / "energies" / f"{dataset}__{method}.parquet"


def geometry_table(molecules: list[MoleculeSet]) -> pd.DataFrame:
    """Reference energies and distortion estimates, kcal/mol, one row per conformer."""
    frames = []
    for mol in molecules:
        estimate = estimate_strain(mol.topology, mol.positions, mol.reference_index)
        frame = pd.DataFrame(
            {
                "dataset": mol.dataset,
                "molecule": mol.molecule,
                "smiles": mol.smiles,
                "conformer": mol.conformers,
                "is_reference": [i == mol.reference_index for i in range(len(mol))],
                "reference_energy": mol.reference_energy,
                "torsion_angle": mol.torsion_angle if mol.torsion_angle is not None else None,
                "distortion": estimate.dominant,
            }
        )
        for index, cls in enumerate(CLASSES):
            frame[f"strain_{cls}"] = estimate.by_class[:, index]
        frames.append(frame)
    table = pd.concat(frames, ignore_index=True)
    table["torsion_angle"] = table["torsion_angle"].astype("float64")
    return table


def run_in_chunks(
    key: str, method: LoadedMethod, molecules: list[MoleculeSet], target: Path, force: bool
) -> None:
    """Evaluate a dataset in checkpointed chunks, so an interrupted run resumes."""
    checkpoints = target.with_suffix("")
    if force and checkpoints.exists():
        shutil.rmtree(checkpoints)
    checkpoints.mkdir(parents=True, exist_ok=True)
    paths = []
    for start in range(0, len(molecules), CHUNK):
        path = checkpoints / f"{start:04d}.parquet"
        paths.append(path)
        if path.exists():
            continue
        partial = path.with_suffix(".part")
        evaluate(key, method, molecules[start : start + CHUNK]).to_parquet(partial, index=False)
        partial.replace(path)
        print(f"{key}: {min(start + CHUNK, len(molecules))}/{len(molecules)} molecules", flush=True)
    pd.concat([pd.read_parquet(p) for p in paths], ignore_index=True).to_parquet(
        target, index=False
    )
    shutil.rmtree(checkpoints)


def work(args: argparse.Namespace) -> None:
    """Run the requested methods in this process."""
    for key in args.methods:
        method = load_method(key)
        for dataset in args.datasets:
            target = part_path(args.processed, dataset, key)
            if target.exists() and not args.force:
                print(f"{key}: {dataset} already done")
                continue
            molecules = LOADERS[dataset](args.raw)[: args.limit]
            run_in_chunks(key, method, molecules, target, args.force)


def merge(args: argparse.Namespace) -> None:
    """Join energies with reference data and write the committed results file."""
    geometry = pd.concat(
        [geometry_table(LOADERS[name](args.raw)[: args.limit]) for name in args.datasets],
        ignore_index=True,
    )
    parts = [
        pd.read_parquet(part_path(args.processed, dataset, key))
        for dataset in args.datasets
        for key in args.methods
    ]
    keys = ["dataset", "molecule", "conformer"]
    merged = geometry.merge(pd.concat(parts, ignore_index=True), on=keys, validate="one_to_many")
    if len(merged) != len(geometry) * len(args.methods):
        raise RuntimeError("some conformers are missing from the partial results")
    text = ["dataset", "molecule", "smiles", "method", "method_version", "weights_sha256"]
    merged[[*text, "hardware", "reference_level", "distortion"]] = merged[
        [*text, "hardware", "reference_level", "distortion"]
    ].astype("category")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    merged.to_parquet(args.output, index=False, compression="zstd")
    print(f"wrote {len(merged)} rows to {args.output}")


def main() -> None:
    """Parse arguments, start workers, merge."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--methods", nargs="+", choices=list(METHODS), default=list(METHODS))
    parser.add_argument("--datasets", nargs="+", choices=list(LOADERS), default=list(LOADERS))
    parser.add_argument("--limit", type=int, help="only the first N molecules of each dataset")
    parser.add_argument("--raw", type=Path, default=ROOT / "data" / "raw")
    parser.add_argument("--processed", type=Path, default=ROOT / "data" / "processed")
    parser.add_argument("--output", type=Path, default=ROOT / "results" / "benchmark.parquet")
    parser.add_argument("--force", action="store_true", help="recompute finished parts")
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()

    if args.worker:
        work(args)
        return
    for key in args.methods:
        command = [interpreter(METHODS[key].env), __file__, "--worker", "--methods", key]
        command += ["--datasets", *args.datasets, "--raw", str(args.raw)]
        command += ["--processed", str(args.processed)]
        command += ["--limit", str(args.limit)] if args.limit is not None else []
        command += ["--force"] if args.force else []
        subprocess.run(command, check=True, env=os.environ.copy())
    merge(args)


if __name__ == "__main__":
    main()
