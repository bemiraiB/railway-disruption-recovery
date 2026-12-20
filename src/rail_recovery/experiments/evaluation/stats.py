"""Statistics of the evaluation: paired gains, bootstrap bounds and tests.

Purpose:
    Implement the analysis plan of ADR-0007. Seeds are averaged per scenario
    first, so scenarios (not runs) are the unit of analysis. A method's
    relative gain on a scenario is ``1 - delay_method / delay_reference``
    (with the reference floored at 1, so two perfect plans give a gain of 0).
    The primary endpoint pools the per-scenario gains over the short budgets
    and asks whether a one-sided 95 % bootstrap lower bound is above zero.
    Secondary: two-sided Wilcoxon signed-rank tests per budget with Holm
    correction, and a non-inferiority check at the long budgets.

Inputs:
    The evaluation ``results.csv`` as a DataFrame.

Outputs:
    Per-scenario tables, gain tables, bounds and p-values.

Example:
    >>> gains = relative_gains(results, "learned", "best_fixed")
    >>> bootstrap_lower_bound(gains.groupby("scenario_seed")["gain"].mean().to_numpy())
    0.012
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import pandas as pd
from numpy.typing import NDArray
from scipy.stats import wilcoxon

from rail_recovery.experiments.evaluation.methods import FIXED_PREFIX

BOOTSTRAP_RESAMPLES = 10_000
BOOTSTRAP_SEED = 0
KEYS = ["scenario_seed", "time_budget_seconds"]


def per_scenario(results: pd.DataFrame) -> pd.DataFrame:
    """Mean final delay per method, scenario and budget (seeds averaged)."""
    means = results.groupby(["method", *KEYS])["final_delay"].mean().astype(float)
    return means.reset_index()


def with_oracle(scenarios: pd.DataFrame) -> pd.DataFrame:
    """Add an ``oracle`` method: the best ``fixed:*`` action per scenario and budget."""
    grid = scenarios[scenarios["method"].str.startswith(FIXED_PREFIX)]
    if grid.empty:
        return scenarios
    oracle = grid.groupby(KEYS, as_index=False)["final_delay"].min().assign(method="oracle")
    return pd.concat([scenarios, oracle], ignore_index=True)


def relative_gains(scenarios: pd.DataFrame, method: str, reference: str) -> pd.DataFrame:
    """Per-scenario gain of ``method`` over ``reference`` on shared scenarios."""
    left = scenarios[scenarios["method"] == method].set_index(KEYS)["final_delay"]
    right = scenarios[scenarios["method"] == reference].set_index(KEYS)["final_delay"]
    paired = pd.concat({"method": left, "reference": right}, axis=1).dropna()
    gain = (paired["reference"] - paired["method"]) / paired["reference"].clip(lower=1.0)
    return gain.rename("gain").reset_index()


def bootstrap_lower_bound(
    values: NDArray[np.float64],
    alpha: float = 0.05,
    resamples: int = BOOTSTRAP_RESAMPLES,
    seed: int = BOOTSTRAP_SEED,
) -> float:
    """One-sided ``1 - alpha`` lower bound of the mean by percentile bootstrap."""
    values = np.asarray(values, dtype=np.float64)
    if values.size == 0:
        return float("nan")
    rng = np.random.default_rng(seed)
    draws = rng.integers(values.size, size=(resamples, values.size))
    return float(np.quantile(values[draws].mean(axis=1), alpha))


def pooled_gain(gains: pd.DataFrame, budgets: Sequence[float]) -> tuple[float, float, int]:
    """Mean gain over ``budgets`` per scenario, its mean and bootstrap lower bound."""
    chosen = gains[gains["time_budget_seconds"].isin(list(budgets))]
    per = chosen.groupby("scenario_seed")["gain"].mean().to_numpy()
    if per.size == 0:
        return float("nan"), float("nan"), 0
    return float(per.mean()), bootstrap_lower_bound(per), int(per.size)


def holm(p_values: Sequence[float]) -> list[float]:
    """Holm-Bonferroni adjusted p-values, in the input order."""
    p = np.asarray(p_values, dtype=np.float64)
    order = np.argsort(p)
    adjusted = np.empty_like(p)
    running = 0.0
    for rank, index in enumerate(order):
        running = max(running, min(1.0, (len(p) - rank) * p[index]))
        adjusted[index] = running
    return [float(value) for value in adjusted]


def wilcoxon_by_budget(scenarios: pd.DataFrame, method: str, reference: str) -> pd.DataFrame:
    """Two-sided signed-rank test per budget, with Holm correction across budgets."""
    rows = []
    for budget, group in relative_gains(scenarios, method, reference).groupby(
        "time_budget_seconds"
    ):
        gains = group["gain"].to_numpy()
        p = float(wilcoxon(gains).pvalue) if np.count_nonzero(gains) else 1.0
        rows.append(
            {
                "time_budget_seconds": budget,
                "scenarios": len(gains),
                "mean_gain": float(gains.mean()),
                "lower_bound": bootstrap_lower_bound(gains),
                "p_value": p,
            }
        )
    table = pd.DataFrame(rows)
    if not table.empty:
        table["p_holm"] = holm(table["p_value"].tolist())
    return table
