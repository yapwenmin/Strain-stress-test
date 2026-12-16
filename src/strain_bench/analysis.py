"""Result tables behind the four hypotheses. Energies in kcal/mol throughout.

The relaxed reference geometry of each molecule is excluded everywhere: its
error is zero by construction and would flatter every method.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import f as f_distribution

from strain_bench import confidence, metrics, strata
from strain_bench.calculators import METHODS
from strain_bench.geometry import CLASSES

DATASETS = ("torsionnet500", "wiggle150")
KEYS = ["dataset", "molecule", "conformer"]


def load_results(path: Path) -> pd.DataFrame:
    """Read the results file, drop reference geometries, add bins and errors."""
    frame = pd.read_parquet(path)
    for column in frame.select_dtypes("category"):
        frame[column] = frame[column].astype(str)
    frame = frame[~frame["is_reference"] & frame["energy"].notna()].copy()
    frame["bin"] = strata.strain_bin(frame["reference_energy"])
    frame["error"] = frame["energy"] - frame["reference_energy"]
    frame["abs_error"] = frame["error"].abs()
    return frame.reset_index(drop=True)


def method_order(frame: pd.DataFrame) -> list[str]:
    """Methods present in the results, in the order of ``methods.json``."""
    present = set(frame["method"])
    return [key for key in METHODS if key in present]


def barrier_table(frame: pd.DataFrame) -> pd.DataFrame:
    """Torsion-scan metrics per method, TorsionNet-500 only.

    The reference geometry is restored at zero energy, because a barrier is the
    range of the complete scan.
    """
    rows = []
    scans = frame[frame["dataset"] == "torsionnet500"]
    for key in method_order(scans):
        errors, locations = [], []
        for _, scan in scans[scans["method"] == key].groupby("molecule"):
            ref = np.append(scan["reference_energy"].to_numpy(), 0.0)
            pred = np.append(scan["energy"].to_numpy(), 0.0)
            grid = np.arange(-165, 181, 15, dtype=np.float64)
            missing = np.setdiff1d(grid, scan["torsion_angle"].to_numpy())
            angle = np.append(scan["torsion_angle"].to_numpy(), missing)
            errors.append(metrics.barrier_error(pred, ref))
            locations.append(metrics.minimum_location_error(angle, pred, ref))
        error = np.array(errors)
        rows.append(
            {
                "method": key,
                "n_scans": len(error),
                "barrier_mae": float(np.abs(error).mean()),
                "barrier_bias": float(error.mean()),
                "barriers_off_by_1": float((np.abs(error) > 1).mean()),
                "minimum_location_error": float(np.mean(locations)),
                "minimum_off_by_30": float((np.array(locations) >= 30).mean()),
            }
        )
    return pd.DataFrame(rows)


def overall_table(frame: pd.DataFrame) -> pd.DataFrame:
    """Core metrics per dataset and method, with a 95% interval on the MAE."""
    table = strata.summarise(frame, ["dataset", "method"])
    intervals, ranks, times = [], [], []
    for row in table.itertuples():
        part = frame[(frame["dataset"] == row.dataset) & (frame["method"] == row.method)]
        intervals.append(strata.cluster_bootstrap_mae(part))
        ranks.append(
            float(
                np.nanmean(
                    [
                        metrics.spearman(g["energy"], g["reference_energy"])
                        for _, g in part.groupby("molecule")
                    ]
                )
            )
        )
        times.append(float(part["time_ms"].median()))
    table["mae_low"] = [low for low, _ in intervals]
    table["mae_high"] = [high for _, high in intervals]
    table["spearman"] = ranks  # ranking conformers of one molecule, averaged over molecules
    table["time_ms"] = times
    table["rank"] = table.groupby("dataset")["mae"].rank().astype(int)
    return table


def growth_exponent(
    frame: pd.DataFrame, n_resamples: int = 500, seed: int = 0
) -> tuple[float, float, float]:
    """Exponent p in |error| ~ strain^p across bins, with a 95% interval.

    p above one means error grows faster than in proportion to strain. The fit
    uses the mean error and mean strain of every bin with enough conformers and
    resamples molecules on TorsionNet-500, conformers on Wiggle150.
    """
    codes = frame["bin"].cat.codes.to_numpy()
    strain, error = frame["reference_energy"].to_numpy(), frame["abs_error"].to_numpy()
    usable = [c for c in np.unique(codes) if (codes == c).sum() >= strata.THIN_CELL]

    def fit(rows: np.ndarray) -> float:
        xs, ys = [], []
        for code in usable:
            pick = rows[codes[rows] == code]
            if len(pick):
                xs.append(np.log(strain[pick].mean()))
                ys.append(np.log(error[pick].mean()))
        return float(np.polyfit(xs, ys, 1)[0])

    single = (frame["dataset"] == "wiggle150").to_numpy()
    cluster = np.where(single, frame["conformer"], frame["molecule"])
    order = np.argsort(cluster, kind="stable")
    groups = np.split(order, np.flatnonzero(cluster[order][1:] != cluster[order][:-1]) + 1)
    rng = np.random.default_rng(seed)
    draws = [
        fit(np.concatenate([groups[i] for i in rng.integers(0, len(groups), len(groups))]))
        for _ in range(n_resamples)
    ]
    low, high = np.percentile(draws, [2.5, 97.5])
    return fit(np.arange(len(frame))), float(low), float(high)


def growth_table(frame: pd.DataFrame) -> pd.DataFrame:
    """Growth exponents: both datasets together, and within Wiggle150 alone."""
    rows = []
    for key in method_order(frame):
        part = frame[frame["method"] == key]
        for scope in ("both", "torsionnet500", "wiggle150"):
            selected = part if scope == "both" else part[part["dataset"] == scope]
            p, low, high = growth_exponent(selected)
            rows.append({"method": key, "scope": scope, "p": p, "low": low, "high": high})
    return pd.DataFrame(rows)


def distortion_regression(frame: pd.DataFrame) -> pd.DataFrame:
    """Does the type of distortion matter once its size is fixed? Wiggle150 only.

    Nested least-squares models of absolute error, both with one intercept per
    molecule. The small model knows the reference strain. The large one also
    knows how the estimated strain divides between classes, with angle bending
    as the baseline. A coefficient is the change in error, kcal/mol, when ten
    percentage points of strain move from angle bending to that class.
    """
    rows = []
    others = [c for c in CLASSES if c != "angle"]
    strained = frame[(frame["dataset"] == "wiggle150") & (frame["reference_energy"] > 30)]
    for key in method_order(strained):
        part = strained[strained["method"] == key]
        classes = part[[f"strain_{c}" for c in CLASSES]].to_numpy()
        share = classes / classes.sum(axis=1, keepdims=True)
        dummies = pd.get_dummies(part["molecule"]).to_numpy(dtype=np.float64)
        small = np.column_stack([dummies, part["reference_energy"]])
        large = np.column_stack([small, *(10 * share[:, CLASSES.index(c)] for c in others)])
        target = part["abs_error"].to_numpy()

        def residual(design: np.ndarray, y: np.ndarray = target) -> tuple[float, np.ndarray]:
            coefficients, *_ = np.linalg.lstsq(design, y, rcond=None)
            return float(((y - design @ coefficients) ** 2).sum()), coefficients

        rss_small, _ = residual(small)
        rss_large, coefficients = residual(large)
        dof = len(target) - large.shape[1]
        statistic = ((rss_small - rss_large) / len(others)) / (rss_large / dof)
        centred = float(((target - target.mean()) ** 2).sum())
        rows.append(
            {
                "method": key,
                "n": len(part),
                "r2_size": 1 - rss_small / centred,
                "r2_size_and_type": 1 - rss_large / centred,
                "p_value": float(f_distribution.sf(statistic, len(others), dof)),
            }
            | {f"effect_{c}": float(coefficients[-len(others) + i]) for i, c in enumerate(others)}
        )
    return pd.DataFrame(rows)


def confidence_table(frame: pd.DataFrame) -> pd.DataFrame:
    """Rank correlation of two cheap signals with absolute error.

    ``spread`` is the ensemble standard deviation. ``novelty`` is the geometric
    strain estimate, available for any method given a relaxed geometry.
    """
    rows = []
    for (dataset, key), part in frame.groupby(["dataset", "method"], sort=False):
        novelty = part[[f"strain_{c}" for c in CLASSES]].sum(axis=1)
        signals = {"novelty": novelty}
        if part["spread"].notna().all():
            signals["spread"] = part["spread"]
        for name, signal in signals.items():
            rows.append(
                {
                    "dataset": dataset,
                    "method": key,
                    "signal": name,
                    "n": len(part),
                    "rho": confidence.rank_correlation(signal, part["abs_error"]),
                    "rho_given_strain": confidence.partial_rank_correlation(
                        signal, part["abs_error"], part["reference_energy"]
                    ),
                }
            )
    return pd.DataFrame(rows)


def routing_table(
    frame: pd.DataFrame, fractions: tuple[float, ...] = (0.1, 0.2, 0.3)
) -> pd.DataFrame:
    """Error left after routing the conformers with the largest ensemble spread."""
    rows = []
    with_spread = frame[frame["spread"].notna()]
    for (dataset, key), part in with_spread.groupby(["dataset", "method"], sort=False):
        for fraction in fractions:
            result = confidence.route(part["spread"], part["abs_error"], fraction)
            rows.append({"dataset": dataset, "method": key, **vars(result)})
    return pd.DataFrame(rows)
