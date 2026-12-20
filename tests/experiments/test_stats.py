"""Tests of the evaluation statistics.

Purpose:
    Check seed averaging, the oracle, paired gains, the bootstrap bound,
    Holm correction and the per-budget Wilcoxon table on known numbers.

Inputs:
    Small hand-built results tables.

Outputs:
    Test pass or fail.

Example:
    pytest tests/experiments/test_stats.py
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from rail_recovery.experiments.evaluation.stats import (
    bootstrap_lower_bound,
    holm,
    per_scenario,
    pooled_gain,
    relative_gains,
    wilcoxon_by_budget,
    with_oracle,
)


def _results():
    rows = []
    for scenario in range(8):
        for seed in (0, 1):
            rows.append(("best_fixed", scenario, 1.0, seed, 100.0 + seed))
            rows.append(("learned", scenario, 1.0, seed, 90.0 + seed))
            rows.append(("fixed:g4-random", scenario, 1.0, 0, 95.0))
            rows.append(("fixed:g8-random", scenario, 1.0, 0, 80.0 + scenario))
    columns = ["method", "scenario_seed", "time_budget_seconds", "solver_seed", "final_delay"]
    return pd.DataFrame(rows, columns=columns)


def test_seeds_are_averaged_before_comparison():
    scenarios = per_scenario(_results())
    best = scenarios[scenarios["method"] == "best_fixed"]["final_delay"]
    assert (best == 100.5).all()


def test_oracle_takes_best_fixed_action_per_scenario():
    scenarios = with_oracle(per_scenario(_results()))
    oracle = scenarios[scenarios["method"] == "oracle"].set_index("scenario_seed")["final_delay"]
    assert oracle[0] == 80.0
    assert oracle[7] == 87.0


def test_relative_gain_and_pooling():
    gains = relative_gains(per_scenario(_results()), "learned", "best_fixed")
    assert gains["gain"].to_numpy() == pytest.approx(np.full(8, 10 / 100.5))
    mean, lower, count = pooled_gain(gains, [1.0])
    assert count == 8
    assert mean == pytest.approx(10 / 100.5)
    assert lower == pytest.approx(mean)


def test_two_perfect_plans_have_zero_gain():
    frame = pd.DataFrame(
        {
            "method": ["a", "b"],
            "scenario_seed": [1, 1],
            "time_budget_seconds": [1.0, 1.0],
            "final_delay": [0.0, 0.0],
        }
    )
    assert relative_gains(frame, "a", "b")["gain"].tolist() == [0.0]


def test_bootstrap_lower_bound_is_below_mean_and_reproducible():
    values = np.random.default_rng(1).normal(0.05, 0.1, size=40)
    bound = bootstrap_lower_bound(values)
    assert bound < values.mean()
    assert bound == bootstrap_lower_bound(values)
    assert np.isnan(bootstrap_lower_bound(np.array([])))


def test_holm_matches_hand_computation():
    assert holm([0.01, 0.04, 0.03]) == pytest.approx([0.03, 0.06, 0.06])


def test_wilcoxon_table_has_holm_column():
    table = wilcoxon_by_budget(per_scenario(_results()), "learned", "best_fixed")
    assert list(table["scenarios"]) == [8]
    assert table["p_value"].iloc[0] < 0.05
    assert "p_holm" in table
