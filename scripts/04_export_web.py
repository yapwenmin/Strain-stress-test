"""Step 4: write the JSON files the web demo reads."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from strain_bench import analysis, strata  # noqa: E402
from strain_bench.datasets import load_torsionnet500  # noqa: E402
from strain_bench.export import export_web  # noqa: E402


def main() -> None:
    """Export the demo molecules and the summary tables."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=ROOT / "data" / "raw")
    parser.add_argument("--benchmark", type=Path, default=ROOT / "results" / "benchmark.parquet")
    parser.add_argument("--output", type=Path, default=ROOT / "web" / "public" / "data")
    args = parser.parse_args()

    frame = analysis.load_results(args.benchmark)
    count = export_web(
        frame=frame,
        raw=pd.read_parquet(args.benchmark),
        by_bin=strata.summarise(frame, ["dataset", "method", "bin"]),
        overall=analysis.overall_table(frame),
        molecules=load_torsionnet500(args.raw),
        order=analysis.method_order(frame),
        output=args.output,
    )
    print(f"wrote {count} molecules to {args.output}")


if __name__ == "__main__":
    main()
