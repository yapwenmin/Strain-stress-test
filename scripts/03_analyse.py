"""Step 3: turn results/benchmark.parquet into tables and figures."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from strain_bench import analysis, plots, reporting, strata  # noqa: E402


def main() -> None:
    """Compute every table once and write markdown and figures."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=ROOT / "data" / "raw")
    parser.add_argument("--results", type=Path, default=ROOT / "results")
    parser.add_argument("--benchmark", type=Path, help="default: <results>/benchmark.parquet")
    args = parser.parse_args()

    frame = analysis.load_results(args.benchmark or args.results / "benchmark.parquet")
    order = analysis.method_order(frame)
    overall = analysis.overall_table(frame)
    by_bin = strata.summarise(frame, ["dataset", "method", "bin"])
    by_class = strata.summarise(frame, ["dataset", "method", "bin", "distortion"])
    rho = analysis.confidence_table(frame)
    hardware = "; ".join(sorted(frame["hardware"].unique()))

    tables = {
        "reproduction": reporting.reproduction(frame, args.raw),
        "overall": reporting.overall(overall, analysis.barrier_table(frame), order),
        "by_strain": reporting.by_strain(by_bin, order),
        "by_distortion": reporting.by_distortion(
            by_class, analysis.distortion_regression(frame), order
        ),
        "growth": reporting.growth(analysis.growth_table(frame), order),
        "confidence": reporting.confidence(rho, analysis.routing_table(frame)),
        "speed": reporting.speed(overall, hardware, order),
    }
    table_dir, figure_dir = args.results / "tables", args.results / "figures"
    table_dir.mkdir(parents=True, exist_ok=True)
    for name, text in tables.items():
        (table_dir / f"{name}.md").write_text(text, encoding="utf-8", newline="\n")

    plots.trust_map(by_bin, order, figure_dir / "trust_map")
    plots.error_by_dataset(overall, order, figure_dir / "error_by_dataset")
    plots.confidence_signal(frame, rho, figure_dir / "confidence_signal")
    plots.speed_accuracy(overall, order, figure_dir / "speed_accuracy")
    print(f"wrote {len(tables)} tables and 4 figures to {args.results}")


if __name__ == "__main__":
    main()
