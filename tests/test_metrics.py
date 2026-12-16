"""Metrics, strain bins and the confidence signal."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from strain_bench import confidence, metrics, strata


def test_error_metrics_on_known_values() -> None:
    pred, ref = [1.0, 2.0, 6.0], [0.0, 2.0, 4.0]
    assert metrics.mae(pred, ref) == pytest.approx(1.0)
    assert metrics.rmse(pred, ref) == pytest.approx(np.sqrt(5 / 3))
    assert metrics.bias(pred, ref) == pytest.approx(1.0)
    assert metrics.spearman(pred, ref) == pytest.approx(1.0)


def test_mismatched_lengths_are_rejected() -> None:
    with pytest.raises(ValueError, match="shape mismatch"):
        metrics.mae([1.0, 2.0], [1.0])


def test_barrier_uses_each_profiles_own_range() -> None:
    assert metrics.barrier_error([1.0, 4.0, 9.0], [0.0, 5.0, 2.0]) == pytest.approx(3.0)


def test_minimum_location_wraps_around() -> None:
    angles = [-165.0, 0.0, 180.0]
    assert metrics.minimum_location_error(angles, [0, 5, 1], [1, 5, 0]) == pytest.approx(15.0)


def test_minimum_location_accepts_equivalent_minima() -> None:
    angles = [-90.0, 0.0, 90.0]
    assert metrics.minimum_location_error(angles, [1, 5, 0], [0, 5, 0.02]) == 0


def test_bins_are_half_open_and_cover_both_datasets() -> None:
    binned = strata.strain_bin(pd.Series([0.0, 4.999, 5.0, 22.3, 64.0, 172.2]))
    assert list(binned) == ["0-5", "0-5", "5-15", "15-30", "30-75", ">125"]


def test_negative_reference_energy_is_rejected() -> None:
    with pytest.raises(ValueError, match="non-negative"):
        strata.strain_bin(pd.Series([-0.1, 2.0]))


def test_summary_counts_conformers_and_flags_thin_cells() -> None:
    frame = pd.DataFrame(
        {
            "method": ["a"] * 12 + ["b"] * 3,
            "molecule": ["m"] * 15,
            "energy": np.arange(15.0) + 1,
            "reference_energy": np.arange(15.0),
        }
    )
    table = strata.summarise(frame, ["method"]).set_index("method")
    assert list(table["n"]) == [12, 3]
    assert list(table["thin"]) == [False, True]
    assert table.loc["a", "mae"] == pytest.approx(1.0)


def test_spread_needs_relative_members() -> None:
    spread = confidence.ensemble_spread([[0.0, 1.0], [0.0, 3.0]])
    np.testing.assert_allclose(spread, [0.0, np.sqrt(2)])
    with pytest.raises(ValueError, match="two members"):
        confidence.ensemble_spread([[0.0, 1.0]])


def test_partial_correlation_removes_a_shared_driver() -> None:
    rng = np.random.default_rng(0)
    driver = rng.normal(size=4000)
    signal, error = driver + rng.normal(size=4000), driver + rng.normal(size=4000)
    assert confidence.rank_correlation(signal, error) > 0.4
    assert abs(confidence.partial_rank_correlation(signal, error, driver)) < 0.05


def test_perfect_signal_routes_the_worst_conformers() -> None:
    error = np.array([1.0, 2.0, 3.0, 10.0])
    result = confidence.route(error, error, fraction=0.25)
    assert result.fraction_routed == 0.25
    assert result.mae_kept == pytest.approx(2.0) == result.mae_kept_oracle
    assert result.threshold == 10.0
