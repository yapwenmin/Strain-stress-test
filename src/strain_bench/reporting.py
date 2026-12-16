"""Markdown tables. Every caption states the reference level of theory."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import numpy as np
import pandas as pd

from strain_bench import metrics, published
from strain_bench.calculators import METHODS
from strain_bench.datasets import REFERENCE_LEVEL
from strain_bench.geometry import CLASS_LABELS, CLASSES
from strain_bench.plots import DATASET_LABELS
from strain_bench.strata import BIN_LABELS

SCOPE_LABELS = {"both": "Both datasets", **DATASET_LABELS}
SIGNAL_LABELS = {"spread": "Ensemble spread", "novelty": "Geometric distortion"}


def number(value: float, digits: int = 2) -> str:
    """Fixed digits below ten, one digit above, a dash for missing values."""
    if pd.isna(value):
        return "-"
    return f"{value:.{digits}f}" if abs(value) < 10 else f"{value:.1f}"


def markdown(caption: str, header: Sequence[str], rows: Sequence[Sequence[str]]) -> str:
    """One captioned table; the first column is left-aligned, the rest right-aligned."""
    lines = [
        caption,
        "",
        "| " + " | ".join(header) + " |",
        "|" + "|".join([":---", *["---:"] * (len(header) - 1)]) + "|",
        *("| " + " | ".join(row) + " |" for row in rows),
    ]
    return "\n".join(lines) + "\n"


def reproduction(frame: pd.DataFrame, raw_dir: Path) -> str:
    """Published numbers beside ours."""
    theirs = published.wiggle150_energies(raw_dir)
    wiggle = frame[frame["dataset"] == "wiggle150"]
    torsion = frame[frame["dataset"] == "torsionnet500"]
    rows = []
    for key, (mae, rmse) in published.WIGGLE150.items():
        ours = published.comparable_energy(wiggle, key)
        ref = wiggle[wiggle["method"] == key].set_index("conformer")["reference_energy"]
        gap = np.abs(ours - theirs[key].loc[ours.index]).max()
        label = METHODS[key].label + (" (one member)" if key == "aimnet2" else "")
        rows.append(
            [label, "Wiggle150 MAE", f"{mae:g}", f"{metrics.mae(ours, ref):.2f}", f"{gap:.4f}"]
        )
        rows.append([label, "Wiggle150 RMSE", f"{rmse:g}", f"{metrics.rmse(ours, ref):.2f}", ""])
    for key, rmsd in published.TORSIONNET500_RMSD.items():
        ours = published.comparable_energy(torsion, key)
        ref = torsion[torsion["method"] == key].set_index("conformer")["reference_energy"]
        # The published value counts all 24 points, including the zero-error reference.
        value = metrics.rmse(ours, ref) * np.sqrt(23 / 24)
        label = METHODS[key].label + (" (one member)" if key == "aimnet2" else "")
        rows.append([label, "TorsionNet-500 RMSE", f"{rmsd:g}", f"{value:.2f}", ""])
    return markdown(
        f"Published values and this pipeline, kcal/mol. Reference: {REFERENCE_LEVEL}. The last "
        "column is the largest difference from the published energy over all 150 conformers.",
        ["Method", "Quantity", "Published", "This work", "Largest difference"],
        rows,
    )


def overall(table: pd.DataFrame, barriers: pd.DataFrame, order: list[str]) -> str:
    """Headline numbers for every method on both datasets."""
    parts = []
    for dataset, label in DATASET_LABELS.items():
        part = table[table["dataset"] == dataset].set_index("method").loc[order]
        rows = []
        for key, row in part.iterrows():
            rows.append(
                [
                    METHODS[str(key)].label,
                    f"{row['n']:.0f}",
                    f"{number(row['mae'])} ({number(row['mae_low'])} to {number(row['mae_high'])})",
                    number(row["rmse"]),
                    f"{row['bias']:+.2f}",
                    f"{row['spearman']:.3f}",
                    f"{row['rank']:.0f}",
                ]
            )
        parts.append(
            markdown(
                f"{label}, errors in kcal/mol against {REFERENCE_LEVEL}. MAE with 95% bootstrap "
                "interval. Spearman is computed within each molecule and averaged.",
                ["Method", "n", "MAE", "RMSE", "Mean signed error", "Spearman", "Rank"],
                rows,
            )
        )
    rows = [
        [
            METHODS[row.method].label,
            f"{row.n_scans}",
            number(row.barrier_mae),
            f"{row.barrier_bias:+.2f}",
            f"{100 * row.barriers_off_by_1:.0f}%",
            f"{row.minimum_location_error:.1f}",
            f"{100 * row.minimum_off_by_30:.0f}%",
        ]
        for row in barriers.itertuples()
    ]
    parts.append(
        markdown(
            f"TorsionNet-500 barriers against {REFERENCE_LEVEL}. Barrier errors in kcal/mol, "
            "minimum location in degrees on a 15 degree grid.",
            [
                "Method",
                "Scans",
                "Barrier MAE",
                "Mean signed error",
                "Barriers off by over 1",
                "Minimum location error",
                "Minimum off by 30 degrees or more",
            ],
            rows,
        )
    )
    return "\n".join(parts)


def by_strain(table: pd.DataFrame, order: list[str]) -> str:
    """MAE in every strain bin."""
    rows = []
    for dataset, label in DATASET_LABELS.items():
        for name in BIN_LABELS:
            cell = table[(table["dataset"] == dataset) & (table["bin"] == name)].set_index("method")
            if cell.empty:
                continue
            n = int(cell["n"].iloc[0])
            flag = " (thin)" if bool(cell["thin"].iloc[0]) else ""
            values = [number(float(cell.loc[k, "mae"])) for k in order]
            rows.append([name, label, f"{n}{flag}", *values])
    return markdown(
        f"MAE by reference strain, kcal/mol, against {REFERENCE_LEVEL}. n is the number of "
        "conformers per cell; thin cells have fewer than 10.",
        ["Strain (kcal/mol)", "Dataset", "n", *(METHODS[k].label for k in order)],
        rows,
    )


def by_distortion(table: pd.DataFrame, regression: pd.DataFrame, order: list[str]) -> str:
    """MAE by dominant distortion at fixed strain, then the regression test."""
    rows = []
    for dataset, label in DATASET_LABELS.items():
        for name in BIN_LABELS:
            for cls in CLASSES:
                cell = table[
                    (table["dataset"] == dataset)
                    & (table["bin"] == name)
                    & (table["distortion"] == cls)
                ].set_index("method")
                if cell.empty:
                    continue
                n = int(cell["n"].iloc[0])
                flag = " (thin)" if bool(cell["thin"].iloc[0]) else ""
                values = [number(float(cell.loc[k, "mae"])) for k in order]
                rows.append([name, label, CLASS_LABELS[cls], f"{n}{flag}", *values])
    first = markdown(
        f"MAE by dominant distortion within each strain bin, kcal/mol, against {REFERENCE_LEVEL}.",
        ["Strain (kcal/mol)", "Dataset", "Distortion", "n", *(METHODS[k].label for k in order)],
        rows,
    )
    rows = [
        [
            METHODS[row.method].label,
            f"{row.n}",
            f"{row.r2_size:.2f}",
            f"{row.r2_size_and_type:.2f}",
            "<0.001" if row.p_value < 0.001 else f"{row.p_value:.3f}",
            f"{row.effect_bond:+.2f}",
            f"{row.effect_dihedral:+.2f}",
            f"{row.effect_ring:+.2f}",
        ]
        for row in regression.itertuples()
    ]
    second = markdown(
        "Does distortion type explain absolute error beyond strain size? Wiggle150 conformers "
        f"above 30 kcal/mol, reference {REFERENCE_LEVEL}, one intercept per molecule. Effects are "
        "the change in error (kcal/mol) when 10 points of the strain share move from angle "
        "bending to that class.",
        [
            "Method",
            "n",
            "R2, size only",
            "R2, size and type",
            "p (F test)",
            "Bond",
            "Dihedral",
            "Ring",
        ],
        rows,
    )
    return first + "\n" + second


def growth(table: pd.DataFrame, order: list[str]) -> str:
    """Growth exponents."""
    rows = []
    for key in order:
        part = table[table["method"] == key].set_index("scope")
        cells = [
            f"{part.loc[s, 'p']:.2f} ({part.loc[s, 'low']:.2f} to {part.loc[s, 'high']:.2f})"
            for s in SCOPE_LABELS
        ]
        rows.append([METHODS[key].label, *cells])
    return markdown(
        "Exponent p in error ~ strain^p with 95% bootstrap interval. Above 1 means error grows "
        f"faster than in proportion to strain. Reference: {REFERENCE_LEVEL}.",
        ["Method", *SCOPE_LABELS.values()],
        rows,
    )


def confidence(rho: pd.DataFrame, routing: pd.DataFrame) -> str:
    """Correlation of cheap signals with error, then the routing trade-off."""
    rows = [
        [
            METHODS[row.method].label,
            DATASET_LABELS[row.dataset],
            SIGNAL_LABELS[row.signal],
            f"{row.n}",
            f"{row.rho:.2f}",
            f"{row.rho_given_strain:.2f}",
        ]
        for row in rho.sort_values(["signal", "dataset"], ascending=[False, True]).itertuples()
    ]
    first = markdown(
        f"Rank correlation between a cheap signal and absolute error against {REFERENCE_LEVEL}. "
        "The last column holds the reference strain fixed.",
        ["Method", "Dataset", "Signal", "n", "Correlation", "Correlation at fixed strain"],
        rows,
    )
    rows = [
        [
            METHODS[row.method].label,
            DATASET_LABELS[row.dataset],
            f"{100 * row.fraction_routed:.0f}%",
            number(row.threshold),
            number(row.mae_all),
            number(row.mae_kept),
            f"{100 * (1 - row.mae_kept / row.mae_all):.0f}%",
            f"{100 * (1 - row.mae_kept_oracle / row.mae_all):.0f}%",
        ]
        for row in routing.itertuples()
    ]
    second = markdown(
        "Routing the conformers with the largest ensemble spread to a slow calculation. MAE in "
        f"kcal/mol against {REFERENCE_LEVEL}, on the conformers that stay with the fast model. "
        "The last column is the reduction if the truly worst conformers were known.",
        [
            "Method", "Dataset", "Routed", "Spread threshold", "MAE before", "MAE after",
            "Reduction", "Best possible",
        ],
        rows,
    )  # fmt: skip
    return first + "\n" + second


def speed(table: pd.DataFrame, hardware: str, order: list[str]) -> str:
    """Time per conformer on Wiggle150."""
    part = table[table["dataset"] == "wiggle150"].set_index("method").loc[order]
    rows = [
        [METHODS[str(k)].label, METHODS[str(k)].kind, number(r["time_ms"]), number(r["mae"])]
        for k, r in part.iterrows()
    ]
    return markdown(
        f"Median wall-clock time of one energy on Wiggle150 (30 to 41 atoms), {hardware}. AIMNet2 "
        "and ANI-2x times cover the whole ensemble (4 and 8 networks). Errors against "
        f"{REFERENCE_LEVEL}.",
        ["Method", "Kind", "Time (ms)", "MAE (kcal/mol)"],
        rows,
    )
