"""Static figures. Reads finished tables, computes no chemistry."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.axes import Axes
from matplotlib.figure import Figure

from strain_bench.calculators import METHODS

INK = "#191919"
MUTED = "#666666"
GRID = "#E4E4E4"
DATASET_LABELS = {"torsionnet500": "TorsionNet-500", "wiggle150": "Wiggle150"}

STYLE: Any = {
    "font.family": "sans-serif",
    "font.sans-serif": ["DejaVu Sans"],
    "font.size": 9,
    "axes.edgecolor": MUTED,
    "axes.labelcolor": INK,
    "axes.titlesize": 10,
    "axes.titleweight": "bold",
    "axes.titlelocation": "left",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "axes.axisbelow": True,
    "grid.color": GRID,
    "grid.linewidth": 0.7,
    "xtick.color": MUTED,
    "ytick.color": MUTED,
    "legend.frameon": False,
    "figure.facecolor": "white",
    "savefig.facecolor": "white",
    "savefig.bbox": "tight",
    "svg.hashsalt": "strain-bench",
}


@contextmanager
def _figure(path: Path, width: float, height: float, columns: int = 1) -> Iterator[tuple[Any, Any]]:
    """Yield figure and axes, then save as svg and png without timestamps."""
    with mpl.rc_context(STYLE):
        fig: Figure
        fig, axes = plt.subplots(1, columns, figsize=(width, height), layout="constrained")
        yield fig, axes
        path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(path.with_suffix(".svg"), metadata={"Date": None})
        fig.savefig(path.with_suffix(".png"), dpi=200)
        plt.close(fig)


def _line_style(key: str) -> dict[str, Any]:
    """Colour, dash and marker of one method, from the shared config."""
    method = METHODS[key]
    dash: Any = (0, tuple(d / 2 for d in method.dash)) if method.dash else "-"
    return {
        "color": method.colour,
        "linestyle": dash,
        "marker": method.marker,
        "markersize": 5.5,
        "linewidth": 1.8,
        "markeredgecolor": "white",
        "markeredgewidth": 0.8,
    }


def _spread(positions: list[float], gap: float) -> list[float]:
    """Move ascending positions at least ``gap`` apart, each group staying centred."""
    groups: list[list[float]] = []
    for position in positions:
        groups.append([position])
        while len(groups) > 1:
            (below, above) = groups[-2:]
            reach = (len(below) + len(above)) / 2 * gap
            if float(np.mean(above)) - float(np.mean(below)) >= reach:
                break
            groups[-2:] = [below + above]
    return [
        float(np.mean(group)) + (i - (len(group) - 1) / 2) * gap
        for group in groups
        for i in range(len(group))
    ]


def _label_ends(ax: Axes, ends: list[tuple[float, str]], x: float, gap: float = 0.055) -> None:
    """Name each line at its right end, kept apart on a log axis."""
    low, high = np.log10(ax.get_ylim())
    ends = sorted(ends)
    heights = [float((np.log10(value) - low) / (high - low)) for value, _ in ends]
    for position, (_, text) in zip(_spread(heights, gap), ends, strict=True):
        ax.annotate(
            text,
            xy=(x, position),
            xycoords=("data", "axes fraction"),
            va="center",
            fontsize=8.5,
            color=INK,
            annotation_clip=False,
        )


def trust_map(by_bin: pd.DataFrame, order: list[str], path: Path) -> None:
    """Central figure: MAE against strain, one line per method.

    The two datasets do not overlap in strain, so no line is drawn across the
    interval between them.
    """
    with _figure(path, 7.6, 4.3) as (_, ax):
        ends = []
        solid = by_bin[~by_bin["thin"]]
        for key in order:
            part = solid[solid["method"] == key]
            style = _line_style(key)
            for dataset in DATASET_LABELS:
                piece = part[part["dataset"] == dataset].sort_values("mean_strain")
                ax.plot(piece["mean_strain"], piece["mae"], **style)
            last = part.sort_values("mean_strain").iloc[-1]
            ends.append((float(last["mae"]), METHODS[key].label))
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xlim(1.5, 160)
        ax.axvspan(22.3, 64.0, color="#F3F3F3", lw=0, zorder=0)
        ax.text(
            np.sqrt(22.3 * 64.0), 0.965, "no reference data\n22 to 64 kcal/mol",
            transform=ax.get_xaxis_transform(), ha="center", va="top", fontsize=7.5, color=MUTED,
        )  # fmt: skip
        ax.axhline(1.0, color=MUTED, lw=0.9)
        ax.text(1.55, 1.05, "1 kcal/mol", fontsize=7.5, color=MUTED, va="bottom")
        ax.set_xticks([2, 5, 10, 20, 50, 100], ["2", "5", "10", "20", "50", "100"])
        ax.set_yticks(
            [0.2, 0.5, 1, 2, 5, 10, 20, 50], ["0.2", "0.5", "1", "2", "5", "10", "20", "50"]
        )
        ax.minorticks_off()
        ax.set_xlabel("Reference strain energy (kcal/mol)")
        ax.set_ylabel("Mean absolute error (kcal/mol)")
        _label_ends(ax, ends, 172)


def error_by_dataset(overall: pd.DataFrame, order: list[str], path: Path) -> None:
    """Rank change between regimes: MAE on each dataset, side by side."""
    with _figure(path, 7.6, 2.9, columns=2) as (_, axes):
        for ax, dataset in zip(axes, DATASET_LABELS, strict=True):
            table = overall[overall["dataset"] == dataset].set_index("method").loc[order]
            table = table.sort_values("mae", ascending=False)
            low, high = table["mae"] - table["mae_low"], table["mae_high"] - table["mae"]
            rows = np.arange(len(table))
            ax.barh(rows, table["mae"], height=0.62, color=[METHODS[k].colour for k in table.index])
            ax.errorbar(
                table["mae"],
                rows,
                xerr=[low, high],
                fmt="none",
                ecolor=INK,
                elinewidth=1,
                capsize=2,
            )
            for row, (value, upper) in enumerate(zip(table["mae"], table["mae_high"], strict=True)):
                ax.annotate(
                    f"{value:.2f}" if value < 10 else f"{value:.1f}",
                    (upper, row), xytext=(5, 0), textcoords="offset points", va="center",
                    fontsize=8.5, color=INK,
                )  # fmt: skip
            ax.set_yticks(rows, [METHODS[k].label for k in table.index])
            ax.set_xlim(0, table["mae_high"].max() * 1.18)
            ax.grid(axis="y", visible=False)
            ax.set_xlabel("Mean absolute error (kcal/mol)")
            ax.set_title(DATASET_LABELS[dataset])


def confidence_signal(frame: pd.DataFrame, rho: pd.DataFrame, path: Path) -> None:
    """Ensemble spread against absolute error on Wiggle150, one panel per method."""
    keys = [k for k in ("aimnet2", "ani2x") if k in set(frame["method"])]
    part = frame[frame["dataset"] == "wiggle150"]
    with _figure(path, 3.8 * len(keys), 3.3, columns=len(keys)) as (_, axes):
        for ax, key in zip(np.atleast_1d(axes), keys, strict=True):
            points = part[part["method"] == key]
            ax.scatter(
                points["spread"], points["abs_error"], s=22, color=METHODS[key].colour,
                edgecolor="white", linewidth=0.6,
            )  # fmt: skip
            row = rho[
                (rho["dataset"] == "wiggle150")
                & (rho["method"] == key)
                & (rho["signal"] == "spread")
            ].iloc[0]
            ax.set_title(f"{METHODS[key].label}: rank correlation {row['rho']:.2f}")
            ax.set_xlabel("Ensemble spread (kcal/mol)")
            ax.set_ylabel("Absolute error (kcal/mol)")
            ax.set_xlim(left=0)
            ax.set_ylim(bottom=0)


def speed_accuracy(overall: pd.DataFrame, order: list[str], path: Path) -> None:
    """Median time per conformer against MAE on Wiggle150."""
    table = overall[overall["dataset"] == "wiggle150"].set_index("method").loc[order]
    with _figure(path, 5.6, 3.6) as (_, ax):
        for key, row in table.iterrows():
            style = {k: v for k, v in _line_style(str(key)).items() if k != "linestyle"}
            ax.plot(row["time_ms"], row["mae"], **{**style, "markersize": 9})
            ax.annotate(
                METHODS[str(key)].label, (row["time_ms"], row["mae"]), xytext=(8, 0),
                textcoords="offset points", va="center", fontsize=8.5, color=INK,
            )  # fmt: skip
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xlim(table["time_ms"].min() / 2, table["time_ms"].max() * 8)
        ax.set_xticks([1, 10, 100, 1000], ["1", "10", "100", "1000"])
        ax.set_yticks([2, 5, 10, 20, 50], ["2", "5", "10", "20", "50"])
        ax.yaxis.set_minor_locator(mpl.ticker.NullLocator())
        ax.set_xlabel("Median time per conformer (ms, laptop CPU)")
        ax.set_ylabel("Wiggle150 MAE (kcal/mol)")
